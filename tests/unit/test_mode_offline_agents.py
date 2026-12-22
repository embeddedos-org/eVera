"""Regression tests: agents that work offline are available in the offline modes."""

from __future__ import annotations

import pytest

from vera.brain.router import TierRouter
from vera.operating_mode import ModeManager, OperatingMode


def _manager(mode: str) -> ModeManager:
    """Create a ModeManager without touching the singleton."""
    manager = object.__new__(ModeManager)
    manager._initialized = True
    manager._mode = OperatingMode(mode)
    return manager


@pytest.mark.parametrize("mode", ["local", "lan", "www"])
@pytest.mark.parametrize("agent", ["local", "codebase_indexer"])
def test_offline_agents_are_available_in_every_mode(mode, agent):
    assert _manager(mode).is_agent_available(agent) is True


def test_a_request_routed_to_the_codebase_indexer_is_served_in_local_mode():
    decision = TierRouter(provider_manager=None).classify_by_keywords("index the codebase")
    assert decision.agent_name == "codebase_indexer"
    assert _manager("local").is_agent_available(decision.agent_name) is True


def test_lan_agent_needs_lan_or_www_mode():
    assert _manager("lan").is_agent_available("lan") is True
    assert _manager("www").is_agent_available("lan") is True
    assert _manager("local").is_agent_available("lan") is False


@pytest.mark.parametrize("mode", ["local", "lan"])
@pytest.mark.parametrize("agent", ["www", "live_trader", "browser", "researcher"])
def test_internet_agents_stay_blocked(mode, agent):
    assert _manager(mode).is_agent_available(agent) is False
