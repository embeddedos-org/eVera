"""schedule_post understands "tomorrow" with and without a time."""

from __future__ import annotations

from datetime import datetime

import pytest

from vera.brain.agents import content_creator
from vera.brain.agents.content_creator import SchedulePostTool


class _FixedClock(datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 1, 31, 15, 45, 10)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(content_creator, "DATA_DIR", tmp_path)
    monkeypatch.setattr(content_creator, "datetime", _FixedClock)


async def _schedule(schedule_at: str) -> dict:
    return await SchedulePostTool().execute(platform="linkedin", content="Hello", schedule_at=schedule_at)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("tomorrow 9am", "2026-02-01T09:00:00"),
        ("Tomorrow at 9:30 PM", "2026-02-01T21:30:00"),
        ("tomorrow 14:05", "2026-02-01T14:05:00"),
        ("tomorrow 18", "2026-02-01T18:00:00"),
        ("tomorrow 12am", "2026-02-01T00:00:00"),
        ("tomorrow 12pm", "2026-02-01T12:00:00"),
    ],
)
async def test_tomorrow_with_a_time(text, expected):
    result = await _schedule(text)
    assert result["post"]["schedule_at"] == expected
    assert result["post"]["status"] == "scheduled"


async def test_tomorrow_alone_keeps_the_current_time():
    assert (await _schedule("tomorrow"))["post"]["schedule_at"] == "2026-02-01T15:45:10"


@pytest.mark.parametrize("text", ["tomorrow 25:00", "tomorrow 13pm", "tomorrow 0am"])
async def test_impossible_time_is_an_error(text):
    assert (await _schedule(text))["status"] == "error"
    assert content_creator._load_json("scheduled_posts.json") == []


async def test_other_text_keeps_the_one_hour_fallback():
    assert (await _schedule("someday"))["post"]["schedule_at"] == "2026-01-31T16:45:10"
