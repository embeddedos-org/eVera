"""Saying "no" over the WebSocket must cancel the pending action (vera/app.py)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from vera.app import create_app
from vera.core import VeraBrain, VeraResponse


class Brain:
    """VeraBrain's pending-action methods without its subsystems."""

    store_pending_action = VeraBrain.store_pending_action
    confirm_action = VeraBrain.confirm_action

    def __init__(self) -> None:
        self.memory_vault = MagicMock()
        self.memory_vault.recall_fact.return_value = None
        self.scheduler = MagicMock()
        self.start = AsyncMock()
        self.stop = AsyncMock()
        self.processed: list[str] = []

    async def process(self, transcript, session_id=None, **kwargs):
        self.processed.append(transcript)
        if len(self.processed) == 1:
            action = {"agent": "operator", "intent": "execute_script", "transcript": transcript}
            self.store_pending_action(session_id, action)
            return VeraResponse("Should I go ahead?", "operator", "executor", needs_confirmation=True)
        return VeraResponse("ran", "operator", "executor")


def say(ws, text: str) -> dict:
    ws.send_json({"type": "transcript", "data": text})
    return ws.receive_json()


@pytest.mark.parametrize("refusal", ["no", "cancel", "never mind"])
def test_refused_action_cannot_be_confirmed_later(refusal):
    brain = Brain()
    with TestClient(create_app(brain)) as client, client.websocket_connect("/ws") as ws:
        ws.receive_json()  # greeting
        assert say(ws, "run cleanup.sh")["needs_confirmation"] is True
        assert "cancelled" in say(ws, refusal)["response"]
        assert "No pending action" in say(ws, "ok")["response"]
    assert brain.processed == ["run cleanup.sh"]


def test_yes_still_confirms():
    brain = Brain()
    with TestClient(create_app(brain)) as client, client.websocket_connect("/ws") as ws:
        ws.receive_json()
        say(ws, "run cleanup.sh")
        assert say(ws, "yes")["intent"] == "confirm"
    assert brain.processed == ["run cleanup.sh", "run cleanup.sh"]
