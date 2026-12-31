"""Tool results must follow the assistant message that asked for them (vera/brain/agents/base.py)."""

from __future__ import annotations

import copy
import json

import pytest

import vera.providers.manager as manager_module
from vera.brain.agents.base import BaseAgent, Tool
from vera.providers.manager import CompletionResult, ToolCall
from vera.providers.models import ModelTier


class Lookup(Tool):
    def __init__(self) -> None:
        super().__init__(name="lookup", description="Look up a city", parameters={"city": {"type": "str"}})

    async def execute(self, **kwargs):
        return {"temperature": 7, "city": kwargs["city"]}


class Agent(BaseAgent):
    name = "researcher"  # every tool of this agent is allowed by the policy
    description = "test"
    system_prompt = "test"

    def _setup_tools(self) -> None:
        self._tools = [Lookup()]


@pytest.mark.parametrize("content", ["", "Let me check."])
async def test_second_request_contains_the_tool_calls(monkeypatch, content):
    requests: list[list[dict]] = []
    calls = [ToolCall("call_a", "lookup", {"city": "Oslo"}), ToolCall("call_b", "lookup", {"city": "Rome"})]

    class Provider:
        async def complete(self, messages, tier, tools=None):
            requests.append(copy.deepcopy(messages))
            if len(requests) == 1:
                return CompletionResult(content, "m", ModelTier.EXECUTOR, tool_calls=calls)
            return CompletionResult("7 degrees", "m", ModelTier.EXECUTOR)

    monkeypatch.setattr(manager_module, "ProviderManager", Provider)

    state = await Agent().run({"transcript": "weather?"})

    assert state["agent_response"] == "7 degrees"
    *_, assistant, first, second = requests[1]
    assert assistant["role"] == "assistant"
    assert assistant["content"] == (content or None)
    assert [c["id"] for c in assistant["tool_calls"]] == ["call_a", "call_b"]
    assert [json.loads(c["function"]["arguments"]) for c in assistant["tool_calls"]] == [{"city": "Oslo"}, {"city": "Rome"}]
    assert [(m["role"], m["tool_call_id"]) for m in (first, second)] == [("tool", "call_a"), ("tool", "call_b")]
