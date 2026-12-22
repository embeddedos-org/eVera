"""Only names may be stored as the user's name (vera/brain/graph.py)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

import vera.brain.agents as agents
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


@pytest.fixture
def learn(monkeypatch, tmp_path):
    """Send one message through the graph and return the stored user name."""

    class Agent:
        async def run(self, state):
            state["agent_response"] = "ok"
            return state

    monkeypatch.setattr(graph_module.mode_manager, "is_agent_available", lambda name: True)
    for name in list(agents.AGENT_REGISTRY):
        monkeypatch.setitem(agents.AGENT_REGISTRY, name, Agent())

    async def run(text: str) -> str:
        vault = Vault()
        vault.facts["user_name"] = "Sam"
        graph = make_graph(monkeypatch, tmp_path, vault)
        await graph.ainvoke({"transcript": text, "session_id": "s", "metadata": {}})
        return vault.facts["user_name"]

    return run


@pytest.mark.parametrize(
    "text",
    [
        "Ask the bank to call me back",
        "Remind mum to call me later",
        "Tell them to call me tomorrow, please",
        "My name is not important",
        "I'm tired",
    ],
)
async def test_ordinary_words_do_not_replace_the_name(learn, text):
    assert await learn(text) == "Sam"


@pytest.mark.parametrize("text", ["My name is Priya", "call me Priya", "I'm Priya"])
async def test_real_introductions_are_learned(learn, text):
    assert (await learn(text)).lower() == "priya"
