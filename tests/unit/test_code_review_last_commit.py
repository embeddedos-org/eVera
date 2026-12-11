"""code_review with scope="last_commit" reviews the last commit only.

The tool ran ``git diff HEAD~1``, which compares HEAD~1 with the working
tree, so edits made after the last commit (staged or not) were sent for
review as if they were part of it.
"""

from __future__ import annotations

import shutil
import subprocess
from types import SimpleNamespace

import pytest

from vera.brain.agents.git_agent import CodeReviewTool
from vera.providers import manager as manager_module

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


def _git(repo, *args):
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false", *args],
        cwd=repo,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def repo(tmp_path):
    _git(tmp_path, "init", "-q")
    (tmp_path / "app.py").write_text("def first():\n    return 1\n")
    _git(tmp_path, "add", "app.py")
    _git(tmp_path, "commit", "-q", "-m", "first")
    (tmp_path / "app.py").write_text("def first():\n    return 1\n\n\ndef committed_change():\n    return 2\n")
    _git(tmp_path, "commit", "-q", "-am", "second")
    return tmp_path


@pytest.fixture
def reviewed(monkeypatch):
    seen: list[str] = []

    class _FakeProvider:
        async def complete(self, messages, **kwargs):
            seen.append(messages[-1]["content"])
            return SimpleNamespace(content="looks fine")

    monkeypatch.setattr(manager_module, "ProviderManager", _FakeProvider)
    return seen


async def test_last_commit_leaves_out_unstaged_edits(repo, reviewed):
    (repo / "app.py").write_text(
        "def first():\n    return 1\n\n\ndef committed_change():\n    return 2\n\n\ndef unstaged_edit():\n    return 3\n"
    )
    result = await CodeReviewTool().execute(repo_path=str(repo), scope="last_commit")

    assert result["status"] == "success"
    assert "committed_change" in reviewed[0]
    assert "unstaged_edit" not in reviewed[0]


async def test_last_commit_leaves_out_staged_and_new_files(repo, reviewed):
    (repo / "notes.py").write_text("STAGED_ONLY = True\n")
    _git(repo, "add", "notes.py")
    result = await CodeReviewTool().execute(repo_path=str(repo), scope="last_commit")

    assert result["status"] == "success"
    assert "committed_change" in reviewed[0]
    assert "STAGED_ONLY" not in reviewed[0]


async def test_last_commit_on_a_clean_tree(repo, reviewed):
    result = await CodeReviewTool().execute(repo_path=str(repo), scope="last_commit")

    assert result["status"] == "success"
    assert "committed_change" in reviewed[0]
    assert "first" in reviewed[0]


async def test_staged_scope_is_unchanged(repo, reviewed):
    (repo / "notes.py").write_text("STAGED_ONLY = True\n")
    _git(repo, "add", "notes.py")
    result = await CodeReviewTool().execute(repo_path=str(repo), scope="staged")

    assert result["status"] == "success"
    assert "STAGED_ONLY" in reviewed[0]
    assert "committed_change" not in reviewed[0]
