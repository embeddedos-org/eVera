"""Regression tests: memory and knowledge base survive a change of embedding backend.

Ollama vectors and the TF-IDF fallback have different sizes. Ollama is a
switchable fake here and faiss a small stand-in that, like the real one,
asserts that vectors fit the index.
"""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import numpy as np
import pytest

from vera.knowledge import rag
from vera.memory import embedder as embedder_module
from vera.memory.episodic import EpisodicMemory

OLLAMA_DIM = 768
TFIDF_DIM = 384


class _IndexFlatL2:
    def __init__(self, d: int) -> None:
        self.d = d
        self.vectors = np.zeros((0, d), dtype=np.float32)

    @property
    def ntotal(self) -> int:
        return len(self.vectors)

    def add(self, x) -> None:
        assert x.shape[1] == self.d
        self.vectors = np.vstack([self.vectors, x])

    def search(self, q, k):
        assert q.shape[1] == self.d
        dist = ((self.vectors - q[0]) ** 2).sum(axis=1)
        order = np.argsort(dist, kind="stable")[:k]
        return dist[order][None, :], order[None, :]


def _write_index(index: _IndexFlatL2, path: str) -> None:
    Path(path).write_text(json.dumps({"d": index.d, "v": index.vectors.tolist()}))


def _read_index(path: str) -> _IndexFlatL2:
    data = json.loads(Path(path).read_text())
    index = _IndexFlatL2(data["d"])
    if data["v"]:
        index.add(np.array(data["v"], dtype=np.float32))
    return index


@pytest.fixture
def ollama(monkeypatch):
    """A fake Ollama; set ``ollama.up`` to switch it off and on."""
    state = types.SimpleNamespace(up=True)
    wide = embedder_module._TFIDFEmbedder(dim=OLLAMA_DIM)
    monkeypatch.setattr(embedder_module, "_probe_ollama", lambda url: (state.up, "fake" if state.up else ""))
    monkeypatch.setattr(
        embedder_module, "_ollama_embed", lambda texts, url, model: wide.encode(texts) if state.up else None
    )
    fake = types.SimpleNamespace(IndexFlatL2=_IndexFlatL2, write_index=_write_index, read_index=_read_index)
    monkeypatch.setitem(sys.modules, "faiss", fake)
    return state


CAT = "my cat is called Miso"
JOB = "I work at the harbour"


@pytest.mark.parametrize("first_up", [True, False])
def test_episodic_memory_after_restart_with_the_other_backend(tmp_path, ollama, first_up):
    ollama.up = first_up
    memory = EpisodicMemory(index_path=tmp_path / "idx")
    memory.store(CAT)
    memory.store(JOB)
    memory.save_to_disk()

    ollama.up = not first_up
    memory = EpisodicMemory(index_path=tmp_path / "idx")
    assert [e.text for e in memory.recall(CAT, k=1)] == [CAT]
    memory.store("I moved to Oslo")
    assert [e.text for e in memory.recall("moved to Oslo", k=1)] == ["I moved to Oslo"]


@pytest.mark.parametrize("first_call", ["store", "recall"])
def test_episodic_memory_when_ollama_stops_during_the_session(ollama, first_call):
    memory = EpisodicMemory()
    memory.store(CAT)
    ollama.up = False
    if first_call == "store":
        memory.store(JOB)
    assert [e.text for e in memory.recall(CAT, k=1)] == [CAT]
    memory.store("I moved to Oslo")
    assert memory._index.ntotal == memory.count
    assert memory._index.d == TFIDF_DIM


class _Provider:
    async def complete(self, messages, tier):
        return types.SimpleNamespace(content="answer", model="fake")


@pytest.fixture
def knowledge(tmp_path, monkeypatch, ollama):
    monkeypatch.setattr(rag, "KNOWLEDGE_DIR", tmp_path)
    monkeypatch.setattr(rag, "KNOWLEDGE_INDEX_PATH", tmp_path / "faiss_index")
    monkeypatch.setattr(rag, "KNOWLEDGE_DOCS_PATH", tmp_path / "documents.json")
    return ollama


async def _sources(query: str) -> list[str]:
    result = await rag.RAGPipeline(_Provider()).query(query, top_k=1)
    return [s["filename"] for s in result["sources"]]


@pytest.mark.asyncio
@pytest.mark.parametrize("first_up", [True, False])
async def test_knowledge_base_with_the_other_backend(knowledge, first_up):
    knowledge.up = first_up
    # .csv, so that the optional chardet package is not needed
    await rag.RAGPipeline(_Provider()).ingest_document("cat.csv", CAT.encode())

    knowledge.up = not first_up
    assert await _sources(CAT) == ["cat.csv"]
    result = await rag.RAGPipeline(_Provider()).ingest_document("job.csv", JOB.encode())
    assert result["status"] == "ok"
    assert await _sources(JOB) == ["job.csv"]


@pytest.mark.asyncio
async def test_knowledge_base_when_ollama_stops_between_two_uploads(knowledge):
    pipeline = rag.RAGPipeline(_Provider())
    await pipeline.ingest_document("cat.csv", CAT.encode())
    knowledge.up = False
    await pipeline.ingest_document("job.csv", JOB.encode())
    assert await _sources(CAT) == ["cat.csv"]
    assert await _sources(JOB) == ["job.csv"]
