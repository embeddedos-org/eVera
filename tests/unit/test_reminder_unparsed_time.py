"""create_reminder must not guess a time it could not read.

Unrecognised phrases ("in 2 days") used to become a reminder one hour from
now, and "in 1h 30m" dropped the minutes, both with status "success".
"""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from vera.brain.agents import life_manager
from vera.brain.agents.life_manager import CreateReminderTool

NOW = datetime(2026, 3, 2, 10, 0, 0)


class FixedDatetime(datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(life_manager, "DATA_DIR", tmp_path)
    monkeypatch.setattr(life_manager, "datetime", FixedDatetime)
    return tmp_path


@pytest.mark.parametrize(
    "when, delta",
    [
        ("in 1h 30m", timedelta(hours=1, minutes=30)),
        ("in 1h30m", timedelta(hours=1, minutes=30)),
        ("in 1 hour and 5 minutes", timedelta(hours=1, minutes=5)),
        ("in 2 days", timedelta(days=2)),
        ("in 1 week", timedelta(weeks=1)),
        # Already worked before.
        ("in 5m", timedelta(minutes=5)),
        ("in 45 sec", timedelta(seconds=45)),
        ("in 2 hours", timedelta(hours=2)),
        ("in an hour", timedelta(hours=1)),
    ],
)
async def test_relative_times(data_dir, when, delta):
    result = await CreateReminderTool().execute(text="call", when=when)
    assert result["status"] == "success"
    assert datetime.fromisoformat(result["reminder"]["trigger_at"]) == NOW + delta


@pytest.mark.parametrize("when", ["in 5 months", "tomorrow at 9:00", "next friday", "in 1.5 hours", "soon"])
async def test_unreadable_time_is_an_error_and_saves_nothing(data_dir, when):
    result = await CreateReminderTool().execute(text="call", when=when)
    assert result["status"] == "error"
    assert when in result["message"]
    assert not (data_dir / "reminders.json").exists()


async def test_other_formats_unchanged(data_dir):
    tool = CreateReminderTool()
    assert tool._parse_when("at 14:00") == datetime(2026, 3, 2, 14, 0)
    assert tool._parse_when("2030-01-02T09:30:00") == datetime(2030, 1, 2, 9, 30)
    result = await tool.execute(text="call")
    assert datetime.fromisoformat(result["reminder"]["trigger_at"]) == NOW + timedelta(hours=1)
