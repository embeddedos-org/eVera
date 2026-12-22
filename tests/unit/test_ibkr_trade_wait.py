"""ibkr_trade must report the order it placed.

After placing the order the tool ran ``await ib.sleep(2)``.  ``IB.sleep`` in
ib_insync is a plain function that calls ``loop.run_until_complete``, so in a
running event loop it raised: the order was live, but the caller got "IBKR
connection failed" and nothing was written to the trade log.  ``ib_insync`` is
replaced by a double whose ``sleep`` works the same way; no connection is made.
"""

from __future__ import annotations

import asyncio
import sys
import types
from types import SimpleNamespace

from vera.brain.agents import brokers


async def _no_wait(secs):
    return None


class _IB:
    @staticmethod
    def sleep(secs):
        coro = _no_wait(secs)
        try:
            asyncio.get_running_loop().run_until_complete(coro)
        finally:
            coro.close()
        return True

    async def connectAsync(self, *args, **kwargs):
        pass

    async def qualifyContractsAsync(self, contract):
        pass

    def placeOrder(self, contract, order):
        return SimpleNamespace(order=SimpleNamespace(orderId=7), orderStatus=SimpleNamespace(status="Submitted"))

    def disconnect(self):
        pass


async def test_placed_order_is_reported_and_logged(monkeypatch):
    module = types.ModuleType("ib_insync")
    module.IB = _IB
    module.Stock = lambda *args: args
    module.MarketOrder = lambda *args: args
    module.LimitOrder = lambda *args: args
    monkeypatch.setitem(sys.modules, "ib_insync", module)
    logged = []
    monkeypatch.setattr(brokers, "_log_trade", lambda broker, trade: logged.append((broker, trade["order_id"])))
    monkeypatch.setattr(asyncio, "sleep", _no_wait)

    result = await brokers.IBKRTradeTool().execute(action="buy", symbol="AAPL", quantity=1)

    assert result["status"] == "success", result
    assert result["order_id"] == 7
    assert logged == [("ibkr", 7)]
