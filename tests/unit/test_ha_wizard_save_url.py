"""The smart home wizard must carry the URL from step=url to step=token."""

from __future__ import annotations

import httpx
import pytest

from vera.brain.agents.home_controller import SmartHomeSetupTool
from vera.utils.env_writer import read_env_value

URL = "http://ha.test:8123"


@pytest.fixture
def home_assistant(monkeypatch, tmp_path):
    """Run in an empty directory with a stub Home Assistant that accepts the token 'good'."""
    monkeypatch.chdir(tmp_path)
    state = {"root_status": 401}

    class FakeClient:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_exc):
            return False

        async def get(self, url, headers=None):
            assert url == f"{URL}/api/"
            authorised = (headers or {}).get("Authorization") == "Bearer good"
            return httpx.Response(200 if authorised else state["root_status"])

    monkeypatch.setattr(httpx, "AsyncClient", FakeClient)
    return state


async def test_first_time_setup_completes(home_assistant):
    wizard = SmartHomeSetupTool()

    assert (await wizard.execute(step="url", value=f"{URL}/"))["status"] == "success"
    result = await wizard.execute(step="token", value="good")

    assert result["status"] == "success", result
    assert read_env_value("VERA_HA_URL") == URL
    assert read_env_value("VERA_HA_TOKEN") == "good"


async def test_unusable_url_is_not_saved(home_assistant):
    home_assistant["root_status"] = 404

    result = await SmartHomeSetupTool().execute(step="url", value=URL)

    assert result["status"] == "error"
    assert read_env_value("VERA_HA_URL") is None
