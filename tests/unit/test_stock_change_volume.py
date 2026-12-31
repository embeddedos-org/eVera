"""stock_data must label its numbers correctly. yfinance is stubbed; no network."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from vera.brain.agents.www_agent import StockDataTool


@pytest.fixture
def quote(monkeypatch):
    def install(**fast_info):
        ticker = SimpleNamespace(fast_info=SimpleNamespace(**fast_info))
        monkeypatch.setitem(sys.modules, "yfinance", SimpleNamespace(Ticker=lambda _symbol: ticker))

    return install


async def test_change_and_volume(quote):
    quote(
        last_price=187.5,
        regular_market_previous_close=190.0,
        market_cap=2_900_000,
        last_volume=1_000,
        three_month_average_volume=55_000,
    )

    result = await StockDataTool().execute(symbol="aapl", data_type="price")

    assert result == {
        "status": "success",
        "symbol": "AAPL",
        "price": 187.5,
        "previous_close": 190.0,
        "change": -2.5,
        "market_cap": 2_900_000,
        "volume": 1_000,
    }


async def test_unknown_previous_close_gives_no_change(quote):
    quote(last_price=10.0, regular_market_previous_close=None)

    result = await StockDataTool().execute(symbol="NEW", data_type="price")

    assert result["price"] == 10.0
    assert result["change"] is None
