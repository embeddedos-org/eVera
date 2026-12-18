"""Offline delete with no selector must not delete every record.

``CalendarTool``, ``ContactsTool`` and ``ReminderTool`` delete by substring
match (``title.lower() not in e["title"].lower()``).  The selector defaults
to ``""``, and ``""`` is a substring of every string, so ``delete`` with no
title/name/message removed every stored event, contact or reminder.
"""

from __future__ import annotations

import json

import pytest

from vera.brain.agents import local_agent
from vera.brain.agents.local_agent import CalendarTool, ContactsTool, ReminderTool


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(local_agent, "_DATA_DIR", tmp_path)
    return tmp_path


def _write(path, records):
    path.write_text(json.dumps(records), encoding="utf-8")


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


CASES = [
    # (tool, file name, selector key, records, matching selector, record that survives)
    (
        ContactsTool,
        "contacts.json",
        "name",
        [{"name": "Alice Smith"}, {"name": "Bob Jones"}],
        "alice",
        {"name": "Bob Jones"},
    ),
    (
        CalendarTool,
        "calendar.json",
        "title",
        [{"title": "Dentist", "date": "2027-01-04", "time": "09:00"},
         {"title": "Team sync", "date": "2027-01-05", "time": "10:00"}],
        "dentist",
        {"title": "Team sync", "date": "2027-01-05", "time": "10:00"},
    ),
    (
        ReminderTool,
        "reminders.json",
        "message",
        [{"message": "Call mum", "trigger_ts": 1}, {"message": "Water plants", "trigger_ts": 2}],
        "call",
        {"message": "Water plants", "trigger_ts": 2},
    ),
]


@pytest.mark.parametrize("tool_cls, file_name, key, records, _match, _survivor", CASES)
@pytest.mark.parametrize("selector", [None, "", "   "])
async def test_delete_without_selector_is_an_error_and_keeps_everything(
    data_dir, tool_cls, file_name, key, records, _match, _survivor, selector
):
    path = data_dir / file_name
    _write(path, records)
    kwargs = {"action": "delete"}
    if selector is not None:
        kwargs[key] = selector

    result = await tool_cls().execute(**kwargs)

    assert result["status"] == "error"
    assert key in result["message"]
    assert _read(path) == records


@pytest.mark.parametrize("tool_cls, file_name, key, records, match, survivor", CASES)
async def test_delete_with_selector_removes_only_the_match(
    data_dir, tool_cls, file_name, key, records, match, survivor
):
    path = data_dir / file_name
    _write(path, records)

    result = await tool_cls().execute(action="delete", **{key: match})

    assert result == {"status": "success", "deleted": 1}
    assert _read(path) == [survivor]
