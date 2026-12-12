"""SpotifyControlTool "play": resume without a query, report a search miss.

spotipy is replaced by a stand-in that records the calls, so no Spotify
account or network is needed.
"""

from __future__ import annotations

import sys
import types
from typing import Any

import pytest

from vera.brain.agents.music_agent import SpotifyControlTool


class FakeSpotify:
    def __init__(self, items: list[dict[str, Any]], calls: list[tuple[str, Any]]) -> None:
        self._items = items
        self.calls = calls

    def search(self, q: str, limit: int, type: str) -> dict[str, Any]:
        self.calls.append(("search", q))
        return {"tracks": {"items": self._items[:limit]}}

    def start_playback(self, uris: list[str] | None = None) -> None:
        self.calls.append(("start_playback", uris))

    def pause_playback(self) -> None:
        self.calls.append(("pause_playback", None))


TRACK = {"name": "Clair de Lune", "uri": "spotify:track:1", "artists": [{"name": "Debussy"}]}


def _install(monkeypatch: pytest.MonkeyPatch, items: list[dict[str, Any]]) -> list[tuple[str, Any]]:
    calls: list[tuple[str, Any]] = []
    spotipy = types.ModuleType("spotipy")
    spotipy.Spotify = lambda auth_manager=None: FakeSpotify(items, calls)  # type: ignore[attr-defined]
    oauth2 = types.ModuleType("spotipy.oauth2")
    oauth2.SpotifyOAuth = lambda **kw: object()  # type: ignore[attr-defined]
    spotipy.oauth2 = oauth2  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "spotipy", spotipy)
    monkeypatch.setitem(sys.modules, "spotipy.oauth2", oauth2)
    return calls


@pytest.mark.asyncio
async def test_play_without_query_resumes(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _install(monkeypatch, [TRACK])
    result = await SpotifyControlTool().execute(action="play")
    assert ("start_playback", None) in calls
    assert result["status"] == "success"


@pytest.mark.asyncio
async def test_pause_then_play_resumes(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _install(monkeypatch, [TRACK])
    tool = SpotifyControlTool()
    await tool.execute(action="pause")
    await tool.execute(action="play", query="")
    assert calls == [("pause_playback", None), ("start_playback", None)]


@pytest.mark.asyncio
async def test_play_with_no_search_result_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _install(monkeypatch, [])
    result = await SpotifyControlTool().execute(action="play", query="no such song")
    assert result["status"] == "error"
    assert "no such song" in result["message"]
    assert not any(name == "start_playback" for name, _ in calls)


@pytest.mark.asyncio
async def test_play_with_query_plays_the_track(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _install(monkeypatch, [TRACK])
    result = await SpotifyControlTool().execute(action="play", query="clair de lune")
    assert ("start_playback", ["spotify:track:1"]) in calls
    assert result == {"status": "success", "track": "Clair de Lune", "artist": "Debussy"}
