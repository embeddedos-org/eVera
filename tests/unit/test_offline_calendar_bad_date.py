"""The offline calendar must not book an event on today when it can't read the date."""

from __future__ import annotations

import datetime
import json

import pytest

from vera.brain.agents import local_agent
from vera.brain.agents.local_agent import CalendarTool


@pytest.fixture
def calendar_file(tmp_path, monkeypatch):
    monkeypatch.setattr(local_agent, "_DATA_DIR", tmp_path)
    return tmp_path / "calendar.json"


@pytest.mark.parametrize("date", ["next week", "friday", "in 3 days", "2027-02-30", "March 5"])
async def test_unreadable_date_is_an_error_and_adds_nothing(calendar_file, date):
    result = await CalendarTool().execute(action="add", title="Dentist", date=date)

    assert result["status"] == "error"
    assert date.lower() in result["message"]
    assert not calendar_file.exists()


@pytest.mark.parametrize(
    "date, expected",
    [("2027-03-05", "2027-03-05"), ("25/12/2027", "2027-12-25"), ("12/25/2027", "2027-12-25")],
)
async def test_readable_date_is_stored(calendar_file, date, expected):
    result = await CalendarTool().execute(action="add", title="Dentist", date=date)

    assert result["status"] == "success"
    assert [e["date"] for e in json.loads(calendar_file.read_text(encoding="utf-8"))] == [expected]


async def test_relative_words_still_work(calendar_file, monkeypatch):
    class FixedDate(datetime.date):
        @classmethod
        def today(cls):
            return cls(2027, 3, 3)  # a Wednesday

    monkeypatch.setattr(datetime, "date", FixedDate)
    dates = [
        (await CalendarTool().execute(action="add", title="x", date=d))["event"]["date"]
        for d in ("", "today", "tomorrow", "next Monday")
    ]

    assert dates == ["2027-03-03", "2027-03-03", "2027-03-04", "2027-03-08"]
