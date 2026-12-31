"""A workflow run is a success only when every step completed.

``WorkflowEngine.execute`` always returned ``"status": "success"``, even when
steps had failed or never ran, so ``POST /workflows/{name}/run`` reported
success for a broken run.
"""

from __future__ import annotations

import pytest

import vera.brain.workflow as workflow_mod
from vera.brain.workflow import WorkflowEngine


class _FailingBrain:
    async def process(self, instruction):
        raise RuntimeError("model unavailable")


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setattr(workflow_mod, "WORKFLOWS_DIR", tmp_path / "workflows")
    return WorkflowEngine()


def _notify(step_id, **extra):
    return {"id": step_id, "type": "notify", "message": f"step {step_id}", **extra}


async def test_all_steps_completed_is_success(engine):
    engine.create({"name": "ok", "steps": [_notify("1"), _notify("2", depends_on=["1"])]})

    result = await engine.execute("ok", brain=None)

    assert result["status"] == "success"
    assert result["steps_completed"] == 2
    assert result["steps_failed"] == 0


async def test_a_failed_step_makes_the_run_an_error(engine):
    # An agent step with no matching agent tool falls back to brain.process(),
    # which raises here, so the step fails.
    engine.create(
        {
            "name": "broken",
            "steps": [
                _notify("1"),
                {"id": "2", "type": "agent", "agent": "", "action": "summarise the news"},
            ],
        }
    )

    result = await engine.execute("broken", brain=_FailingBrain())

    assert result["status"] == "error"
    assert result["steps_completed"] == 1
    assert result["steps_failed"] == 1


async def test_a_step_that_never_ran_makes_the_run_an_error(engine):
    # Step 2 waits on a step that does not exist, so it is never ready.
    engine.create({"name": "stuck", "steps": [_notify("1"), _notify("2", depends_on=["missing"])]})

    result = await engine.execute("stuck", brain=None)

    assert result["status"] == "error"
    assert result["steps_completed"] == 1
    assert result["steps_failed"] == 0


async def test_unknown_workflow_is_still_an_error(engine):
    result = await engine.execute("nope", brain=None)

    assert result == {"status": "error", "message": "Workflow 'nope' not found"}
