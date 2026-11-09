"""Regression tests: tool calls that policy marks CONFIRM must not run unconfirmed.

`vera/safety/policy.py` marks broker trades, scripts, e-mail sending, file
management, door locks and similar tools as CONFIRM. BaseAgent.run() used to
log "Policy requires confirmation" and then execute the tool anyway, and the
regex fallback path did not consult the policy at all.

A "yes" must run exactly the held call(s), with the stored arguments, once,
without asking the model again; a "no" or a new request must drop them.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

import vera.brain.agents as agents_module
from vera.brain.agents.base import BaseAgent, Tool
from vera.core import VeraBrain, VeraResponse
from vera.providers.manager import CompletionResult, ProviderManager, ToolCall
from vera.providers.models import ModelTier


class RecordingTool(Tool):
    """A tool that records every execution instead of doing anything."""

    def __init__(self, name: str) -> None:
        super().__init__(name=name, description=f"test tool {name}", parameters={})
        self.calls: list[dict[str, Any]] = []

    async def execute(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        return {"status": "success"}


def make_agent(agent_name: str, *tool_names: str) -> tuple[BaseAgent, dict[str, RecordingTool]]:
    tools = {n: RecordingTool(n) for n in tool_names}

    class _Agent(BaseAgent):
        name = agent_name
        description = "test agent"

        def _setup_tools(self) -> None:
            self._tools = list(tools.values())

    return _Agent(), tools


def native(*calls: tuple[str, dict[str, Any]]) -> CompletionResult:
    return CompletionResult(
        content="",
        model="test",
        tier=ModelTier.EXECUTOR,
        tool_calls=[ToolCall(id=f"call_{i}", name=n, arguments=a) for i, (n, a) in enumerate(calls)],
    )


def text(content: str) -> CompletionResult:
    return CompletionResult(content=content, model="test", tier=ModelTier.EXECUTOR)


DONE = text("All done [mood:happy]")


@pytest.fixture
def llm(monkeypatch):
    """Script the LLM replies that BaseAgent.run() receives."""

    def _script(*replies: CompletionResult) -> AsyncMock:
        mock = AsyncMock(side_effect=list(replies))
        monkeypatch.setattr(ProviderManager, "complete", mock)
        return mock

    return _script


@pytest.fixture
def brain(monkeypatch):
    """A VeraBrain shell with no subsystems; only the confirmation bookkeeping is used."""
    b = object.__new__(VeraBrain)
    b._pending_actions = {}
    b._last_screen_context = ""
    return b


def use_agent(monkeypatch, agent: BaseAgent) -> None:
    monkeypatch.setattr(agents_module, "get_agent", lambda name: agent if name == agent.name else None)


def base_state(session_id: str = "s1") -> dict[str, Any]:
    return {"transcript": "run the cleanup script", "session_id": session_id, "metadata": {}}


# Explicit rules in DEFAULT_RULES: operator.execute_script / manage_files are
# CONFIRM, operator.mouse_click is ALLOW.
OP = "operator"


class TestHoldOnNativeToolCalls:
    async def test_confirm_tool_is_held_with_its_arguments(self, llm):
        agent, tools = make_agent(OP, "execute_script")
        llm(native(("execute_script", {"script": "rm -rf /tmp/x"})), DONE)

        state = await agent.run(base_state())

        assert tools["execute_script"].calls == []
        assert state["needs_confirmation"] is True
        assert state["pending_action"]["agent"] == OP
        assert state["pending_action"]["calls"] == [{"tool": "execute_script", "args": {"script": "rm -rf /tmp/x"}}]

    async def test_prompt_shows_tool_and_arguments(self, llm):
        agent, _ = make_agent(OP, "execute_script")
        llm(native(("execute_script", {"script": "rm -rf /tmp/x"})), DONE)

        state = await agent.run(base_state())

        assert 'execute_script {"script": "rm -rf /tmp/x"}' in state["agent_response"]
        assert "go ahead" in state["agent_response"].lower()

    async def test_batch_stops_at_first_hold_and_lists_every_held_call(self, llm):
        # Reviewer probe case 1: CONFIRM, ALLOW, CONFIRM in one batch.
        agent, tools = make_agent(OP, "execute_script", "mouse_click", "manage_files")
        llm(
            native(
                ("execute_script", {"script": "A"}),
                ("mouse_click", {"x": 1}),
                ("manage_files", {"op": "delete"}),
            ),
            DONE,
        )

        state = await agent.run(base_state())

        assert all(t.calls == [] for t in tools.values()), "nothing in the batch may run before the user answers"
        assert [c["tool"] for c in state["pending_action"]["calls"]] == [
            "execute_script",
            "mouse_click",
            "manage_files",
        ]
        prompt = state["agent_response"]
        assert 'execute_script {"script": "A"}' in prompt
        assert 'mouse_click {"x": 1}' in prompt
        assert 'manage_files {"op": "delete"}' in prompt

    async def test_calls_before_the_hold_run_once(self, llm):
        agent, tools = make_agent(OP, "execute_script", "mouse_click")
        llm(native(("mouse_click", {"x": 1}), ("execute_script", {"script": "A"})), DONE)

        state = await agent.run(base_state())

        assert tools["mouse_click"].calls == [{"x": 1}]
        assert state["pending_action"]["calls"] == [{"tool": "execute_script", "args": {"script": "A"}}]

    async def test_allow_tool_still_runs(self, llm):
        agent, tools = make_agent("companion", "tell_joke")
        llm(native(("tell_joke", {})), DONE)

        state = await agent.run(base_state())

        assert tools["tell_joke"].calls == [{}]
        assert not state.get("needs_confirmation")

    async def test_tool_without_any_rule_keeps_current_behaviour(self, llm):
        # Only explicit CONFIRM rules are enforced here; the catch-all
        # "no rule found" fallback is unchanged by this fix.
        agent, tools = make_agent("test_agent_without_rules", "some_unlisted_tool")
        llm(native(("some_unlisted_tool", {})), DONE)

        state = await agent.run(base_state())

        assert tools["some_unlisted_tool"].calls == [{}]
        assert not state.get("needs_confirmation")


class TestHoldOnRegexToolCalls:
    async def test_confirm_tool_is_held_with_its_arguments(self, llm):
        agent, tools = make_agent(OP, "execute_script")
        llm(text('[TOOL: execute_script(script="rm -rf /tmp/x")]'), DONE)

        state = await agent.run(base_state())

        assert tools["execute_script"].calls == []
        assert state["pending_action"]["calls"] == [{"tool": "execute_script", "args": {"script": "rm -rf /tmp/x"}}]

    async def test_denied_tool_is_not_executed(self, llm):
        # transfer_money is in SafetySettings.denied_actions by default.
        agent, tools = make_agent("test_agent_without_rules", "transfer_money")
        llm(text("[TOOL: transfer_money(amount=100)]"), DONE)

        state = await agent.run(base_state())

        assert tools["transfer_money"].calls == []
        assert any("Policy denied" in str(r["result"].get("error", "")) for r in state["tool_results"])


class TestConfirmRunsExactlyTheHeldCalls:
    async def test_yes_runs_the_stored_call_once_without_the_model(self, llm, brain, monkeypatch):
        agent, tools = make_agent(OP, "execute_script", "manage_files")
        use_agent(monkeypatch, agent)
        llm(native(("execute_script", {"script": "echo hi"})), DONE)
        state = await agent.run(base_state())
        brain.store_pending_action("s1", state["pending_action"])

        # Reviewer probe case 2 (confused deputy): if the model were asked again
        # it would now pick a different, more dangerous call.
        model = llm(native(("manage_files", {"op": "delete", "path": "/"})), DONE)
        response = await brain.confirm_action("s1")

        assert tools["execute_script"].calls == [{"script": "echo hi"}]
        assert tools["manage_files"].calls == []
        model.assert_not_awaited()
        assert "s1" not in brain._pending_actions
        assert 'execute_script {"script": "echo hi"}' in response.response

    async def test_second_yes_does_not_run_it_again(self, llm, brain, monkeypatch):
        agent, tools = make_agent(OP, "execute_script")
        use_agent(monkeypatch, agent)
        brain.store_pending_action(
            "s1", {"agent": OP, "calls": [{"tool": "execute_script", "args": {"script": "A"}}], "transcript": "t"}
        )

        await brain.confirm_action("s1")
        second = await brain.confirm_action("s1")

        assert tools["execute_script"].calls == [{"script": "A"}]
        assert "No pending action" in second.response

    async def test_every_held_call_runs_in_order(self, brain, monkeypatch):
        agent, tools = make_agent(OP, "execute_script", "mouse_click", "manage_files")
        use_agent(monkeypatch, agent)
        order: list[str] = []
        for name, tool in tools.items():
            original = tool.execute

            async def _exec(_name=name, _orig=original, **kw):
                order.append(_name)
                return await _orig(**kw)

            tool.execute = _exec
        calls = [
            {"tool": "execute_script", "args": {"script": "A"}},
            {"tool": "mouse_click", "args": {"x": 1}},
            {"tool": "manage_files", "args": {"op": "delete"}},
        ]
        brain.store_pending_action("s1", {"agent": OP, "calls": calls, "transcript": "t"})

        await brain.confirm_action("s1")

        assert order == ["execute_script", "mouse_click", "manage_files"]
        assert tools["manage_files"].calls == [{"op": "delete"}]

    async def test_pending_calls_are_kept_per_session(self, brain, monkeypatch):
        agent, tools = make_agent(OP, "execute_script")
        use_agent(monkeypatch, agent)
        for sid, script in (("s1", "A"), ("s2", "B")):
            brain.store_pending_action(
                sid, {"agent": OP, "calls": [{"tool": "execute_script", "args": {"script": script}}], "transcript": "t"}
            )

        await brain.confirm_action("s1")

        assert tools["execute_script"].calls == [{"script": "A"}]
        assert "s2" in brain._pending_actions

    async def test_intent_level_confirmation_replays_with_intent_gate_cleared(self, brain, monkeypatch):
        brain.store_pending_action("s1", {"agent": OP, "intent": "execute_script", "transcript": "run it"})
        process = AsyncMock(return_value=VeraResponse(response="ran", agent=OP, tier=ModelTier.EXECUTOR))
        monkeypatch.setattr(brain, "process", process)

        await brain.confirm_action("s1")

        assert process.await_args.kwargs.get("confirmed") is True
        assert "s1" not in brain._pending_actions


class TestNoAndNewRequestsDropPendingCalls:
    async def test_cancel_action_drops_pending(self, brain):
        brain.store_pending_action("s1", {"agent": OP, "calls": [{"tool": "execute_script", "args": {}}]})

        assert brain.cancel_action("s1") is True
        assert "s1" not in brain._pending_actions
        assert brain.cancel_action("s1") is False

    async def test_new_request_drops_stale_pending(self, brain):
        brain.store_pending_action("s1", {"agent": OP, "calls": [{"tool": "execute_script", "args": {}}]})
        brain.graph = MagicMock(ainvoke=AsyncMock(return_value={"final_response": "hi"}))

        await brain.process("what's the weather?", session_id="s1")

        assert "s1" not in brain._pending_actions

    def test_websocket_no_clears_pending(self, monkeypatch):
        from fastapi.testclient import TestClient

        import vera.app as app_module

        monkeypatch.setattr(app_module.settings.server, "api_key", "")
        fake_brain = MagicMock()
        client = TestClient(app_module.create_app(brain=fake_brain))

        with client.websocket_connect("/ws") as ws:
            ws.receive_json()  # greeting
            ws.send_json({"type": "transcript", "data": "no"})
            reply = ws.receive_json()

        assert "cancel" in reply["response"].lower()
        fake_brain.cancel_action.assert_called_once()
        assert fake_brain.cancel_action.call_args.args[0].startswith("ws-")
