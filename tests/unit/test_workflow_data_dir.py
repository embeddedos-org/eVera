"""Where workflows are stored (vera/brain/workflow.py)."""

from __future__ import annotations

import json

import vera.brain.workflow as workflow_module
from vera.brain.agents import life_manager
from vera.brain.workflow import WorkflowEngine


def test_workflows_live_in_the_shared_data_directory():
    assert workflow_module.WORKFLOWS_DIR == life_manager.DATA_DIR / "workflows"


def test_workflows_from_the_old_location_are_kept(monkeypatch, tmp_path):
    old, new = tmp_path / "old", tmp_path / "new"
    old.mkdir()
    new.mkdir()
    (old / "Report.json").write_text(json.dumps({"name": "Report", "run_count": 4}))
    (old / "Both.json").write_text(json.dumps({"name": "Both", "run_count": 1}))
    (new / "Both.json").write_text(json.dumps({"name": "Both", "run_count": 2}))
    monkeypatch.setattr(workflow_module, "LEGACY_WORKFLOWS_DIR", old, raising=False)
    monkeypatch.setattr(workflow_module, "WORKFLOWS_DIR", new)

    engine = WorkflowEngine()

    assert engine.get("Report").run_count == 4
    assert engine.get("Both").run_count == 2  # never overwritten by the old copy
    assert (new / "Report.json").exists()


def test_missing_old_location_is_fine(monkeypatch, tmp_path):
    monkeypatch.setattr(workflow_module, "LEGACY_WORKFLOWS_DIR", tmp_path / "absent", raising=False)
    monkeypatch.setattr(workflow_module, "WORKFLOWS_DIR", tmp_path / "new")
    assert WorkflowEngine().list_all() == []
