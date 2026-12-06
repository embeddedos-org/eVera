"""To-dos created from meeting notes can be completed and deleted.

``CreateTasksFromMeetingTool`` appends to the same ``todos.json`` that
``ListTodosTool`` manages, but wrote the items without an ``id``. The to-do
tool completes and deletes by ID, so those items could never be completed
or removed.
"""

from __future__ import annotations

import json
import random

import pytest

from vera.brain.agents import life_manager, meeting_agent
from vera.brain.agents.life_manager import ListTodosTool
from vera.brain.agents.meeting_agent import CreateTasksFromMeetingTool, ExtractActionItemsTool


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(life_manager, "DATA_DIR", tmp_path)
    monkeypatch.setattr(meeting_agent, "DATA_DIR", tmp_path)
    from config import settings

    monkeypatch.setattr(settings.meeting, "auto_create_todos", True)
    monkeypatch.setattr(settings.meeting, "auto_create_tickets", False)
    return tmp_path


def _fake_extraction(monkeypatch, tasks: list[str]) -> None:
    async def fake_execute(self, **kwargs):
        return {
            "status": "success",
            "summary": "s",
            "action_items": [{"task": t, "assignee": "Ana", "priority": "high"} for t in tasks],
        }

    monkeypatch.setattr(ExtractActionItemsTool, "execute", fake_execute)


async def _from_meeting(monkeypatch, tasks: list[str]) -> dict:
    _fake_extraction(monkeypatch, tasks)
    return await CreateTasksFromMeetingTool().execute(text="notes")


async def test_meeting_todos_can_be_completed(data_dir, monkeypatch):
    result = await _from_meeting(monkeypatch, ["Send the report", "Book the room"])
    assert result["todos_created"] == 2

    todos = ListTodosTool()
    listed = (await todos.execute(action="list"))["todos"]
    assert len(listed) == 2
    for item in listed:
        done = await todos.execute(action="complete", todo_id=item.get("id", ""))
        assert done["status"] == "success", item
    assert (await todos.execute(action="list"))["todos"] == []


async def test_meeting_todos_can_be_deleted(data_dir, monkeypatch):
    await _from_meeting(monkeypatch, ["Send the report"])
    todos = ListTodosTool()
    item = (await todos.execute(action="list"))["todos"][0]
    assert (await todos.execute(action="delete", todo_id=item.get("id", "")))["status"] == "success"
    assert json.loads((data_dir / "todos.json").read_text()) == []


async def test_ids_follow_existing_todos_and_stay_unique(data_dir, monkeypatch):
    todos = ListTodosTool()
    await todos.execute(action="add", text="buy milk")
    await todos.execute(action="add", text="call mum")
    await _from_meeting(monkeypatch, ["Send the report", "Book the room"])
    added = (await todos.execute(action="add", text="pay rent"))["todo"]

    stored = json.loads((data_dir / "todos.json").read_text())
    assert [t.get("id") for t in stored] == ["1", "2", "3", "4", "5"]
    assert added["id"] == "5"


async def test_random_mixes_keep_ids_unique(data_dir, monkeypatch):
    for seed in range(50):
        (data_dir / "todos.json").unlink(missing_ok=True)
        rng = random.Random(seed)
        todos = ListTodosTool()
        for step in range(rng.randint(1, 8)):
            choice = rng.random()
            if choice < 0.4:
                await todos.execute(action="add", text=f"t{step}")
            elif choice < 0.8:
                await _from_meeting(monkeypatch, [f"m{step}.{i}" for i in range(rng.randint(1, 3))])
            else:
                current = json.loads((data_dir / "todos.json").read_text()) if (data_dir / "todos.json").exists() else []
                if current:
                    victim = rng.choice(current).get("id", "")
                    await todos.execute(action="delete", todo_id=victim)
        stored = json.loads((data_dir / "todos.json").read_text()) if (data_dir / "todos.json").exists() else []
        ids = [t.get("id") for t in stored]
        assert all(ids), f"seed {seed}: to-do without an id: {stored}"
        assert len(set(ids)) == len(ids), f"seed {seed}: duplicate ids {ids}"
