"""Unknown lock and light actions must be refused, not mapped to unlock / turn on."""

from __future__ import annotations

import json

import pytest

from vera.brain.agents import home_controller
from vera.brain.agents.home_controller import ControlLightTool, LockDoorTool


@pytest.fixture(params=["home_assistant", "simulation"])
def service_calls(request, monkeypatch, tmp_path):
    calls: list[str] = []

    async def record(_method, endpoint, _data=None):
        calls.append(endpoint)
        return {}

    monkeypatch.setattr(home_controller, "DATA_DIR", tmp_path)
    monkeypatch.setattr(home_controller, "_ha_available", lambda: request.param == "home_assistant")
    monkeypatch.setattr(home_controller, "_ha_request", record)
    return calls


@pytest.mark.parametrize("action", ["locked", "status", "close", ""])
async def test_unknown_lock_action_does_not_touch_the_door(service_calls, tmp_path, action):
    result = await LockDoorTool().execute(door="front", action=action)

    assert result["status"] == "error"
    assert service_calls == []
    assert not (tmp_path / "home_state.json").exists()


@pytest.mark.parametrize("action", ["toggle", "turn_off", ""])
async def test_unknown_light_action_does_not_touch_the_light(service_calls, tmp_path, action):
    result = await ControlLightTool().execute(room="kitchen", action=action)

    assert result["status"] == "error"
    assert service_calls == []
    assert not (tmp_path / "home_state.json").exists()


async def test_known_actions_still_work(service_calls, tmp_path):
    for action in ("lock", "Unlock"):
        assert (await LockDoorTool().execute(door="front", action=action))["status"] == "success"
    for action in ("on", "dim", "OFF"):
        assert (await ControlLightTool().execute(room="kitchen", action=action))["status"] == "success"

    if service_calls:
        assert service_calls == [
            "services/lock/lock",
            "services/lock/unlock",
            "services/light/turn_on",
            "services/light/turn_on",
            "services/light/turn_off",
        ]
    else:
        home = json.loads((tmp_path / "home_state.json").read_text(encoding="utf-8"))
        assert home["doors"]["front"] == "unlocked"
        assert home["lights"]["kitchen"]["on"] is False
