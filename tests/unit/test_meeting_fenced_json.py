"""Meeting tools must accept JSON that the model wrapped in a code fence."""

from __future__ import annotations

import types

import pytest

from vera.brain.agents.meeting_agent import ExtractActionItemsTool, ParseMeetingNotesTool
from vera.providers.manager import ProviderManager

ANSWER = '{"summary": "Sync", "action_items": [{"task": "Send the report"}]}'


@pytest.fixture
def answer_with(monkeypatch):
    def _set(content: str) -> None:
        async def complete(self, **kwargs):
            return types.SimpleNamespace(content=content)

        monkeypatch.setattr(ProviderManager, "complete", complete)

    return _set


@pytest.mark.parametrize(
    "content",
    [
        f"```json\n{ANSWER}\n```",
        f"```\n{ANSWER}\n```",
        f"Here is the result:\n\n```json\n{ANSWER}\n```\nLet me know!",
        f"  {ANSWER}\n",
    ],
)
async def test_answer_is_parsed(answer_with, content):
    answer_with(content)
    extracted = await ExtractActionItemsTool().execute(text="notes")
    assert extracted["status"] == "success"
    assert extracted["action_items"] == [{"task": "Send the report"}]

    parsed = await ParseMeetingNotesTool().execute(text="notes")
    assert parsed["status"] == "success"
    assert parsed["meeting"]["summary"] == "Sync"


async def test_fence_inside_a_string_is_left_alone(answer_with):
    answer_with('{"summary": "Run ```make``` first", "action_items": []}')
    result = await ExtractActionItemsTool().execute(text="notes")
    assert result["summary"] == "Run ```make``` first"


@pytest.mark.parametrize("content", ["Sorry, I cannot do that.", "```json\nnot json\n```"])
async def test_invalid_answer_unchanged(answer_with, content):
    answer_with(content)
    assert (await ExtractActionItemsTool().execute(text="notes"))["status"] == "error"
    assert (await ParseMeetingNotesTool().execute(text="notes")) == {"status": "partial", "raw_output": content}
