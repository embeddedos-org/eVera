"""Regression tests for issue #145 — Slack signatures cover the raw bytes.

Slack computes its HMAC over the exact bytes it transmitted. Hashing a dict
that has been parsed and re-serialised (``json.dumps``) produces a different
base string -- key order and, in practice, separator whitespace differ -- so
the signature never matches and every genuine event is rejected.

The defect these tests pin down had two halves:

1. ``_verify_slack_signature`` hashed ``json.dumps(body)``.
2. ``slack_webhook`` never handed the raw bytes to ``handle_slack_event``,
   so the ``raw_body`` default of ``b""`` was used and verification still
   failed even after half 1 was fixed.

Test 2 is the one that fails if the call site is left unwired.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time

import pytest

SECRET = "8f742231b10e8888abcd99yyyzzz85a5"

# Compact separators, the way Slack actually puts bytes on the wire. The
# contrast with json.dumps' default ", "/": " spacing is the whole bug.
RAW = b'{"type":"event_callback","event":{"type":"reaction_added"}}'


def _signed_headers(raw: bytes, secret: str = SECRET, ts: str | None = None) -> dict:
    """Build the headers Slack would send for ``raw``."""
    ts = ts or str(int(time.time()))
    sig = "v0=" + hmac.new(secret.encode(), b"v0:" + ts.encode() + b":" + raw, hashlib.sha256).hexdigest()
    return {"x-slack-request-timestamp": ts, "x-slack-signature": sig}


@pytest.fixture
def signing_secret(monkeypatch):
    """Configure a signing secret on the already-imported module."""
    from vera import messaging

    monkeypatch.setattr(messaging, "SLACK_SIGNING_SECRET", SECRET)
    monkeypatch.setattr(messaging, "SLACK_BOT_TOKEN", "")
    return messaging


class _Brain:
    async def process(self, *args, **kwargs):  # pragma: no cover
        raise AssertionError("brain must not be reached by these payloads")


@pytest.mark.asyncio
async def test_handler_accepts_genuine_signature_over_raw_bytes(signing_secret):
    """A correctly signed request verifies when the raw bytes are supplied."""
    messaging = signing_secret
    result = await messaging.handle_slack_event(json.loads(RAW), _signed_headers(RAW), _Brain(), raw_body=RAW)
    assert result == {"status": "ok"}


@pytest.mark.asyncio
async def test_handler_rejects_when_raw_bytes_are_withheld(signing_secret):
    """Omitting raw_body fails closed rather than accepting unverified input."""
    messaging = signing_secret
    result = await messaging.handle_slack_event(json.loads(RAW), _signed_headers(RAW), _Brain())
    assert result == {"error": "Invalid signature"}


@pytest.mark.asyncio
async def test_handler_rejects_a_tampered_body(signing_secret):
    """Signature is over the bytes: altering them after signing is caught."""
    messaging = signing_secret
    headers = _signed_headers(RAW)
    tampered = RAW.replace(b"reaction_added", b"reaction_remove")
    result = await messaging.handle_slack_event(json.loads(tampered), headers, _Brain(), raw_body=tampered)
    assert result == {"error": "Invalid signature"}


def test_webhook_route_forwards_the_signed_bytes(signing_secret):
    """The /webhook/slack route must pass the raw bytes it received.

    This is the half-2 regression: if slack_webhook parses the body and calls
    handle_slack_event without raw_body, a genuine Slack event is rejected
    even though _verify_slack_signature itself is correct.
    """
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from vera.app import create_app

    client = TestClient(create_app(brain=None))
    response = client.post(
        "/webhook/slack",
        content=RAW,
        headers={**_signed_headers(RAW), "content-type": "application/json"},
    )

    assert response.status_code == 200
    assert response.json() != {"error": "Invalid signature"}
