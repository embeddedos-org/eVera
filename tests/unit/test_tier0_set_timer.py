"""Setting a timer must create something that fires (vera/brain/graph.py)."""

from __future__ import annotations

import json
from datetime import datetime
from types import SimpleNamespace

import pytest

import vera.brain.agents.life_manager as life_manager
import vera.brain.graph as graph_module
from vera.safety.policy import PolicyService
from vera.safety.privacy import PrivacyGuard


class Vault:
    """The parts of MemoryVault the graph uses, in memory."""

    def __init__(self) -> None:
        self.facts: dict[str, str] = {}

    def enrich(self, transcript, session_id=None):
        return SimpleNamespace(conversation=[], relevant_episodes=[], user_facts={}, last_agent=None)

    def remember_fact(self, key, value):
        self.facts[key] = value

    def recall_fact(self, key):
        return self.facts.get(key)

    def store_interaction(self, **kwargs):
        pass


def make_graph(monkeypatch, tmp_path, vault, provider=None):
    monkeypatch.setattr(graph_module.settings, "data_dir", tmp_path)
    monkeypatch.setattr(graph_module.settings.emotional, "enabled", False)
    monkeypatch.setattr(graph_module.settings.memory, "fact_extraction_enabled", False)
    return graph_module.build_graph(provider, vault, PolicyService(), PrivacyGuard())


@pytest.mark.parametrize(
    ("text", "duration", "seconds"),
    [
        ("Set a timer for 5 minutes", "5 minutes", 300),
        ("set timer 30 sec", "30 seconds", 30),
        ("Set a timer for 1 hour", "1 hour", 3600),
    ],
)
async def test_timer_is_stored_as_a_reminder(monkeypatch, tmp_path, text, duration, seconds):
    monkeypatch.setattr(life_manager, "DATA_DIR", tmp_path)
    graph = make_graph(monkeypatch, tmp_path, Vault())

    result = await graph.ainvoke({"transcript": text, "session_id": "s", "metadata": {}})

    assert result["final_response"].startswith(f"Timer set for {duration}!")
    path = tmp_path / "reminders.json"
    assert path.exists(), "no reminder was stored"
    [reminder] = json.loads(path.read_text(encoding="utf-8"))
    delay = datetime.fromisoformat(reminder["trigger_at"]) - datetime.fromisoformat(reminder["created"])
    assert delay.total_seconds() == pytest.approx(seconds, abs=5)
    assert reminder["dismissed"] is False
