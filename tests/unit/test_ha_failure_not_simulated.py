"""A failed Home Assistant request must not be reported as a simulated success."""

from __future__ import annotations

import pytest

from vera.brain.agents import home_controller
from vera.brain.agents.home_controller import (
    CheckSecurityTool,
    ControlLightTool,
    GetDevicesTool,
    LockDoorTool,
    PlayMediaTool,
    SetThermostatTool,
)

CALLS = [
    (ControlLightTool, {"room": "kitchen", "action": "on"}),
    (SetThermostatTool, {"temperature": 70, "mode": "heat"}),
    (LockDoorTool, {"door": "front", "action": "lock"}),
    (CheckSecurityTool, {}),
    (PlayMediaTool, {"media": "jazz", "device": "kitchen"}),
    (GetDevicesTool, {}),
]


@pytest.fixture
def data_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(home_controller, "DATA_DIR", tmp_path)
    return tmp_path


@pytest.mark.parametrize("tool_cls, kwargs", CALLS)
async def test_failed_request_is_an_error(monkeypatch, data_dir, tool_cls, kwargs):
    async def unreachable(*_args):
        raise ConnectionError("connection refused")

    monkeypatch.setattr(home_controller, "_ha_available", lambda: True)
    monkeypatch.setattr(home_controller, "_ha_request", unreachable)

    result = await tool_cls().execute(**kwargs)

    assert result == {
        "status": "error",
        "message": "Home Assistant request failed: connection refused",
        "source": "home_assistant",
    }
    assert not (data_dir / "home_state.json").exists()


@pytest.mark.parametrize("tool_cls, kwargs", CALLS)
async def test_simulation_still_works_when_not_configured(monkeypatch, data_dir, tool_cls, kwargs):
    monkeypatch.setattr(home_controller, "_ha_available", lambda: False)

    result = await tool_cls().execute(**kwargs)

    assert (result["status"], result["source"]) == ("success", "simulation")
