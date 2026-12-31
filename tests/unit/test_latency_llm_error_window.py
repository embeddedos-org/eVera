"""LLM error rate and request latency are measured over a recent window.

The ``high_llm_error_rate`` and ``high_latency`` alerts read them. With
averages since start-up, an old incident kept an alert active and a new one
was hidden by earlier traffic.
"""

from __future__ import annotations

import time

import pytest

from vera.monitoring.alerts import AlertManager
from vera.monitoring.metrics import MetricsCollector


class FakeClock:
    now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock(monkeypatch):
    fake = FakeClock()
    monkeypatch.setattr(time, "monotonic", fake)
    return fake


def _llm(metrics: MetricsCollector, n: int, error: bool = False) -> None:
    for _ in range(n):
        metrics.record_llm_call("ollama", "m", "SPECIALIST", tokens=1, latency_ms=10.0, error=error)


def _requests(metrics: MetricsCollector, n: int, latency_ms: float) -> None:
    for _ in range(n):
        metrics.record_request("GET", "/api/status", 200, latency_ms)


def _active(manager: AlertManager) -> set[str]:
    manager.check()
    return {a["name"] for a in manager.get_alerts()}


def test_values_inside_the_window(clock):
    metrics = MetricsCollector()
    _llm(metrics, 3)
    _llm(metrics, 1, error=True)
    _requests(metrics, 1, 100.0)
    _requests(metrics, 1, 200.0)
    assert metrics.get_llm_error_rate() == 0.25
    assert metrics.get_avg_request_latency() == 150.0


def test_empty_window_is_zero(clock):
    metrics = MetricsCollector()
    _llm(metrics, 1, error=True)
    _requests(metrics, 1, 100.0)
    clock.now += 301
    assert metrics.get_llm_error_rate() == 0.0
    assert metrics.get_avg_request_latency() == 0.0


def test_llm_alert_resolves_after_recovery(clock):
    metrics = MetricsCollector()
    manager = AlertManager(metrics)
    _llm(metrics, 5, error=True)
    assert "high_llm_error_rate" in _active(manager)
    clock.now += 600
    _llm(metrics, 5)
    assert "high_llm_error_rate" not in _active(manager)


def test_llm_outage_after_a_long_healthy_run_fires(clock):
    metrics = MetricsCollector()
    manager = AlertManager(metrics)
    _llm(metrics, 200)
    clock.now += 3600
    _llm(metrics, 5, error=True)
    assert "high_llm_error_rate" in _active(manager)


def test_latency_alert_follows_recent_requests(clock):
    metrics = MetricsCollector()
    manager = AlertManager(metrics)
    _requests(metrics, 200, 10.0)
    clock.now += 3600
    _requests(metrics, 5, 9000.0)
    assert "high_latency" in _active(manager)
    clock.now += 600
    _requests(metrics, 5, 10.0)
    assert "high_latency" not in _active(manager)


def test_reset_clears_the_window(clock):
    metrics = MetricsCollector()
    _llm(metrics, 2, error=True)
    _requests(metrics, 2, 100.0)
    metrics.reset()
    assert metrics.get_llm_error_rate() == 0.0
    assert metrics.get_avg_request_latency() == 0.0
