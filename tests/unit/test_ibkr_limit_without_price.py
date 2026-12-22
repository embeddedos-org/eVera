"""ibkr_trade must not turn a limit or stop order into a market order.

Any order that was not a limit order with a price was sent as a market order,
so "limit" without ``limit_price`` and "stop" could fill at any price.
``ib_insync`` is replaced by a double: no connection is made.
"""

from __future__ import annotations

import sys
import types
from types import SimpleNamespace

import pytest

from vera.brain.agents import brokers


class _Sleep:
    """Works whether the caller awaits the result or not."""

    def __await__(self):
        return iter(())


@pytest.fixture
def placed(monkeypatch):
    orders = []

    class _IB:
        async def connectAsync(self, *args, **kwargs):
            pass

        async def qualifyContractsAsync(self, contract):
            pass

        def placeOrder(self, contract, order):
            orders.append(order)
            return SimpleNamespace(
                order=SimpleNamespace(orderId=1), orderStatus=SimpleNamespace(status="Submitted")
            )

        def sleep(self, secs):
            return _Sleep()

        def disconnect(self):
            pass

    module = types.ModuleType("ib_insync")
    module.IB = _IB
    module.Stock = lambda *args: args
    module.MarketOrder = lambda side, qty: ("market", side, qty)
    module.LimitOrder = lambda side, qty, price: ("limit", side, qty, price)
    monkeypatch.setitem(sys.modules, "ib_insync", module)
    monkeypatch.setattr(brokers, "_log_trade", lambda *args: None)
    monkeypatch.setattr("asyncio.sleep", lambda secs: _Sleep())
    return orders


async def _buy(**kwargs):
    return await brokers.IBKRTradeTool().execute(action="buy", symbol="AAPL", quantity=1, **kwargs)


@pytest.mark.parametrize("price", [{}, {"limit_price": None}, {"limit_price": 0}])
async def test_limit_order_without_a_price_is_refused(placed, price):
    result = await _buy(order_type="limit", **price)

    assert placed == []
    assert result["status"] == "error"
    assert "limit_price" in result["message"]


async def test_unsupported_order_type_is_refused(placed):
    result = await _buy(order_type="stop", limit_price=90.0)

    assert placed == []
    assert result["status"] == "error"
    assert "stop" in result["message"]


@pytest.mark.parametrize("order_type", [{}, {"order_type": ""}, {"order_type": "MARKET"}])
async def test_market_order_still_works(placed, order_type):
    result = await _buy(**order_type)

    assert result["status"] == "success"
    assert placed == [("market", "BUY", 1)]


async def test_limit_order_with_a_price_still_works(placed):
    result = await _buy(order_type="limit", limit_price=99.5)

    assert result["status"] == "success"
    assert placed == [("limit", "BUY", 1, 99.5)]
