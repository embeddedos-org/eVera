"""Numeric dependency ids must match (vera/brain/crew.py, vera/brain/workflow.py)."""

from __future__ import annotations

import json
from types import SimpleNamespace

import vera.brain.workflow as workflow_module
from vera.brain.crew import run_crew
from vera.brain.workflow import WorkflowEngine


async def test_crew_runs_tasks_with_integer_dependencies():
    plan = [
        {"id": 1, "agent": "researcher", "instruction": "find facts", "depends_on": []},
        {"id": 2, "agent": "writer", "instruction": "write it up", "depends_on": [1]},
        {"id": 3, "agent": "writer", "instruction": "shorten it", "depends_on": []},
    ]

    class Brain:
        ran: list[str] = []

        class provider_manager:
            @staticmethod
            async def complete(**kwargs):
                return SimpleNamespace(content=json.dumps(plan))

        async def process(self, text, session_id=None):
            self.ran.append(text)
            return SimpleNamespace(response=f"result of {text[:10]}")

    brain = Brain()
    result = await run_crew(brain, "report", strategy="parallel")

    assert [t.status for t in result.tasks] == ["completed"] * 3
    assert any("write it up" in text and "result of find facts" in text for text in brain.ran)


async def test_workflow_runs_steps_with_integer_dependencies(monkeypatch, tmp_path):
    monkeypatch.setattr(workflow_module, "WORKFLOWS_DIR", tmp_path)
    engine = WorkflowEngine()
    engine.create(
        {
            "name": "w",
            "steps": [
                {"id": 1, "type": "notify", "message": "first"},
                {"id": 2, "type": "notify", "message": "second", "depends_on": [1]},
            ],
        }
    )

    result = await engine.execute("w", brain=None)

    assert result["steps_completed"] == 2
    assert result["results"]["2"]["message"] == "second"
