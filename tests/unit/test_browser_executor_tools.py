"""BrowserExecutor must be able to run every action the planner prompt offers."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from vera.brain.agents import browser
from vera.brain.agents.browser_executor import BrowserExecutor


class FakeLocator:
    def __init__(self, page, selector):
        self._page, self._selector = page, selector
        self.first = self

    async def press_sequentially(self, text, timeout=None):
        self._page.calls.append(("append", self._selector, text))


class FakePage:
    url = "https://example.com/"

    def __init__(self):
        self.calls = []

    async def fill(self, selector, text, timeout=None):
        if selector == "#missing":
            raise RuntimeError("no such element")
        self.calls.append(("fill", selector, text))

    def locator(self, selector):
        return FakeLocator(self, selector)

    async def select_option(self, selector, value, timeout=None):
        self.calls.append(("select", selector, value))
        return [value]

    async def screenshot(self, path=None, full_page=False):
        self.calls.append(("screenshot",))

    async def title(self):
        return "Example"


class FakeProvider:
    def __init__(self, steps):
        self._steps = steps

    async def complete(self, **_kwargs):
        return SimpleNamespace(content=json.dumps(self._steps))


@pytest.fixture
def page(monkeypatch, tmp_path):
    fake = FakePage()

    async def get_page():
        return fake

    monkeypatch.setattr(browser, "_get_page", get_page)
    monkeypatch.setattr(browser, "COOKIES_DIR", tmp_path)
    return fake


async def run(*steps):
    return await BrowserExecutor(FakeProvider(list(steps))).plan_and_execute("do it")


async def test_planned_actions_run(page):
    result = await run(
        {"action": "type_text", "args": {"selector": "#q", "text": "cats", "clear_first": True}},
        {"action": "type_text", "args": {"selector": "#q", "text": "!", "clear_first": False}},
        {"action": "select_option", "args": {"selector": "#lang", "value": "en"}},
        {"action": "fill_form", "args": {"fields": {"#name": "Ada", "#age": 36}}},
        {"action": "screenshot", "args": {}},
    )

    assert [(s.action, s.status, s.error) for s in result.step_results] == [
        ("type_text", "success", None),
        ("type_text", "success", None),
        ("select_option", "success", None),
        ("fill_form", "success", None),
        ("screenshot", "success", None),
    ]
    assert [c for c in page.calls if c != ("screenshot",)] == [
        ("fill", "#q", "cats"),
        ("append", "#q", "!"),
        ("select", "#lang", "en"),
        ("fill", "#name", "Ada"),
        ("fill", "#age", "36"),
    ]


@pytest.mark.parametrize(
    "action, args, message",
    [
        ("fill_form", {"fields": {"#missing": "x"}}, "Could not fill #missing: no such element"),
        ("fill_form", {}, "No fields provided"),
        ("type_text", {"text": "x"}, "No selector provided"),
        ("select_option", {"value": "x"}, "No selector provided"),
    ],
)
async def test_failing_step_is_reported(page, action, args, message):
    result = await run({"action": action, "args": args, "on_fail": "abort"})

    assert result.status == "failed"
    assert result.step_results[0].error == message
