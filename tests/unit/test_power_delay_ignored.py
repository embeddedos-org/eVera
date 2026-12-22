"""power_control must not act immediately when a delay was asked for. Nothing here runs a real command."""

from __future__ import annotations

import platform
import subprocess

import pytest

from vera.brain.agents.computer_use_agent import PowerControlTool


@pytest.fixture
def commands(monkeypatch):
    calls: list[tuple[list[str], dict]] = []

    def fake_run(cmd, **kwargs):
        calls.append((cmd, kwargs))
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    return calls


@pytest.mark.parametrize("system", ["Linux", "Darwin"])
@pytest.mark.parametrize(
    "action, delay, expected",
    [
        ("shutdown", 600, ["shutdown", "-h", "+10"]),
        ("restart", 90, ["shutdown", "-r", "+2"]),
        ("shutdown", 1, ["shutdown", "-h", "+1"]),
        ("shutdown", 0, ["shutdown", "-h", "now"]),
        ("restart", 0, ["shutdown", "-r", "now"]),
    ],
)
async def test_posix_delay(monkeypatch, commands, system, action, delay, expected):
    monkeypatch.setattr(platform, "system", lambda: system)

    result = await PowerControlTool().execute(action=action, delay_seconds=delay)

    assert result["status"] == "success"
    assert [cmd for cmd, _ in commands] == [expected]


async def test_windows_delay_stays_in_seconds(monkeypatch, commands):
    monkeypatch.setattr(platform, "system", lambda: "Windows")

    await PowerControlTool().execute(action="shutdown", delay_seconds=90)

    assert [cmd for cmd, _ in commands] == [["shutdown", "/s", "/t", "90"]]


@pytest.mark.parametrize("system", ["Linux", "Darwin", "Windows"])
async def test_action_that_cannot_be_delayed_does_not_run(monkeypatch, commands, system):
    monkeypatch.setattr(platform, "system", lambda: system)

    result = await PowerControlTool().execute(action="sleep", delay_seconds=600)

    assert result["status"] == "error"
    assert commands == []


async def test_scheduled_shutdown_does_not_wait_on_pipes(monkeypatch, commands):
    monkeypatch.setattr(platform, "system", lambda: "Darwin")

    await PowerControlTool().execute(action="shutdown", delay_seconds=600)

    _cmd, kwargs = commands[0]
    assert kwargs.get("stderr") == subprocess.DEVNULL
    assert not kwargs.get("capture_output")
