"""The /events/stream SSE endpoint (vera/app.py)."""

from __future__ import annotations

import asyncio
import json
from unittest.mock import MagicMock

import pytest

import vera.app as app_module
from vera.app import create_app
from vera.events.bus import MAX_EVENT_LOG, EventBus


class Stream:
    """Reads /events/stream one poll at a time, without real sleeps."""

    def __init__(self, monkeypatch, bus: EventBus) -> None:
        self.bus = bus
        self.polled = asyncio.Event()
        self.resume = asyncio.Event()
        self.received: list[int] = []

        async def sleep(_seconds):
            self.polled.set()
            await self.resume.wait()
            self.resume.clear()

        monkeypatch.setattr(app_module, "asyncio", MagicMock(sleep=sleep))
        brain = MagicMock(get_event_log=bus.get_recent_events)
        [route] = [r for r in create_app(brain).routes if getattr(r, "path", "") == "/events/stream"]
        self.endpoint = route.endpoint

    async def read(self) -> None:
        response = await self.endpoint()
        async for chunk in response.body_iterator:
            self.received.append(json.loads(chunk.removeprefix("data: "))["data"]["n"])

    async def poll(self) -> list[int]:
        """Let the endpoint poll once and return what it sent."""
        self.received.clear()
        self.polled.clear()
        self.resume.set()
        await self.polled.wait()
        return list(self.received)


@pytest.fixture
async def stream(monkeypatch):
    stream = Stream(monkeypatch, EventBus())
    task = asyncio.create_task(stream.read())
    await stream.polled.wait()
    yield stream
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)


def log(bus: EventBus, *numbers: int) -> None:
    for n in numbers:
        bus._event_log.append({"type": "session_started", "data": {"n": n}, "timestamp": 0.0})


async def test_events_keep_coming_after_the_log_is_full(stream):
    first = list(range(MAX_EVENT_LOG))
    log(stream.bus, *first)
    assert await stream.poll() == first

    log(stream.bus, 100, 101)
    assert await stream.poll() == [100, 101]
    assert await stream.poll() == []

    log(stream.bus, 102)
    assert await stream.poll() == [102]


async def test_burst_larger_than_the_log_sends_what_is_left(stream):
    log(stream.bus, 0)
    assert await stream.poll() == [0]
    log(stream.bus, *range(1, 151))
    assert await stream.poll() == list(range(51, 151))
