"""Recurring events must show up, and block their slot, on every day they repeat."""

from __future__ import annotations

import pytest

from vera.brain.agents.calendar_agent import AvailabilityTool, CreateEventTool, ViewCalendarTool


@pytest.fixture(autouse=True)
def calendar_dir(tmp_path, monkeypatch):
    # The calendar tools read and write data/calendar relative to the cwd.
    monkeypatch.chdir(tmp_path)


async def _create(date: str, recurrence: str) -> None:
    result = await CreateEventTool().execute(
        title="Standup", date=date, time="09:00", duration_minutes=30, recurrence=recurrence
    )
    assert result["status"] == "success"


async def _days(start: str, end: str) -> list[str]:
    result = await ViewCalendarTool().execute(start_date=start, end_date=end)
    assert result["count"] == len(result["events"])
    return [e["date"] for e in result["events"]]


@pytest.mark.parametrize(
    "recurrence, expected",
    [
        ("none", ["2026-03-02"]),
        ("daily", ["2026-03-02", "2026-03-03", "2026-03-04"]),
        ("weekly", ["2026-03-02"]),
    ],
)
async def test_first_days(recurrence, expected):
    await _create("2026-03-02", recurrence)
    assert await _days("2026-02-27", "2026-03-04") == expected


async def test_weekly_event_repeats():
    await _create("2026-03-02", "weekly")
    assert await _days("2026-03-03", "2026-03-20") == ["2026-03-09", "2026-03-16"]


async def test_monthly_event_skips_short_months():
    await _create("2026-01-31", "monthly")
    assert await _days("2026-02-01", "2026-04-30") == ["2026-03-31"]


async def test_repeat_blocks_its_slot():
    await _create("2026-03-02", "weekly")
    check = AvailabilityTool().execute
    busy = await check(date="2026-03-09", start_time="09:00", end_time="09:30")
    assert busy["available"] is False
    assert busy["conflicts"][0]["title"] == "Standup"
    assert (await check(date="2026-03-10", start_time="09:00", end_time="09:30"))["available"] is True
    assert (await check(date="2026-02-23", start_time="09:00", end_time="09:30"))["available"] is True


async def test_availability_needs_a_real_date():
    result = await AvailabilityTool().execute(date="tomorrow", start_time="09:00", end_time="09:30")
    assert result["status"] == "error"
