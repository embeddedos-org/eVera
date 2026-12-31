"""Regression test: the Ollama health check only uses a program the image has.

The ollama/ollama image contains the ollama binary but no curl or wget. With
a check that cannot run, the services that wait for Ollama never start.
"""

from __future__ import annotations

from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

COMPOSE = Path(__file__).resolve().parents[2] / "docker-compose.yml"


def test_ollama_health_check_uses_the_ollama_binary():
    services = yaml.safe_load(COMPOSE.read_text(encoding="utf-8"))["services"]
    ollama = services["ollama"]
    assert ollama["image"].startswith("ollama/ollama")
    assert ollama["healthcheck"]["test"] == ["CMD", "ollama", "list"]
    # eVera itself waits for this check.
    assert services["vera"]["depends_on"]["ollama"]["condition"] == "service_healthy"
