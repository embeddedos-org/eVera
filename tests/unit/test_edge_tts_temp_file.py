"""EdgeTTSEngine.speak() must not leave its temporary MP3 behind.

edge-tts and the audio player are replaced by stand-ins, so the tests need
no network and play no sound.
"""

from __future__ import annotations

import logging
import os
import sys
import tempfile
import threading
import types
from pathlib import Path

import pytest

from vera.action.tts import EdgeTTSEngine

AUDIO = b"ID3 stand-in audio"


class FakePlayer:
    """Stands in for the player process: runs until the test lets it finish."""

    def __init__(self, cmd: list[str]) -> None:
        self.cmd = cmd
        self.waited_for = threading.Event()
        self.finished = threading.Event()

    def wait(self, timeout: float | None = None) -> int:
        self.waited_for.set()
        self.finished.wait(10)
        return 0


@pytest.fixture
def temp_dir(tmp_path, monkeypatch) -> Path:
    """Make the engine create its temp file in a folder the test can list."""
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    return tmp_path


@pytest.fixture
def edge_tts(monkeypatch):
    """A stand-in edge_tts module whose save() writes AUDIO."""
    module = types.ModuleType("edge_tts")

    class Communicate:
        def __init__(self, text: str, voice: str) -> None:
            self.text = text

        async def save(self, path: str) -> None:
            if module.fail:
                raise RuntimeError("no connection")
            Path(path).write_bytes(AUDIO)

    module.Communicate = Communicate
    module.fail = False
    monkeypatch.setitem(sys.modules, "edge_tts", module)
    return module


@pytest.fixture
def players(monkeypatch):
    """Record every player that speak() starts; nothing is really run."""
    started: list[FakePlayer] = []
    missing: set[str] = set()

    def fake_popen(cmd, **kwargs):
        if cmd[0] in missing:
            raise FileNotFoundError(cmd[0])
        player = FakePlayer(cmd)
        started.append(player)
        return player

    monkeypatch.setattr("subprocess.Popen", fake_popen)
    started_and_missing = types.SimpleNamespace(started=started, missing=missing)
    yield started_and_missing
    for player in started:
        player.finished.set()


def _use_system(monkeypatch, name: str) -> None:
    monkeypatch.setattr("platform.system", lambda: name)


def _mp3_files(folder: Path) -> list[Path]:
    return sorted(folder.glob("*.mp3"))


def _wait_for_cleanup() -> None:
    """The cleanup runs on a thread: wait until every such thread has ended."""
    for thread in threading.enumerate():
        if thread.name == "tts-temp-cleanup":
            thread.join(5)
            assert not thread.is_alive()


def _removed(folder: Path) -> bool:
    """True when no MP3 is left in *folder* after the cleanup has run."""
    _wait_for_cleanup()
    return not _mp3_files(folder)


def _warnings(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name == "vera.action.tts" and r.levelno == logging.WARNING]


@pytest.mark.parametrize("system", ["Windows", "Darwin", "Linux"])
async def test_file_is_kept_while_the_player_runs(system, temp_dir, edge_tts, players, monkeypatch):
    _use_system(monkeypatch, system)

    await EdgeTTSEngine().speak("Hello")

    assert len(players.started) == 1
    files = _mp3_files(temp_dir)
    assert len(files) == 1
    assert files[0].read_bytes() == AUDIO
    player = players.started[0]
    if system == "Windows":  # the path is part of a PowerShell command
        assert f'"{files[0]}"' in player.cmd[-1]
    else:
        assert player.cmd[-1] == str(files[0])
    # The cleanup is now waiting for the player and has not deleted the file.
    assert player.waited_for.wait(5)
    assert _mp3_files(temp_dir) == files


@pytest.mark.parametrize("system", ["Windows", "Darwin", "Linux"])
async def test_file_is_removed_when_the_player_exits(system, temp_dir, edge_tts, players, monkeypatch):
    _use_system(monkeypatch, system)

    await EdgeTTSEngine().speak("Hello")
    players.started[0].finished.set()

    assert _removed(temp_dir)


async def test_three_replies_leave_no_files(temp_dir, edge_tts, players, monkeypatch):
    _use_system(monkeypatch, "Darwin")
    engine = EdgeTTSEngine()

    for reply in ("One.", "Two.", "Three."):
        await engine.speak(reply)
    assert len(_mp3_files(temp_dir)) == 3
    for player in players.started:
        player.finished.set()

    assert _removed(temp_dir)


