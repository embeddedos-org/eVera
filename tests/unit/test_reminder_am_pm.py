"""create_reminder must honour am/pm: "at 2:30pm" is 14:30, not 02:30."""

from __future__ import annotations

from datetime import datetime

import pytest

from vera.brain.agents import life_manager
from vera.brain.agents.life_manager import CreateReminderTool


class FixedDatetime(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 3, 2, 10, 0, 0)


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(life_manager, "DATA_DIR", tmp_path)
    monkeypatch.setattr(life_manager, "datetime", FixedDatetime)


@pytest.mark.parametrize(
    "when, expected",
    [
        ("at 2:30pm", datetime(2026, 3, 2, 14, 30)),
        ("at 2:30 PM", datetime(2026, 3, 2, 14, 30)),
        ("at 2:30 p.m.", datetime(2026, 3, 2, 14, 30)),
        ("at 5pm", datetime(2026, 3, 2, 17, 0)),
        ("at 12:15pm", datetime(2026, 3, 2, 12, 15)),
        ("at 12:15am", datetime(2026, 3, 3, 0, 15)),
        ("at 9am", datetime(2026, 3, 3, 9, 0)),
        # 24-hour times, unchanged.
        ("at 14:00", datetime(2026, 3, 2, 14, 0)),
        ("at 9:05", datetime(2026, 3, 3, 9, 5)),
    ],
)
async def test_reminder_time(when, expected):
    result = await CreateReminderTool().execute(text="call", when=when)
    assert result["status"] == "success"
    assert datetime.fromisoformat(result["reminder"]["trigger_at"]) == expected
