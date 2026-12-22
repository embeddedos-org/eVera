"""complete_work_item can be retried after its push or PR step failed."""

from __future__ import annotations

import json

import pytest

from vera.brain.agents import git_agent, jira_agent, work_pilot


class _Repo:
    """A stand-in repository: committing leaves a clean tree."""

    def __init__(self, dirty: bool = True):
        self.dirty = dirty
        self.commits = 0
        self.push = {"status": "success"}
        self.pr = {"status": "success", "pr_url": "https://example.com/pr/1"}

    def status(self):
        return {"status": "success", "output": " M app.py" if self.dirty else ""}

    def commit(self):
        self.commits += 1
        self.dirty = False
        return {"status": "success"}


def _tool(result):
    class _FakeTool:
        async def execute(self, **kwargs):
            return dict(result())

    return _FakeTool


@pytest.fixture
def repo(tmp_path, monkeypatch):
    item = {"work_id": "work-1", "ticket_id": "PROJ-7", "branch": "feature/proj-7", "status": "in_progress"}
    path = tmp_path / "work_items.json"
    path.write_text(json.dumps([item]))
    monkeypatch.setattr(work_pilot, "WORK_ITEMS_PATH", path)
    repo = _Repo()
    monkeypatch.setattr(git_agent, "GitStatusTool", _tool(repo.status))
    monkeypatch.setattr(git_agent, "GitCommitTool", _tool(repo.commit))
    monkeypatch.setattr(git_agent, "GitPushTool", _tool(lambda: repo.push))
    monkeypatch.setattr(git_agent, "GitCreatePRTool", _tool(lambda: repo.pr))
    monkeypatch.setattr(jira_agent, "UpdateTicketStatusTool", _tool(lambda: {"status": "success"}))
    monkeypatch.setattr(jira_agent, "AddCommentTool", _tool(lambda: {"status": "success"}))
    return repo


async def _complete():
    return await work_pilot.CompleteWorkItemTool().execute(work_id="PROJ-7")


async def test_retry_after_failed_push(repo):
    repo.push = {"status": "error", "error": "network down"}
    assert "Push failed" in (await _complete())["message"]
    repo.push = {"status": "success"}
    result = await _complete()
    assert result["status"] == "success", result
    assert repo.commits == 1


async def test_retry_after_failed_pr(repo):
    created = repo.pr
    repo.pr = {"status": "error", "message": "gh CLI not available"}
    assert "PR could not be created" in (await _complete())["message"]
    repo.pr = created
    result = await _complete()
    assert result["status"] == "success", result
    assert repo.commits == 1


async def test_new_changes_are_committed_on_retry(repo):
    repo.push = {"status": "error", "error": "network down"}
    await _complete()
    repo.push = {"status": "success"}
    repo.dirty = True
    assert (await _complete())["status"] == "success"
    assert repo.commits == 2


async def test_clean_tree_without_a_commit_is_still_an_error(repo):
    repo.dirty = False
    result = await _complete()
    assert result["status"] == "error"
    assert "No changes to commit" in result["message"]
    assert repo.commits == 0
