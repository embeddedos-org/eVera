"""Code analysis must read JSON replies wrapped in a markdown code fence.

Models often add ``` fences although the prompt says not to.  Parsing then
failed, and ``find_issues`` fell back to an empty list, which the code viewer
shows as "No issues found!".  The provider is a double; no model is called.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from vera.brain.agents.code_analysis import explain_code, find_issues, summarize_code

ISSUE = {"line": 3, "severity": "high", "description": "Use of ```eval```", "suggestion": "Remove it"}


class _Provider:
    def __init__(self, reply):
        self.reply = reply

    async def complete(self, **kwargs):
        return SimpleNamespace(content=self.reply)


WRAPPERS = ["{}", "```json\n{}\n```", "```\n{}\n```\n", "Here is the result:\n\n```json\n{}\n```\nLet me know!"]


@pytest.mark.parametrize("wrapper", WRAPPERS)
async def test_find_issues(wrapper):
    reply = wrapper.replace("{}", json.dumps({"issues": [ISSUE]}, indent=2))

    assert await find_issues("a.py", "x = 1", _Provider(reply)) == {"issues": [ISSUE]}


@pytest.mark.parametrize("wrapper", WRAPPERS)
async def test_summarize_and_explain(wrapper):
    summary = {"summary": "Adds numbers.", "key_concepts": ["math"]}
    steps = {"steps": ["one"], "key_line": {"number": 2, "explanation": "why"}}

    result = await summarize_code("a.py", "x = 1", _Provider(wrapper.replace("{}", json.dumps(summary))))
    assert result == {**summary, "complexity": "low"}
    assert await explain_code("a.py", "x = 1", _Provider(wrapper.replace("{}", json.dumps(steps)))) == steps


async def test_unreadable_reply_is_not_reported_as_no_issues():
    result = await find_issues("a.py", "x = 1", _Provider("Line 3 calls eval on user input."))

    assert [i["description"] for i in result["issues"]] == ["Line 3 calls eval on user input."]


async def test_genuinely_empty_result_stays_empty():
    assert await find_issues("a.py", "x = 1", _Provider('{"issues": []}')) == {"issues": []}
