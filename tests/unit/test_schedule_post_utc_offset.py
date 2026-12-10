"""Social posts scheduled with an ISO time that has a UTC offset.

``schedule_post`` accepts an ISO datetime. One with an offset ("...Z" or
"+05:30") was parsed timezone-aware, and comparing it with the naive
``datetime.now()`` raised TypeError, so the post was never scheduled.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest

from vera import scheduler as scheduler_module
from vera.brain.agents import content_creator
from vera.brain.agents.content_creator import SchedulePostTool
from vera.scheduler import ProactiveScheduler


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(content_creator, "DATA_DIR", tmp_path)
    monkeypatch.setattr(scheduler_module, "DATA_DIR", tmp_path)
    return tmp_path


def _local_naive(aware: datetime) -> datetime:
    return aware.astimezone().replace(tzinfo=None)


@pytest.mark.parametrize("suffix", ["Z", "+00:00", "+05:30", "-08:00"])
async def test_schedule_post_accepts_an_offset(data_dir, suffix):
    when = datetime(2030, 1, 2, 9, 30).isoformat() + suffix
    result = await SchedulePostTool().execute(platform="linkedin", content="launch", schedule_at=when)

    assert result["status"] == "success"
    post = result["post"]
    stored = datetime.fromisoformat(post["schedule_at"])
    assert stored.tzinfo is None
    assert stored == _local_naive(datetime.fromisoformat(when))
    assert post["status"] == "scheduled"
    on_disk = json.loads((data_dir / "scheduled_posts.json").read_text())
    assert [p["schedule_at"] for p in on_disk] == [post["schedule_at"]]


async def test_past_offset_time_is_ready_now(data_dir):
    when = (datetime.now(UTC) - timedelta(hours=2)).isoformat()
    result = await SchedulePostTool().execute(platform="twitter", content="late", schedule_at=when)

    assert result["status"] == "success"
    assert result["post"]["status"] == "ready"


async def test_naive_iso_time_is_unchanged(data_dir):
    result = await SchedulePostTool().execute(platform="linkedin", content="launch", schedule_at="2030-01-02T09:30:00")

    assert result["post"]["schedule_at"] == "2030-01-02T09:30:00"
    assert result["post"]["status"] == "scheduled"


async def test_offset_post_is_published_when_due(data_dir, monkeypatch):
    # Create the post while the clock reads an hour earlier, so a time one
    # minute ago (given in UTC) is still in the future and gets "scheduled".
    class _HourEarlier(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.now(tz) - timedelta(hours=1)

    monkeypatch.setattr(content_creator, "datetime", _HourEarlier)
    due = (datetime.now(UTC) - timedelta(minutes=1)).isoformat()
    result = await SchedulePostTool().execute(platform="instagram", content="due", schedule_at=due)
    assert result["post"]["status"] == "scheduled"

    received: list[dict] = []
    sched = ProactiveScheduler()

    async def record(notification: dict) -> None:
        received.append(notification)

    sched.add_notification_handler(record)
    await sched._check_scheduled_posts()

    assert [n["type"] for n in received] == ["content_publish"]
    on_disk = json.loads((data_dir / "scheduled_posts.json").read_text())
    assert [p["status"] for p in on_disk] == ["ready_to_publish"]
