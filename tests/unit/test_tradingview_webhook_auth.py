"""Regression tests: /webhook/tradingview must authenticate the caller before trading.

verify_webhook_secret() used to return early when VERA_SERVER_WEBHOOK_SECRET
was empty (the default), so anyone who could reach the server could place
trades through the webhook. It now fails closed.
"""

from __future__ import annotations

import logging
from typing import Any
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

import vera.app as app_module
import vera.brain.agents.brokers as brokers

ORDER = {"action": "buy", "symbol": "AAPL", "quantity": 10}
SECRET = "s3cret-webhook-token"


@pytest.fixture
def trades(monkeypatch, tmp_path) -> list[dict[str, Any]]:
    """Replace the trade router and trade log so no order or file is ever written."""
    placed: list[dict[str, Any]] = []

    async def fake_execute(self, **kwargs: Any) -> dict[str, Any]:
        placed.append(kwargs)
        return {"status": "success", "order": kwargs}

    monkeypatch.setattr(brokers.SmartTradeTool, "execute", fake_execute)
    monkeypatch.setattr(brokers, "_log_trade", lambda broker, trade: TRADE_LOG.append(trade))
    TRADE_LOG.clear()
    return placed


TRADE_LOG: list[dict[str, Any]] = []


@pytest.fixture
def client_with_secret(monkeypatch):
    """Build the app with a given webhook secret and no API key."""

    def _make(secret: str) -> TestClient:
        monkeypatch.setattr(app_module.settings.server, "webhook_secret", secret)
        monkeypatch.setattr(app_module.settings.server, "api_key", "")
        return TestClient(app_module.create_app(brain=MagicMock()))

    return _make


def test_no_secret_configured_rejects_and_places_no_trade(client_with_secret, trades):
    client = client_with_secret("")

    r = client.post("/webhook/tradingview", json=ORDER)

    assert r.status_code == 503
    assert trades == []


def test_missing_header_is_rejected(client_with_secret, trades):
    client = client_with_secret(SECRET)

    r = client.post("/webhook/tradingview", json=ORDER)

    assert r.status_code == 403
    assert trades == []


def test_wrong_secret_is_rejected(client_with_secret, trades):
    client = client_with_secret(SECRET)

    r = client.post("/webhook/tradingview", json=ORDER, headers={"X-Webhook-Secret": "wrong"})

    assert r.status_code == 403
    assert trades == []


def test_correct_secret_places_trade(client_with_secret, trades):
    client = client_with_secret(SECRET)

    r = client.post("/webhook/tradingview", json=ORDER, headers={"X-Webhook-Secret": SECRET})

    assert r.status_code == 200
    assert trades == [ORDER]


# TradingView alerts cannot set custom headers, so the secret may also be sent
# as a "secret" field in the JSON body.


def test_correct_body_secret_places_trade(client_with_secret, trades):
    client = client_with_secret(SECRET)

    r = client.post("/webhook/tradingview", json={**ORDER, "secret": SECRET})

    assert r.status_code == 200
    assert trades == [ORDER]


def test_wrong_body_secret_is_rejected(client_with_secret, trades):
    client = client_with_secret(SECRET)

    r = client.post("/webhook/tradingview", json={**ORDER, "secret": "wrong"})

    assert r.status_code == 403
    assert trades == []


def test_non_string_body_secret_is_rejected(client_with_secret, trades):
    client = client_with_secret(SECRET)

    r = client.post("/webhook/tradingview", json={**ORDER, "secret": 12345})

    assert r.status_code == 403
    assert trades == []


def test_body_secret_with_no_secret_configured_is_503(client_with_secret, trades):
    client = client_with_secret("")

    r = client.post("/webhook/tradingview", json={**ORDER, "secret": "anything"})

    assert r.status_code == 503
    assert trades == []


def test_non_json_body_without_header_is_rejected(client_with_secret, trades):
    client = client_with_secret(SECRET)

    r = client.post("/webhook/tradingview", content=b"buy AAPL 10")

    assert r.status_code == 403
    assert trades == []


def test_secret_field_is_not_passed_on_or_logged(client_with_secret, trades, caplog):
    client = client_with_secret(SECRET)
    caplog.set_level(logging.DEBUG)

    r = client.post("/webhook/tradingview", json={**ORDER, "secret": SECRET})

    assert r.status_code == 200
    assert trades == [ORDER]
    assert all("secret" not in entry for entry in TRADE_LOG)
    assert SECRET not in r.text
    assert SECRET not in caplog.text
    assert SECRET not in repr(TRADE_LOG)
