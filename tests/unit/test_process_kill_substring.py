"""process_manager kill must only end the named process. psutil is stubbed; nothing is terminated."""

from __future__ import annotations

import pytest

psutil = pytest.importorskip("psutil")

from vera.brain.agents.computer_use_agent import ProcessManagerTool  # noqa: E402


@pytest.fixture
def terminated(monkeypatch):
    ended: list[str] = []

    class FakeProcess:
        def __init__(self, pid, name):
            self.info = {"pid": pid, "name": name}

        def terminate(self):
            ended.append(self.info["name"])

    processes = [
        FakeProcess(1, "Code"),
        FakeProcess(2, "Xcode"),
        FakeProcess(3, "codesign"),
        FakeProcess(4, None),
        FakeProcess(5, "chrome.exe"),
    ]
    monkeypatch.setattr(psutil, "process_iter", lambda _attrs=None: iter(processes))
    return ended


async def test_only_the_named_process_is_killed(terminated):
    result = await ProcessManagerTool().execute(action="kill", name="code")

    assert result == {"status": "success", "killed": [1]}
    assert terminated == ["Code"]


async def test_exe_suffix_is_optional(terminated):
    result = await ProcessManagerTool().execute(action="kill", name="Chrome")

    assert result == {"status": "success", "killed": [5]}


@pytest.mark.parametrize("kwargs", [{"name": "cod"}, {"name": "notepad"}, {"name": ""}, {}])
async def test_killing_nothing_is_an_error(terminated, kwargs):
    result = await ProcessManagerTool().execute(action="kill", **kwargs)

    assert result["status"] == "error"
    assert terminated == []
