"""smart_trade must report a broker failure, not re-place the order elsewhere.

When Alpaca was configured but returned an error, the router went on to IBKR
and then to a paper trade, and reported ``success`` with the note "No broker
configured".  No broker is contacted here: every broker tool is a double.
"""

from __future__ import annotations

import sys
import types

import pytest

from vera.brain.agents import brokers, income


class _Recorder:
    def __init__(self, result):
        self.result = result
        self.calls = []

    async def execute(self, **kwargs):
        self.calls.append(kwargs)
        return dict(self.result)


@pytest.fixture
def router(monkeypatch):
    class _Price:
        async def execute(self, **kwargs):
            return {"status": "success", "price": 10.0}

    monkeypatch.setattr(income, "GetStockPriceTool", _Price)
    monkeypatch.setattr(brokers, "ALPACA_API_KEY", "")
    monkeypatch.setitem(sys.modules, "ib_insync", None)  # import raises ImportError
    tool = brokers.SmartTradeTool()
    tool._alpaca = _Recorder({"status": "error", "message": "insufficient buying power"})
    tool._ibkr = _Recorder({"status": "error", "message": "IBKR connection failed"})
    tool._paper = _Recorder({"status": "success"})
    return tool


def _install_ib_insync(monkeypatch):
    module = types.ModuleType("ib_insync")
    module.IB = object
    monkeypatch.setitem(sys.modules, "ib_insync", module)


async def _buy(tool):
    return await tool.execute(action="buy", symbol="AAPL", quantity=2)


async def test_alpaca_error_is_returned_and_nothing_else_is_tried(router, monkeypatch):
    monkeypatch.setattr(brokers, "ALPACA_API_KEY", "test-key")
    _install_ib_insync(monkeypatch)

    result = await _buy(router)

    assert result == {"status": "error", "message": "insufficient buying power"}
    assert router._ibkr.calls == []
    assert router._paper.calls == []


async def test_ibkr_error_is_returned_instead_of_a_paper_trade(router, monkeypatch):
    _install_ib_insync(monkeypatch)

    result = await _buy(router)

    assert result == {"status": "error", "message": "IBKR connection failed"}
    assert router._paper.calls == []


async def test_paper_trade_is_used_when_no_broker_is_available(router):
    result = await _buy(router)

    assert result["status"] == "success"
    assert "No broker configured" in result["note"]
    assert len(router._paper.calls) == 1


async def test_alpaca_success_is_unchanged(router, monkeypatch):
    monkeypatch.setattr(brokers, "ALPACA_API_KEY", "test-key")
    router._alpaca.result = {"status": "success", "order_id": "1"}

    result = await _buy(router)

    assert result["order_id"] == "1"
    assert result["estimated_value"] == 20.0
    assert result["needs_confirmation"] is False
