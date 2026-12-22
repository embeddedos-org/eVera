"""Creating an offline note must not destroy an existing one."""

from __future__ import annotations

import pytest

from vera.brain.agents import local_agent
from vera.brain.agents.local_agent import NotesTool

LONG = "Meeting notes for the quarterly planning session on "


@pytest.fixture
def notes(tmp_path, monkeypatch):
    monkeypatch.setattr(local_agent, "_DATA_DIR", tmp_path)
    return NotesTool()


@pytest.mark.parametrize(
    "first, second",
    [("Shopping", "Shopping"), ("Shopping", "shopping"), (LONG + "Monday", LONG + "Friday")],
)
async def test_create_keeps_the_existing_note(notes, first, second):
    await notes.execute(action="create", title=first, content="original")

    result = await notes.execute(action="create", title=second, content="new")

    assert result["status"] == "error"
    assert first in result["message"]
    kept = await notes.execute(action="read", title=first)
    assert (kept["note"]["title"], kept["note"]["content"]) == (first, "original")


async def test_different_titles_and_updates_still_work(notes):
    await notes.execute(action="create", title="Shopping", content="milk")
    assert (await notes.execute(action="create", title="Work", content="report"))["status"] == "success"
    assert (await notes.execute(action="update", title="Shopping", content="eggs"))["status"] == "success"

    assert (await notes.execute(action="list"))["count"] == 2
    assert (await notes.execute(action="read", title="Shopping"))["note"]["content"] == "eggs"
