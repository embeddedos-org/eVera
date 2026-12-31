"""docker_compose must act on the requested service only.

``service`` was used for ``logs`` and ignored for every other action, so
"restart web" restarted, and "down web" removed, the whole stack.  No command
is run: ``subprocess.run`` is a double.
"""

from __future__ import annotations

import subprocess

import pytest

from vera.brain.agents import devops_agent
from vera.brain.agents.devops_agent import DockerComposeTool


@pytest.fixture
def commands(monkeypatch):
    calls = []

    def run(cmd, **kwargs):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(devops_agent.subprocess, "run", run)
    return calls


@pytest.mark.parametrize(
    ("action", "args"),
    [
        ("up", ["up", "-d"]),
        ("down", ["down"]),
        ("ps", ["ps"]),
        ("logs", ["logs", "--tail=50"]),
        ("build", ["build"]),
        ("restart", ["restart"]),
    ],
)
async def test_service_limits_the_command(commands, action, args):
    await DockerComposeTool().execute(action=action, file="stack.yml", service="web")
    await DockerComposeTool().execute(action=action, file="stack.yml", service="")

    base = ["docker", "compose", "-f", "stack.yml", *args]
    assert commands == [[*base, "web"], base]
