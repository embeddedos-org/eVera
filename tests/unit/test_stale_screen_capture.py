"""A failed capture must not hand back the previous screenshot. No real capture tool is run."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import pytest

from vera.brain.agents import vision
from vera.brain.agents.vision import ScreenCaptureTool


@pytest.fixture
def screenshot(tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(tmp_path))
    return tmp_path / "vera_screen.png"


@pytest.mark.parametrize("system", ["Windows", "Darwin", "Linux"])
async def test_failed_capture_is_an_error(screenshot, monkeypatch, system):
    screenshot.write_bytes(b"old screen")
    monkeypatch.setattr(vision, "SYSTEM", system)
    monkeypatch.setattr(subprocess, "run", lambda cmd, **_kw: subprocess.CompletedProcess(cmd, 1))

    result = await ScreenCaptureTool().execute()

    assert result == {"status": "error", "message": "Screenshot capture failed"}


async def test_successful_capture_replaces_the_old_one(screenshot, monkeypatch):
    screenshot.write_bytes(b"old screen")

    def capture(cmd, **_kw):
        Path(cmd[-1]).write_bytes(b"new")
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(vision, "SYSTEM", "Darwin")
    monkeypatch.setattr(subprocess, "run", capture)

    result = await ScreenCaptureTool().execute()

    assert result == {"status": "success", "path": str(screenshot), "size": 3}
    assert screenshot.read_bytes() == b"new"
