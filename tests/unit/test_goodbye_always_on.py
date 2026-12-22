"""Regression tests: saying goodbye doesn't switch off always-on voice mode."""

from __future__ import annotations

import pytest

from vera.perception import session as session_module
from vera.perception.session import SessionState, VoiceSession


class _Bus:
    def __init__(self) -> None:
        self.events: list = []

    async def publish(self, event, data=None) -> None:
        self.events.append(event)


def _session(monkeypatch, wake_word_enabled: bool) -> tuple[VoiceSession, _Bus]:
    monkeypatch.setattr(session_module.settings.voice, "wake_word_enabled", wake_word_enabled)
    bus = _Bus()
    return VoiceSession(event_bus=bus), bus


@pytest.mark.asyncio
async def test_always_on_session_stays_active(monkeypatch):
    session, bus = _session(monkeypatch, wake_word_enabled=False)
    await session.deactivate()
    assert session.is_active is True
    assert bus.events == []


@pytest.mark.asyncio
async def test_session_with_wake_word_still_ends(monkeypatch):
    session, bus = _session(monkeypatch, wake_word_enabled=True)
    await session.activate()
    await session.deactivate()
    assert session.state is SessionState.LISTENING
    assert bus.events == [session_module.EventType.SESSION_STARTED, session_module.EventType.SESSION_ENDED]
