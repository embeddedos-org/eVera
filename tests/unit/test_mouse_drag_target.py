"""mouse_control drag needs a destination the model can actually pass. pyautogui is stubbed."""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from vera.brain.agents.computer_use_agent import MouseControlTool


@pytest.fixture
def mouse(monkeypatch):
    calls: list[tuple] = []
    stub = SimpleNamespace(
        moveTo=lambda x, y, **_kw: calls.append(("move", x, y)),
        drag=lambda dx, dy, **_kw: calls.append(("drag", dx, dy)),
    )
    monkeypatch.setitem(sys.modules, "pyautogui", stub)
    return calls


def test_destination_is_in_the_schema():
    properties = MouseControlTool().to_openai_schema()["function"]["parameters"]["properties"]

    assert properties["drag_to_x"]["type"] == "integer"
    assert properties["drag_to_y"]["type"] == "integer"


async def test_drag_goes_to_the_destination(mouse):
    result = await MouseControlTool().execute(action="drag", x=100, y=200, drag_to_x=150, drag_to_y=0)

    assert result["status"] == "success"
    assert mouse == [("move", 100, 200), ("drag", 50, -200)]


@pytest.mark.parametrize("target", [{}, {"drag_to_x": 5}, {"drag_to_y": 5}])
async def test_drag_without_a_destination_moves_nothing(mouse, target):
    result = await MouseControlTool().execute(action="drag", x=100, y=200, **target)

    assert result["status"] == "error"
    assert mouse == []
