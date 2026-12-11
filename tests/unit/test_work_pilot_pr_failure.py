"""complete_work_item when the pull request cannot be created.

``CompleteWorkItemTool`` used to ignore the result of ``GitCreatePRTool``:
when no PR was created it still moved the Jira ticket to "In Review",
marked the work item completed and answered "Work complete! PR created".
"""

from __future__ import annotations

import json

import pytest

from vera.brain.agents import git_agent, jira_agent, work_pilot
from vera.brain.agents.work_pilot import CompleteWorkItemTool


class _Recorder:
    def __init__(self):
        self.calls: list[tuple[str, dict]] = []


def _fake(recorder: _Recorder, name: str, result: dict):
    class _FakeTool:
        async def execute(self, **kwargs):
            recorder.calls.append((name, kwargs))
            return dict(result)

    return _FakeTool


@pytest.fixture
def items_path(tmp_path, monkeypatch):
    path = tmp_path / "work_items.json"
    path.write_text(
        json.dumps(
            [
                {
                    "work_id": "work-1234abcd",
                    "ticket_id": "PROJ-7",
                    "branch": "feature/proj-7",
                    "repo_path": str(tmp_path),
                    "status": "in_progress",
                    "ticket_summary": "Fix login",
                }
            ]
        )
    )
    monkeypatch.setattr(work_pilot, "WORK_ITEMS_PATH", path)
    return path


def _install(monkeypatch, pr_result: dict) -> _Recorder:
    rec = _Recorder()
    monkeypatch.setattr(git_agent, "GitStatusTool", _fake(rec, "status", {"status": "success", "output": " M app.py"}))
    monkeypatch.setattr(git_agent, "GitCommitTool", _fake(rec, "commit", {"status": "success"}))
    monkeypatch.setattr(git_agent, "GitPushTool", _fake(rec, "push", {"status": "success"}))
    monkeypatch.setattr(git_agent, "GitCreatePRTool", _fake(rec, "create_pr", pr_result))
    monkeypatch.setattr(jira_agent, "UpdateTicketStatusTool", _fake(rec, "jira_status", {"status": "success"}))
    monkeypatch.setattr(jira_agent, "AddCommentTool", _fake(rec, "jira_comment", {"status": "success"}))
    return rec


def _names(rec: _Recorder) -> list[str]:
    return [name for name, _ in rec.calls]


PR_ERRORS = [
    {
        "status": "error",
        "message": "gh CLI not available and GITHUB_TOKEN not set. Install gh CLI or set GITHUB_TOKEN.",
    },
    {"status": "error", "message": "GitHub API error: 422"},
    {"status": "error"},
]


@pytest.mark.parametrize("pr_result", PR_ERRORS)
async def test_failed_pr_is_reported_as_an_error(items_path, monkeypatch, pr_result):
    _install(monkeypatch, pr_result)
    result = await CompleteWorkItemTool().execute(work_id="PROJ-7")

    assert result["status"] == "error"
    assert "PR could not be created" in result["message"]
    assert "feature/proj-7" in result["message"]
    if pr_result.get("message"):
        assert pr_result["message"] in result["message"]


@pytest.mark.parametrize("pr_result", PR_ERRORS)
async def test_failed_pr_leaves_jira_and_work_item_alone(items_path, monkeypatch, pr_result):
    rec = _install(monkeypatch, pr_result)
    await CompleteWorkItemTool().execute(work_id="PROJ-7")

    assert "jira_status" not in _names(rec)
    assert "jira_comment" not in _names(rec)
    item = json.loads(items_path.read_text())[0]
    assert item["status"] == "in_progress"
    assert "completed_at" not in item
    assert not item.get("pr_url")


async def test_created_pr_completes_the_work_item(items_path, monkeypatch):
    url = "https://github.com/acme/app/pull/42"
    rec = _install(monkeypatch, {"status": "success", "method": "gh_cli", "pr_url": url})
    result = await CompleteWorkItemTool().execute(work_id="PROJ-7")

    assert result["status"] == "success"
    assert result["pr_url"] == url
    assert ("jira_status", {"ticket_id": "PROJ-7", "status": "In Review"}) in rec.calls
    assert ("jira_comment", {"ticket_id": "PROJ-7", "comment": f"PR created: {url}"}) in rec.calls
    item = json.loads(items_path.read_text())[0]
    assert item["status"] == "completed"
    assert item["pr_url"] == url
