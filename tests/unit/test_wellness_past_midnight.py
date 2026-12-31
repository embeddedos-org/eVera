"""A focus session that ends after midnight must stay in the wellness reports."""

from __future__ import annotations

import asyncio
from datetime import datetime

import pytest

from vera.brain.agents import wellness


@pytest.fixture
def clock(tmp_path, monkeypatch):
    """Store the data in a temporary folder and return a function that sets the time."""
    monkeypatch.setattr(wellness, "DATA_DIR", tmp_path)

    def set_time(text: str) -> None:
        class FixedDatetime(datetime):
            @classmethod
            def now(cls, tz=None):
                return cls.fromisoformat(text)

        monkeypatch.setattr(wellness, "datetime", FixedDatetime)

    return set_time


def _run(tool, **kwargs):
    return asyncio.run(tool.execute(**kwargs))


def _focus(clock, start: str, end: str) -> None:
    clock(start)
    assert _run(wellness.StartFocusTool())["status"] == "success"
    clock(end)
    assert _run(wellness.TakeBreakTool(), duration_min=5)["status"] == "success"


# 2026-06-10 is a Wednesday, so both days are in the same week.
def test_session_past_midnight_is_in_the_week_report(clock):
    _focus(clock, "2026-06-10T23:30:00", "2026-06-11T00:15:00")
    week = _run(wellness.WellnessSummaryTool(), period="week")
    assert week["total_focus_min"] == 45
    assert week["total_sessions"] == 1


def test_session_past_midnight_counts_for_the_day_it_started(clock):
    _focus(clock, "2026-06-10T23:30:00", "2026-06-11T00:15:00")
    day = _run(wellness.WellnessSummaryTool(), period="2026-06-10")
    assert day["stats"].get("focus_min") == 45


def test_earlier_sessions_of_that_day_are_kept(clock):
    _focus(clock, "2026-06-10T10:00:00", "2026-06-10T10:25:00")
    _focus(clock, "2026-06-10T23:30:00", "2026-06-11T00:15:00")
    day = _run(wellness.WellnessSummaryTool(), period="2026-06-10")["stats"]
    assert (day["focus_min"], day["sessions"], day["breaks"]) == (70, 2, 1)


def test_break_after_midnight_counts_for_the_new_day(clock):
    _focus(clock, "2026-06-10T23:30:00", "2026-06-11T00:15:00")
    today = _run(wellness.WellnessSummaryTool(), period="today")
    assert (today["breaks_taken"], today["total_break_min"], today["total_focus_min"]) == (1, 5, 0)


def test_session_within_one_day_is_reported_as_before(clock):
    _focus(clock, "2026-06-10T10:00:00", "2026-06-10T10:25:00")
    week = _run(wellness.WellnessSummaryTool(), period="week")
    assert (week["total_focus_min"], week["total_sessions"], week["days_tracked"]) == (25, 1, 1)
