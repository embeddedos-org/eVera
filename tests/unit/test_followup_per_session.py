"""Follow-ups must stay within their own session (vera/brain/supervisor.py)."""

from __future__ import annotations

import pytest

import vera.brain.supervisor as supervisor_module
from vera.brain.supervisor import SupervisorAgent


class Offline:
    async def complete(self, **kwargs):
        raise RuntimeError("no LLM")


@pytest.fixture
def ask():
    supervisor = SupervisorAgent(Offline())

    async def run(session: str, text: str) -> str:
        return (await supervisor.classify({"transcript": text, "session_id": session}))["agent_name"]

    return run


async def test_followup_uses_the_same_sessions_agent(ask):
    assert await ask("alice", "learn spanish") == "language_tutor"
    assert await ask("bob", "check the stock market") == "income"

    assert await ask("alice", "tell me more") == "language_tutor"
    assert await ask("bob", "tell me more") == "income"


async def test_followup_in_a_new_session_ignores_other_sessions(ask):
    await ask("alice", "learn spanish")
    assert await ask("carol", "tell me more") == "companion"


async def test_old_sessions_are_forgotten(ask, monkeypatch):
    monkeypatch.setattr(supervisor_module, "MAX_TRACKED_SESSIONS", 2)
    for session in ("alice", "bob", "carol"):
        await ask(session, "learn spanish")
    assert await ask("alice", "tell me more") == "companion"
    assert await ask("carol", "tell me more") == "language_tutor"
