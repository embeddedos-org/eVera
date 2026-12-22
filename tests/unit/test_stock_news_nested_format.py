"""stock_news must read both article formats that yfinance has used."""

from __future__ import annotations

import sys
import types

from vera.brain.agents.income import StockNewsTool


def _fake_yfinance(monkeypatch, tickers: dict) -> None:
    """Serve ticker attributes from a dict; an unknown symbol raises like a failed request."""

    def ticker(symbol: str):
        if symbol not in tickers:
            raise ConnectionError("no network")
        return types.SimpleNamespace(**tickers[symbol])

    monkeypatch.setitem(sys.modules, "yfinance", types.SimpleNamespace(Ticker=ticker))


async def _article(monkeypatch, item: dict) -> dict:
    _fake_yfinance(monkeypatch, {"ACME": {"news": [item]}})
    result = await StockNewsTool().execute(symbol="ACME")
    assert result["status"] == "success"
    (article,) = result["news"]
    return article


async def test_nested_format(monkeypatch):
    content = {
        "title": "Acme beats estimates",
        "provider": {"displayName": "Newswire"},
        "canonicalUrl": {"url": "https://example.com/1"},
        "pubDate": "2026-03-02T10:00:00Z",
    }
    assert await _article(monkeypatch, {"id": "1", "content": content}) == {
        "title": "Acme beats estimates",
        "publisher": "Newswire",
        "link": "https://example.com/1",
        "published": "2026-03-02T10:00:00Z",
    }


async def test_nested_format_with_null_fields(monkeypatch):
    content = {
        "title": "Acme",
        "provider": None,
        "canonicalUrl": None,
        "clickThroughUrl": {"url": "https://example.com/2"},
    }
    article = await _article(monkeypatch, {"id": "2", "content": content})
    assert (article["title"], article["publisher"], article["link"]) == ("Acme", "", "https://example.com/2")


async def test_flat_format_unchanged(monkeypatch):
    item = {"title": "Old", "publisher": "Wire", "link": "https://example.com/3", "providerPublishTime": 1700000000}
    assert await _article(monkeypatch, item) == {
        "title": "Old",
        "publisher": "Wire",
        "link": "https://example.com/3",
        "published": 1700000000,
    }
