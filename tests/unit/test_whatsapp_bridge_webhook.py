"""The WhatsApp bridge's webhook route exists and fails closed.

``vera/messaging/whatsapp_bridge.js`` forwarded incoming WhatsApp messages
to ``POST /webhooks/whatsapp`` on port 8765, but the server listens on 8000
and defines no such route, so every message was dropped (404).

The bridge relays every message sent to the user's own WhatsApp account,
from any contact, so the new ``POST /webhook/whatsapp`` route only reaches
the brain when the shared bridge secret matches and the sender is on
``VERA_WHATSAPP_ALLOWED_SENDERS``.
"""

from __future__ import annotations

import pytest

from vera import messaging

SECRET = "test-bridge-secret"
ALLOWED = "+1 (555) 010-0100, 447700900123"


class _Result:
    def __init__(self, response):
        self.response = response


class _RecordingBrain:
    def __init__(self):
        self.calls = []

    async def process(self, text, session_id=None):
        self.calls.append((text, session_id))
        return _Result(f"echo: {text}")


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setattr(messaging, "WHATSAPP_BRIDGE_SECRET", SECRET)
    monkeypatch.setattr(messaging, "WHATSAPP_ALLOWED_SENDERS", ALLOWED)


def _payload(sender="15550100100", text="what's on my calendar?"):
    return {"platform": "whatsapp", "provider": "wwebjs", "from": sender, "message": text}


def _headers(secret=SECRET):
    return {"x-evera-bridge-secret": secret}


async def test_allowed_sender_gets_the_brain_reply(configured):
    brain = _RecordingBrain()

    result = await messaging.handle_whatsapp_bridge_message(_payload(), _headers(), brain)

    assert result == {"status": "ok", "reply": "echo: what's on my calendar?"}
    assert brain.calls == [("what's on my calendar?", "whatsapp-15550100100")]


async def test_second_allowlist_entry_matches(configured):
    brain = _RecordingBrain()

    result = await messaging.handle_whatsapp_bridge_message(_payload(sender="447700900123"), _headers(), brain)

    assert result["status"] == "ok"


@pytest.mark.parametrize("headers", [{}, _headers("wrong"), _headers("")])
async def test_missing_or_wrong_secret_is_refused(configured, headers):
    brain = _RecordingBrain()

    result = await messaging.handle_whatsapp_bridge_message(_payload(), headers, brain)

    assert result == {"error": "Invalid bridge secret"}
    assert brain.calls == []


async def test_unset_server_secret_refuses_everything(monkeypatch):
    monkeypatch.setattr(messaging, "WHATSAPP_BRIDGE_SECRET", "")
    monkeypatch.setattr(messaging, "WHATSAPP_ALLOWED_SENDERS", ALLOWED)
    brain = _RecordingBrain()

    # An empty supplied secret must not "match" an empty configured one.
    result = await messaging.handle_whatsapp_bridge_message(_payload(), _headers(""), brain)

    assert result == {"error": "WhatsApp bridge is not configured"}
    assert brain.calls == []


@pytest.mark.parametrize(
    "sender",
    [
        "15550100999",  # a contact not on the list
        "120363012345678901@g.us",  # a group id
        "15550100100@lid",  # an opaque id whose digits equal an allowed number
        "",
    ],
)
async def test_sender_not_on_the_allowlist_is_ignored(configured, sender):
    brain = _RecordingBrain()

    result = await messaging.handle_whatsapp_bridge_message(_payload(sender=sender), _headers(), brain)

    assert result == {"status": "ignored"}
    assert "reply" not in result
    assert brain.calls == []


async def test_empty_allowlist_admits_nobody(monkeypatch):
    monkeypatch.setattr(messaging, "WHATSAPP_BRIDGE_SECRET", SECRET)
    monkeypatch.setattr(messaging, "WHATSAPP_ALLOWED_SENDERS", "")
    brain = _RecordingBrain()

    result = await messaging.handle_whatsapp_bridge_message(_payload(), _headers(), brain)

    assert result == {"status": "ignored"}
    assert brain.calls == []


@pytest.mark.parametrize("text", ["", "   "])
async def test_empty_message_is_ignored(configured, text):
    brain = _RecordingBrain()

    result = await messaging.handle_whatsapp_bridge_message(_payload(text=text), _headers(), brain)

    assert result == {"status": "ignored"}
    assert brain.calls == []


def test_route_exists_and_returns_the_reply(configured):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from vera.app import create_app

    brain = _RecordingBrain()
    client = TestClient(create_app(brain=brain))

    response = client.post("/webhook/whatsapp", json=_payload(text="hi"), headers=_headers())

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "reply": "echo: hi"}
    assert brain.calls == [("hi", "whatsapp-15550100100")]


def test_route_refuses_without_the_secret(configured):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from vera.app import create_app

    brain = _RecordingBrain()
    client = TestClient(create_app(brain=brain))

    response = client.post("/webhook/whatsapp", json=_payload())

    assert response.json() == {"error": "Invalid bridge secret"}
    assert brain.calls == []
