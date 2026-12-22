"""Reminders set with the offline agent's tool must reach the notification handlers."""

from __future__ import annotations

import json

import pytest

from vera import scheduler as scheduler_module
from vera.brain.agents import local_agent
from vera.brain.agents.local_agent import ReminderTool
from vera.scheduler import ProactiveScheduler


@pytest.fixture
def reminders_file(tmp_path, monkeypatch):
    offline = tmp_path / "offline"
    offline.mkdir()
    monkeypatch.setattr(local_agent, "_DATA_DIR", offline)
    monkeypatch.setattr(scheduler_module, "DATA_DIR", tmp_path / "data")
    return offline / "reminders.json"


@pytest.fixture
def scheduler():
    received: list[dict] = []
    sched = ProactiveScheduler()

    async def record(notification: dict) -> None:
        received.append(notification)

    sched.add_notification_handler(record)
    return sched, received


async def test_due_reminder_fires_once(reminders_file, scheduler):
    sched, received = scheduler
    await ReminderTool().execute(action="set", message="Call mum", date="2020-01-01", at_time="09:00")
    await ReminderTool().execute(action="set", message="Later", date="2099-01-01", at_time="09:00")

    await sched._check_reminders()
    await sched._check_reminders()

    assert [(n["type"], n["message"]) for n in received] == [("reminder", "⏰ Reminder: Call mum")]
    pending = await ReminderTool().execute(action="list")
    assert [r["message"] for r in pending["reminders"]] == ["Later"]


async def test_missing_or_broken_file_is_ignored(reminders_file, scheduler):
    sched, received = scheduler
    await sched._check_reminders()

    reminders_file.write_text("{not json", encoding="utf-8")
    await sched._check_reminders()

    assert received == []


async def test_nothing_due_leaves_the_file_alone(reminders_file, scheduler):
    sched, received = scheduler
    content = json.dumps([{"message": "Later", "trigger_ts": 4102444800, "fired": False}])
    reminders_file.write_text(content, encoding="utf-8")

    await sched._check_reminders()

    assert received == []
    assert reminders_file.read_text(encoding="utf-8") == content