async def test_file_is_removed_when_synthesis_fails(temp_dir, edge_tts, players, monkeypatch):
    _use_system(monkeypatch, "Darwin")
    edge_tts.fail = True

    await EdgeTTSEngine().speak("Hello")

    assert players.started == []
    assert _mp3_files(temp_dir) == []


async def test_file_is_removed_when_edge_tts_is_not_installed(temp_dir, players, monkeypatch):
    _use_system(monkeypatch, "Darwin")
    monkeypatch.setitem(sys.modules, "edge_tts", None)  # makes the import fail

    await EdgeTTSEngine().speak("Hello")

    assert players.started == []
    assert _mp3_files(temp_dir) == []


async def test_file_is_removed_when_no_player_is_installed(temp_dir, edge_tts, players, monkeypatch):
    _use_system(monkeypatch, "Linux")
    players.missing.update({"mpv", "ffplay", "aplay"})

    await EdgeTTSEngine().speak("Hello")

    assert players.started == []
    assert _mp3_files(temp_dir) == []


async def test_linux_falls_back_to_the_next_player(temp_dir, edge_tts, players, monkeypatch):
    _use_system(monkeypatch, "Linux")
    players.missing.add("mpv")

    await EdgeTTSEngine().speak("Hello")

    assert [player.cmd[0] for player in players.started] == ["ffplay"]
    assert len(_mp3_files(temp_dir)) == 1
    players.started[0].finished.set()
    assert _removed(temp_dir)


async def test_speak_does_not_raise_when_the_cleanup_thread_cannot_start(
    temp_dir, edge_tts, players, monkeypatch, caplog
):
    _use_system(monkeypatch, "Darwin")

    def cannot_start(self):
        raise RuntimeError("can't start new thread")

    monkeypatch.setattr(threading.Thread, "start", cannot_start)

    with caplog.at_level(logging.WARNING, logger="vera.action.tts"):
        await EdgeTTSEngine().speak("Hello")

    # The reply is still played; the file stays and the log says which one.
    assert len(players.started) == 1
    files = _mp3_files(temp_dir)
    assert len(files) == 1
    warnings = _warnings(caplog)
    assert len(warnings) == 1
    assert str(files[0]) in warnings[0]


async def test_failed_delete_after_playback_is_logged(temp_dir, edge_tts, players, monkeypatch, caplog):
    _use_system(monkeypatch, "Darwin")

    def denied(path):
        raise PermissionError(13, "Permission denied", path)

    monkeypatch.setattr(os, "unlink", denied)

    with caplog.at_level(logging.WARNING, logger="vera.action.tts"):
        await EdgeTTSEngine().speak("Hello")
        players.started[0].finished.set()
        _wait_for_cleanup()

    files = _mp3_files(temp_dir)
    assert len(files) == 1
    warnings = _warnings(caplog)
    assert len(warnings) == 1
    assert str(files[0]) in warnings[0]
    assert "Permission denied" in warnings[0]


async def test_failed_delete_without_a_player_is_logged(temp_dir, edge_tts, players, monkeypatch, caplog):
    _use_system(monkeypatch, "Darwin")
    edge_tts.fail = True

    def denied(path):
        raise PermissionError(13, "Permission denied", path)

    monkeypatch.setattr(os, "unlink", denied)

    with caplog.at_level(logging.WARNING, logger="vera.action.tts"):
        await EdgeTTSEngine().speak("Hello")  # must not raise

    files = _mp3_files(temp_dir)
    assert len(files) == 1
    warnings = _warnings(caplog)
    assert len(warnings) == 1
    assert str(files[0]) in warnings[0]


async def test_file_already_gone_is_not_reported(temp_dir, edge_tts, players, monkeypatch, caplog):
    _use_system(monkeypatch, "Darwin")

    with caplog.at_level(logging.WARNING, logger="vera.action.tts"):
        await EdgeTTSEngine().speak("Hello")
        _mp3_files(temp_dir)[0].unlink()  # something else removed it first
        players.started[0].finished.set()
        _wait_for_cleanup()

    assert _mp3_files(temp_dir) == []
    assert _warnings(caplog) == []
