"""DevOps tools must report a command that failed as an error.

None of them looked at the exit code, so "container not found", an unreachable
cluster or an invalid nginx config came back as ``success``.  No command is
run: ``subprocess.run`` is a double.
"""

from __future__ import annotations

import subprocess

import pytest

from vera.brain.agents import devops_agent
from vera.brain.agents.devops_agent import (
    CloudDeployTool,
    DockerComposeTool,
    DockerTool,
    KubernetesTool,
    NginxConfigTool,
)

CALLS = [
    (DockerTool, {"action": "ps"}),
    (DockerTool, {"action": "images"}),
    (DockerTool, {"action": "run", "container": "web", "image": "nginx"}),
    (DockerTool, {"action": "stop", "container": "web"}),
    (DockerTool, {"action": "rm", "container": "web"}),
    (DockerTool, {"action": "logs", "container": "web"}),
    (DockerTool, {"action": "pull", "image": "nginx"}),
    (DockerTool, {"action": "build", "image": "app"}),
    (KubernetesTool, {"action": "get", "resource": "pods"}),
    (DockerComposeTool, {"action": "up"}),
    (NginxConfigTool, {"action": "test"}),
    (NginxConfigTool, {"action": "reload"}),
    (CloudDeployTool, {"provider": "gcp", "service": "web", "action": "describe"}),
]


@pytest.fixture
def fake_run(monkeypatch):
    calls = []

    def install(returncode, stdout="", stderr=""):
        def run(cmd, **kwargs):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, returncode, stdout, stderr)

        monkeypatch.setattr(devops_agent.subprocess, "run", run)
        return calls

    return install


@pytest.mark.parametrize(("tool", "kwargs"), CALLS)
async def test_failed_command_is_an_error(fake_run, tool, kwargs):
    fake_run(1, stderr="No such container: web\n")

    result = await tool().execute(**kwargs)

    assert result == {"status": "error", "message": "No such container: web"}


async def test_failure_without_output_names_the_exit_code(fake_run):
    fake_run(125)

    result = await DockerTool().execute(action="stop", container="web")

    assert result["status"] == "error"
    assert "125" in result["message"]


@pytest.mark.parametrize(("tool", "kwargs"), CALLS)
async def test_successful_command_is_still_a_success(fake_run, tool, kwargs):
    fake_run(0, stdout="ok")

    assert (await tool().execute(**kwargs))["status"] == "success"


async def test_nginx_commands_have_no_empty_argument(fake_run):
    calls = fake_run(0)

    await NginxConfigTool().execute(action="test")
    await NginxConfigTool().execute(action="reload")

    assert calls == [["nginx", "-t"], ["nginx", "-s", "reload"]]
