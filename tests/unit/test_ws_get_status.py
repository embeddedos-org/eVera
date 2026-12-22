"""The get_status message on /ws (vera/app.py)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

from fastapi.testclient import TestClient

from vera.app import create_app
from vera.core import VeraBrain
from vera.providers.manager import ProviderManager


class Brain:
    """The parts of VeraBrain the /ws route uses."""

    def __init__(self) -> None:
        self.memory_vault = MagicMock()
        self.memory_vault.recall_fact.return_value = None
        self.memory_vault.get_stats.return_value = {}
        self.memory_vault.semantic.get_all.return_value = {}
        self.scheduler = MagicMock(_tasks=[])
        self.start = AsyncMock()
        self.stop = AsyncMock()

        self.provider_manager = ProviderManager()

    get_status = VeraBrain.get_status


def test_get_status_answers_and_keeps_the_connection():
    client = TestClient(create_app(Brain()))
    with client.websocket_connect("/ws") as ws:
        ws.receive_json()  # greeting

        ws.send_json({"type": "get_status"})
        message = ws.receive_json()
        assert message["type"] == "status", message
        assert set(message["llm_usage"]["EXECUTOR"]) == {"prompt_tokens", "completion_tokens", "total_cost", "call_count"}

        ws.send_json({"type": "ping"})
        assert ws.receive_json() == {"type": "pong"}


def test_websocket_and_rest_report_the_same_usage():
    client = TestClient(create_app(Brain()))
    with client.websocket_connect("/ws") as ws:
        ws.receive_json()
        ws.send_json({"type": "get_status"})
        assert ws.receive_json().get("llm_usage") == client.get("/status").json()["llm_usage"]
