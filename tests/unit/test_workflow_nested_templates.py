"""Templates in nested workflow parameters (vera/brain/workflow.py)."""

from __future__ import annotations

from types import SimpleNamespace

import vera.brain.agents as agents
import vera.brain.workflow as workflow_module
from vera.brain.workflow import WorkflowEngine


async def test_tool_receives_resolved_nested_parameters(monkeypatch, tmp_path):
    received = {}

    async def execute(**kwargs):
        received.update(kwargs)
        return {"status": "success"}

    agent = SimpleNamespace(get_tool=lambda name: SimpleNamespace(execute=execute))
    monkeypatch.setitem(agents.AGENT_REGISTRY, "stub", agent)
    monkeypatch.setattr(workflow_module, "WORKFLOWS_DIR", tmp_path)
    engine = WorkflowEngine()
    params = {
        "to": ["{{vars.email}}", "team@example.com"],
        "headers": {"X-Note": "{{steps.1.output.message}}", "retries": 3},
        "subject": "Report for {{vars.email}}",
        "urgent": True,
    }
    engine.create(
        {
            "name": "w",
            "steps": [
                {"id": "1", "type": "notify", "message": "hello"},
                {"id": "2", "agent": "stub", "action": "send", "params": params, "depends_on": ["1"]},
            ],
        }
    )

    await engine.execute("w", brain=None, variables={"email": "sam@example.com"})

    assert received == {
        "to": ["sam@example.com", "team@example.com"],
        "headers": {"X-Note": "hello", "retries": 3},
        "subject": "Report for sam@example.com",
        "urgent": True,
    }
    # The saved definition keeps its templates.
    assert engine.get("w").steps[1].params["to"][0] == "{{vars.email}}"
