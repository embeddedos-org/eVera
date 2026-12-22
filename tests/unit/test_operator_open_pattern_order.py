"""Specific offline routes win over the generic "open X" one (vera/brain/router.py)."""

from __future__ import annotations

import pytest

from vera.brain.router import TierRouter


def route(text: str) -> tuple[str, str]:
    decision = TierRouter(None).classify_by_keywords(text)
    return decision.agent_name, decision.intent


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("start a pomodoro", ("wellness", "start_focus")),
        ("start my day", ("planner", "morning_plan")),
        ("open github.com", ("browser", "browse")),
        ("start working on PROJ-1", ("work_pilot", "start_work_on_ticket")),
        ("open a pull request", ("git", "git_create_pr")),
        ("run a script", ("operator", "execute_script")),
    ],
)
def test_specific_pattern_wins(text, expected):
    assert route(text) == expected


@pytest.mark.parametrize("text", ["open notepad", "open photoshop", "launch the blender app", "start steam"])
def test_apps_still_go_to_the_operator(text):
    assert route(text) == ("operator", "open_app")
