"""The car and watch clients must read the reply from the key the server uses.

Kotlin and Swift are not compiled in this test suite, so this compares the key
each client reads with a real message from the server's /ws endpoint.
"""

from __future__ import annotations

import re
from pathlib import Path
from unittest.mock import MagicMock

import pytest

ROOT = Path(__file__).resolve().parents[2]

CLIENTS = [
    "mobile/android/automotive/src/main/java/com/patchava/vera/auto/VeraAutoClient.kt",
    "mobile/android/wear/src/main/java/com/patchava/vera/wear/VeraWearClient.kt",
    "mobile/ios/VeraCarPlay/VeraCarPlayClient.swift",
]


@pytest.fixture(scope="module")
def server_message():
    from fastapi.testclient import TestClient

    from vera.app import create_app

    brain = MagicMock()
    brain.memory_vault.recall_fact.return_value = None
    with TestClient(create_app(brain)).websocket_connect("/ws") as ws:
        return ws.receive_json()


@pytest.mark.parametrize("client", CLIENTS)
def test_client_reads_the_reply_text(client, server_message):
    source = (ROOT / client).read_text(encoding="utf-8")
    content = re.search(r"\b(?:val|let) content = (.*?)\n\s*if ", source, re.DOTALL).group(1)
    keys = re.findall(r'(?:optString\(|json\[)"(\w+)"', content)

    assert server_message["type"] == "response"
    assert isinstance(server_message["response"], str) and server_message["response"]
    assert any(server_message.get(key) == server_message["response"] for key in keys), keys
