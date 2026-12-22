"""Confirming a pending action must run it (vera/core.py, vera/brain/graph.py)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

import vera.brain.agents as agents
import vera.brain.graph as graph_module
from vera.core import VeraBrain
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


class Agent:
    """Stands in for life_manager and records what it was asked to do."""

    def __init__(self, error: Exception | None = None) -> None:
        self.ran: list[str] = []
        self.error = error

    async def run(self, state):
        self.ran.append(state["transcript"])
        if self.error:
            raise self.error
        state["agent_response"] = "Email sent."
        return state


REQUEST = "send an email to the team about friday"


@pytest.fixture
def setup(monkeypatch, tmp_path):
    """A VeraBrain with a real graph; the LLM is offline so keywords route the request."""

    def build(agent: Agent) -> VeraBrain:
        brain = object.__new__(VeraBrain)
        brain._initialized = True
        brain._last_screen_context = ""
        monkeypatch.setattr(VeraBrain, "_instance", brain)
        monkeypatch.setitem(agents.AGENT_REGISTRY, "life_manager", agent)
        monkeypatch.setattr(graph_module.mode_manager, "is_agent_available", lambda name: True)
        brain.graph = make_graph(monkeypatch, tmp_path, Vault())
        return brain

    return build


async def test_yes_runs_the_action_once(setup):
    agent = Agent()
    brain = setup(agent)

    asked = await brain.process(REQUEST, session_id="s")
    assert asked.needs_confirmation is True
    assert agent.ran == []

    done = await brain.confirm_action("s")
    assert agent.ran == [REQUEST]
    assert done.response == "Done! ✅ Email sent."
    assert done.needs_confirmation is False

    again = await brain.confirm_action("s")
    assert "No pending action" in again.response
    assert agent.ran == [REQUEST]


async def test_failure_is_not_reported_as_done(setup):
    brain = setup(Agent(error=RuntimeError("SMTP down")))
    await brain.process(REQUEST, session_id="s")

    result = await brain.confirm_action("s")

    assert "SMTP down" in result.response
    assert "Done" not in result.response


async def test_confirmation_covers_only_the_confirmed_action(setup):
    agent = Agent()
    brain = setup(agent)
    brain.store_pending_action("s", {"agent": "operator", "intent": "execute_script", "transcript": REQUEST})

    result = await brain.confirm_action("s")

    assert agent.ran == []
    assert result.needs_confirmation is True
    assert "Done" not in result.response
