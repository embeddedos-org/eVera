"""The mobile agent must see the devices that connect to /ws/mobile."""

from __future__ import annotations

from vera.brain.agents import AGENT_REGISTRY
from vera.brain.agents.mobile import MobileControlAgent


class FakeWebSocket:
    """Answers every device_command the way the mobile app does."""

    def __init__(self, session):
        self._session = session

    async def send_json(self, msg):
        self._session["pending"].pop(msg["id"]).set_result({"success": True, "data": msg["command"]})


def connect_device(sessions):
    session = {"capabilities": [], "platform": "android", "pending": {}}
    session["websocket"] = FakeWebSocket(session)
    sessions["mobile-1"] = session


async def test_agent_from_the_registry_reaches_a_connected_device(monkeypatch):
    from vera.app import create_app

    agent = MobileControlAgent()  # built like this by the registry
    monkeypatch.setitem(AGENT_REGISTRY, "mobile_controller", agent)
    app = create_app(brain=None)

    connect_device(app.state.mobile_sessions)
    result = await agent.get_tool("mobile_device_info").execute()

    assert result == {"status": "success", "data": "device_info", "message": ""}


async def test_device_that_connects_after_construction_is_seen():
    sessions: dict = {}
    agent = MobileControlAgent(mobile_sessions=sessions)

    connect_device(sessions)
    result = await agent.get_tool("mobile_device_info").execute()

    assert result["status"] == "success"


def test_app_starts_without_the_mobile_agent(monkeypatch):
    from vera.app import create_app

    monkeypatch.delitem(AGENT_REGISTRY, "mobile_controller", raising=False)

    assert create_app(brain=None).state.mobile_sessions == {}
