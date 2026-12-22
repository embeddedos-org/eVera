"""Regression tests: VERA_LLM_FALLBACK_ORDER accepts the form the Dockerfile sets."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from config import LLMSettings

ROOT = Path(__file__).resolve().parents[2]


def _load(monkeypatch, value: str) -> list[str]:
    monkeypatch.setenv("VERA_LLM_FALLBACK_ORDER", value)
    return LLMSettings().fallback_order


def test_comma_separated_value(monkeypatch):
    assert _load(monkeypatch, "openai, ollama,gemini") == ["openai", "ollama", "gemini"]


@pytest.mark.parametrize("name", ["Dockerfile", ".env.example"])
def test_value_shipped_in_the_repository(monkeypatch, name):
    text = (ROOT / name).read_text(encoding="utf-8")
    value = re.search(r"VERA_LLM_FALLBACK_ORDER=(\S+)", text).group(1)
    assert _load(monkeypatch, value) == ["ollama", "openai", "gemini"]


def test_json_value_still_works(monkeypatch):
    assert _load(monkeypatch, '["openai","ollama"]') == ["openai", "ollama"]


def test_default(monkeypatch):
    monkeypatch.delenv("VERA_LLM_FALLBACK_ORDER", raising=False)
    assert LLMSettings().fallback_order == ["ollama", "openai", "gemini"]
