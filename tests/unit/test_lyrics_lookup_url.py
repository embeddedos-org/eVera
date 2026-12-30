"""LyricsLookupTool: the artist and the song each stay one part of the address.

httpx gets a transport that records the request and answers from a small
catalogue, so no network is needed.
"""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from vera.brain.agents.music_agent import LyricsLookupTool


def _install(monkeypatch: pytest.MonkeyPatch, *known: str) -> list[str]:
    """Serve lyrics for the *known* raw paths, 404 for the rest; return the paths asked for."""
    asked: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.raw_path.decode("ascii")
        asked.append(path)
        if path in known:
            return httpx.Response(200, json={"lyrics": "la la la"})
        return httpx.Response(404, text="Not Found")

    real_client = httpx.AsyncClient

    def client(**kw: Any) -> httpx.AsyncClient:
        return real_client(transport=httpx.MockTransport(handler), **kw)

    monkeypatch.setattr(httpx, "AsyncClient", client)
    return asked


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("artist", "song", "path"),
    [
        ("AC/DC", "Thunderstruck", "/v1/AC%2FDC/Thunderstruck"),
        ("Garbage", "#1 Crush", "/v1/Garbage/%231%20Crush"),
        ("Keane", "Is It Any Wonder?", "/v1/Keane/Is%20It%20Any%20Wonder%3F"),
        ("Crystal Waters", "100% Pure Love", "/v1/Crystal%20Waters/100%25%20Pure%20Love"),
        ("..", "Song", "/v1/%2E%2E/Song"),
        ("Artist", ".", "/v1/Artist/%2E"),
    ],
)
async def test_reserved_characters_stay_in_the_name(
    monkeypatch: pytest.MonkeyPatch, artist: str, song: str, path: str
) -> None:
    asked = _install(monkeypatch, path)
    result = await LyricsLookupTool().execute(artist=artist, song=song)
    assert asked == [path]
    assert result == {"status": "success", "lyrics": "la la la"}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("artist", "song", "path"),
    [
        ("Coldplay", "Yellow", "/v1/Coldplay/Yellow"),
        ("P!nk", "So What", "/v1/P!nk/So%20What"),
        ("Simon & Garfunkel", "Mrs. Robinson", "/v1/Simon%20&%20Garfunkel/Mrs.%20Robinson"),
        ("Beyoncé", "Déjà Vu", "/v1/Beyonc%C3%A9/D%C3%A9j%C3%A0%20Vu"),
        ("Prince", 1999, "/v1/Prince/1999"),
        ("AC%2FDC", "Back%20in%20Black", "/v1/AC%2FDC/Back%20in%20Black"),
        ("%2E%2E", "Song", "/v1/%2E%2E/Song"),
    ],
)
async def test_other_names_ask_for_the_same_address_as_before(
    monkeypatch: pytest.MonkeyPatch, artist: str, song: Any, path: str
) -> None:
    asked = _install(monkeypatch, path)
    result = await LyricsLookupTool().execute(artist=artist, song=song)
    assert asked == [path]
    assert result == {"status": "success", "lyrics": "la la la"}


@pytest.mark.asyncio
async def test_unknown_song_is_reported_as_not_found(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch)
    result = await LyricsLookupTool().execute(artist="AC/DC", song="No Such Song")
    assert result["status"] == "success"
    assert "lyrics" not in result
    assert "not found" in result["message"]
