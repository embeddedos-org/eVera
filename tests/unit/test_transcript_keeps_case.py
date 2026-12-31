"""Spell correction must not rewrite text that is spelled correctly (vera/brain/language.py)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

import vera.brain.agents as agents
import vera.brain.graph as graph_module
from vera.brain.language import correct_spelling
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
    "text",
    [
        "Read /home/Sam/README.md",
        "Fix this:\ndef Run(X):\n    return X",
        "Ask Google, then Amazon.",
        "Tell Alice that NASA  called",
    ],
)
def test_correct_text_is_unchanged(text):
    assert correct_spelling(text) == text


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Opne Crome for Sam", "Open chrome for Sam"),
        ("check my calender", "check my calendar"),
        ("take a SCREANSHOT", "take a screenshot"),
        ("play spotifyy", "play spotify"),
    ],
)
def test_misspellings_are_still_fixed(text, expected):
    assert correct_spelling(text) == expected


async def test_agent_receives_the_transcript_as_typed(monkeypatch, tmp_path):
    seen = []

    class Agent:
        async def run(self, state):
            seen.append(state["transcript"])
            state["agent_response"] = "ok"
            return state

    monkeypatch.setitem(agents.AGENT_REGISTRY, "researcher", Agent())
    monkeypatch.setattr(graph_module.mode_manager, "is_agent_available", lambda name: True)
    graph = make_graph(monkeypatch, tmp_path, Vault())
    text = "Summarize /home/Sam/README.md\nand  Notes.TXT"

    await graph.ainvoke({"transcript": text, "session_id": "s", "metadata": {}})

    assert seen == [text]
