"""Regression tests: saving episodic memory that was never loaded must not erase it.

The store loads lazily, on the first store() or recall(). Shutdown always
calls save_to_disk(). faiss is replaced by a small stand-in, so the tests
need neither the library nor an embedding model.
"""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import numpy as np
import pytest

from vera.memory import embedder as embedder_module
from vera.memory.episodic import EpisodicMemory


class _IndexFlatL2:
    def __init__(self, d: int) -> None:
        self.d = d
        self.vectors = np.zeros((0, d), dtype=np.float32)

    @property
    def ntotal(self) -> int:
        return len(self.vectors)

    def add(self, x) -> None:
        self.vectors = np.vstack([self.vectors, x])

    def search(self, q, k):
        dist = ((self.vectors - q[0]) ** 2).sum(axis=1)
        order = np.argsort(dist, kind="stable")[:k]
        return dist[order][None, :], order[None, :]


def _write_index(index: _IndexFlatL2, path: str) -> None:
    Path(path).write_text(json.dumps(index.vectors.tolist()))


def _read_index(path: str) -> _IndexFlatL2:
    vectors = np.array(json.loads(Path(path).read_text()), dtype=np.float32)
    index = _IndexFlatL2(vectors.shape[1])
    index.add(vectors)
    return index


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """No Ollama (TF-IDF embeddings) and a stand-in faiss."""
    monkeypatch.setattr(embedder_module, "_probe_ollama", lambda url: (False, ""))
    fake = types.SimpleNamespace(IndexFlatL2=_IndexFlatL2, write_index=_write_index, read_index=_read_index)
    monkeypatch.setitem(sys.modules, "faiss", fake)


@pytest.fixture
def saved(tmp_path) -> Path:
    path = tmp_path / "faiss_index"
    memory = EpisodicMemory(index_path=path)
    memory.store("User: my cat is called Miso")
    memory.store("User: I work at the harbour")
    memory.save_to_disk()
    return path


def test_start_and_stop_without_a_message_keeps_the_events(saved):
    EpisodicMemory(index_path=saved).save_to_disk()

    memory = EpisodicMemory(index_path=saved)
    assert [e.text for e in memory.recall("cat called Miso", k=1)] == ["User: my cat is called Miso"]
    assert memory.count == 2


def test_missing_faiss_keeps_the_events(saved, monkeypatch):
    monkeypatch.setitem(sys.modules, "faiss", None)  # makes "import faiss" raise ImportError
    memory = EpisodicMemory(index_path=saved)
    memory.store("User: hello")
    memory.save_to_disk()

    assert len(json.loads((saved / "events.json").read_text())) == 2


def test_loaded_memory_is_still_saved(saved):
    memory = EpisodicMemory(index_path=saved)
    memory.store("User: I moved to Oslo")
    memory.save_to_disk()

    assert len(json.loads((saved / "events.json").read_text())) == 3
