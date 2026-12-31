"""Home Assistant settings must work from .env, where the docs and the wizard put them."""

from __future__ import annotations

import httpx
import pytest

from vera.brain.agents import home_controller
from vera.brain.agents.home_controller import ControlLightTool


@pytest.fixture
def requests(monkeypatch, tmp_path):
    """Run in an empty directory, without HA variables, and record HTTP posts."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(home_controller, "DATA_DIR", tmp_path / "data")
    monkeypatch.delenv("VERA_HA_URL", raising=False)
    monkeypatch.delenv("VERA_HA_TOKEN", raising=False)
    sent: list[tuple[str, str]] = []

    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_exc):
            return False

        async def post(self, url, headers=None, json=None):
            sent.append((url, headers["Authorization"]))
            return httpx.Response(200, json=[], request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)
    return sent


async def test_settings_from_env_file_reach_home_assistant(requests, tmp_path):
    (tmp_path / ".env").write_text("VERA_HA_URL=http://ha.test:8123/\nVERA_HA_TOKEN=abc\n", encoding="utf-8")

    result = await ControlLightTool().execute(room="kitchen", action="on")

    assert result["source"] == "home_assistant"
    assert requests == [("http://ha.test:8123/api/services/light/turn_on", "Bearer abc")]


async def test_environment_overrides_env_file(requests, tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("VERA_HA_URL=http://file.test\nVERA_HA_TOKEN=file\n", encoding="utf-8")
    monkeypatch.setenv("VERA_HA_URL", "http://env.test")
    monkeypatch.setenv("VERA_HA_TOKEN", "env")

    await ControlLightTool().execute(room="kitchen", action="on")

    assert requests == [("http://env.test/api/services/light/turn_on", "Bearer env")]


async def test_simulation_without_settings(requests):
    result = await ControlLightTool().execute(room="kitchen", action="on")

    assert result["source"] == "simulation"
    assert requests == []
