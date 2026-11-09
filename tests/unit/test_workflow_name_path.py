"""Regression tests: a workflow name must not choose where the workflow file is written.

WorkflowEngine saved each workflow to ``WORKFLOWS_DIR / f"{name}.json"`` with
the client-supplied name, so ``POST /workflows`` with a name such as
``../../x`` or ``/abs/path/x`` wrote a JSON file outside the workflows
directory, and ``delete()`` could remove one.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

import vera.brain.workflow as workflow_module
from vera.brain.workflow import WorkflowEngine

BAD_NAMES = ["../escape", "../../escape", "sub/escape", "..\\escape", "..", ".", "", "bad\x00name"]


@pytest.fixture
def wf_dir(tmp_path, monkeypatch):
    d = tmp_path / "data" / "workflows"
    monkeypatch.setattr(workflow_module, "WORKFLOWS_DIR", d)
    return d


def files_outside(root, wf_dir) -> list[str]:
    return sorted(str(p.relative_to(root)) for p in root.rglob("*.json") if p.parent != wf_dir)


@pytest.mark.parametrize("name", BAD_NAMES)
def test_create_rejects_names_that_leave_the_directory(wf_dir, tmp_path, name):
    engine = WorkflowEngine()

    with pytest.raises(ValueError):
        engine.create({"name": name, "steps": []})

    assert files_outside(tmp_path, wf_dir) == []
    assert name not in engine._workflows


def test_create_rejects_absolute_name(wf_dir, tmp_path):
    target = tmp_path / "elsewhere" / "abs"
    target.parent.mkdir()
    engine = WorkflowEngine()

    with pytest.raises(ValueError):
        engine.create({"name": str(target), "steps": []})

    assert not (tmp_path / "elsewhere" / "abs.json").exists()


def test_delete_cannot_remove_a_file_outside_the_directory(wf_dir, tmp_path):
    victim = tmp_path / "data" / "victim.json"
    victim.parent.mkdir(parents=True, exist_ok=True)
    victim.write_text("{}")
    engine = WorkflowEngine()
    # A workflow loaded with a crafted name, e.g. from a file whose JSON "name" is "../victim".
    engine._workflows["../victim"] = workflow_module.Workflow({"name": "../victim"})

    with pytest.raises(ValueError):
        engine.delete("../victim")

    assert victim.exists()


def test_ordinary_names_still_work(wf_dir):
    engine = WorkflowEngine()

    for name in ("Daily Report", "Unnamed Workflow", "report_v2.1", "nightly-backup"):
        engine.create({"name": name, "steps": []})
        assert (wf_dir / f"{name}.json").is_file()

    assert engine.delete("Daily Report") is True
    assert not (wf_dir / "Daily Report.json").exists()


def test_post_workflows_returns_400_and_writes_nothing(wf_dir, tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    import vera.app as app_module

    monkeypatch.setattr(app_module.settings.server, "api_key", "")
    client = TestClient(app_module.create_app(brain=MagicMock()))

    r = client.post("/workflows", json={"name": "../../escape", "steps": []})

    assert r.status_code == 400
    assert files_outside(tmp_path, wf_dir) == []


@pytest.mark.parametrize(
    "name", ["CON", "con", "Prn", "AUX", "nul", "COM1", "com9", "LPT1", "lpt9", "con.txt", "NUL.report"]
)
def test_windows_reserved_names_are_rejected(wf_dir, name):
    engine = WorkflowEngine()

    with pytest.raises(ValueError, match="reserved"):
        engine.create({"name": name, "steps": []})

    assert list(wf_dir.glob("*.json")) == []


@pytest.mark.parametrize("name", ["CONSOLE", "COM10", "LPT0", "my con", "auxiliary"])
def test_names_that_only_look_reserved_are_allowed(wf_dir, name):
    WorkflowEngine().create({"name": name, "steps": []})

    assert (wf_dir / f"{name}.json").is_file()


def test_name_length_limit(wf_dir):
    engine = WorkflowEngine()

    engine.create({"name": "a" * 128, "steps": []})
    with pytest.raises(ValueError, match="longer than 128"):
        engine.create({"name": "a" * 129, "steps": []})

    assert [p.name for p in wf_dir.glob("*.json")] == ["a" * 128 + ".json"]


@pytest.mark.parametrize("name", ["a" * 300, "CON"])
def test_post_workflows_returns_400_for_long_or_reserved_names(wf_dir, monkeypatch, name):
    from fastapi.testclient import TestClient

    import vera.app as app_module

    monkeypatch.setattr(app_module.settings.server, "api_key", "")
    client = TestClient(app_module.create_app(brain=MagicMock()), raise_server_exceptions=False)

    r = client.post("/workflows", json={"name": name, "steps": []})

    assert r.status_code == 400
    assert list(wf_dir.glob("*.json")) == []
