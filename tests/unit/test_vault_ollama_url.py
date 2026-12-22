"""Regression test: episodic memory asks the configured Ollama server for embeddings."""

from __future__ import annotations

import sys

from vera.memory import embedder as embedder_module
from vera.memory import vault as vault_module


def test_episodic_memory_uses_the_configured_ollama_url(tmp_path, monkeypatch):
    settings = vault_module.settings
    monkeypatch.setattr(settings.llm, "ollama_url", "http://ollama:11434")
    monkeypatch.setattr(settings.memory, "faiss_index_path", tmp_path / "faiss_index")
    monkeypatch.setattr(settings.memory, "semantic_store_path", tmp_path / "semantic.json")
    monkeypatch.setattr(settings.memory, "secure_vault_path", tmp_path / "vault.enc")
    monkeypatch.setattr(settings, "data_dir", tmp_path)
    monkeypatch.setitem(sys.modules, "faiss", None)  # not needed here

    probed: list[str] = []

    def probe(url: str) -> tuple[bool, str]:
        probed.append(url)
        return False, ""

    monkeypatch.setattr(embedder_module, "_probe_ollama", probe)

    vault = vault_module.MemoryVault()
    try:
        vault.query("hello")
    finally:
        vault.conversation_store.close()

    assert probed == ["http://ollama:11434"]
