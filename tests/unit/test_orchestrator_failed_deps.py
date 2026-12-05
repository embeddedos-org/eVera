"""Test that failed subtasks block their dependents from executing."""

import asyncio

import pytest

from vera.brain.orchestrator import SubTask, TaskPlan, VeraOrchestrator


def _make_orchestrator():
    """Create an orchestrator with a dummy registry and LLM."""
    return VeraOrchestrator(agent_registry={}, llm_complete=lambda **kw: None)


@pytest.mark.asyncio
async def test_failed_subtask_blocks_dependents():
    """When a subtask fails, dependents that list it in depends_on must NOT run."""
    orch = _make_orchestrator()

    t1 = SubTask(id="t1", description="step one", agent_name="missing_agent")
    t2 = SubTask(id="t2", description="step two", agent_name="missing_agent", depends_on=["t1"])
    plan = TaskPlan(goal="test", subtasks=[t1, t2])

    # Simulate t1 failing during execution by patching _execute_subtask
    original = orch._execute_subtask

    async def _force_fail(subtask, plan, cb):
        if subtask.id == "t1":
            subtask.status = "failed"
            subtask.error = "simulated failure"
        else:
            await original(subtask, plan, cb)

    orch._execute_subtask = _force_fail

    await orch._execute_plan(plan, stream_callback=None)

    assert t1.status == "failed"
    # t2 must stay pending because its dependency t1 failed
    assert t2.status == "pending", (
        f"Expected t2 to remain 'pending' when t1 failed, got '{t2.status}'"
    )


@pytest.mark.asyncio
async def test_successful_subtask_unblocks_dependents():
    """When a subtask succeeds, its dependents should execute."""
    orch = _make_orchestrator()

    t1 = SubTask(id="t1", description="step one", agent_name="nonexistent")
    t2 = SubTask(id="t2", description="step two", agent_name="nonexistent", depends_on=["t1"])
    plan = TaskPlan(goal="test", subtasks=[t1, t2])

    await orch._execute_plan(plan, stream_callback=None)

    assert t1.status == "done"
    assert t2.status == "done"
