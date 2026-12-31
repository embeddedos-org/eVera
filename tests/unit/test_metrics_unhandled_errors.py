"""HTTP metrics for failing requests (vera/app.py)."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

import vera.app as app_module
from vera.app import create_app


@pytest.fixture
def recorded(monkeypatch):
    calls: list[tuple] = []

    def record(method, path, status_code, latency_ms):
        assert latency_ms >= 0
        calls.append((method, path, status_code))

    monkeypatch.setattr(app_module.metrics, "record_request", record)
    return calls


def test_unhandled_exception_is_recorded_as_500(recorded):
    brain = MagicMock()
    brain.get_status.side_effect = RuntimeError("boom")
    client = TestClient(create_app(brain), raise_server_exceptions=False)

    assert client.get("/status").status_code == 500
    assert recorded == [("GET", "/status", 500)]


def test_normal_responses_are_recorded_once(recorded):
    client = TestClient(create_app(MagicMock()))
    client.get("/network/zones")
    client.get("/no-such-route")
    assert recorded == [("GET", "/network/zones", 200), ("GET", "/no-such-route", 404)]
