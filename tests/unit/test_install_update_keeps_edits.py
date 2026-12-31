"""Regression tests: updating with install.sh keeps local changes.

Runs the real script against local git repositories. The repository's
setup.sh is replaced by a one-line stub, so nothing is installed.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

INSTALL_SH = Path(__file__).resolve().parents[2] / "install.sh"

pytestmark = pytest.mark.skipif(
    sys.platform == "win32" or not shutil.which("git") or not shutil.which("bash"),
    reason="needs bash and git",
)


@pytest.fixture
def env(tmp_path) -> dict[str, str]:
    return {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
        "EVERA_DIR": str(tmp_path / "install"),
        "EVERA_BRANCH": "trunk",
    }


def _run(env: dict[str, str], *args: object) -> str:
    result = subprocess.run([str(a) for a in args], env=env, capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def _commit(env: dict[str, str], repo: Path, name: str, text: str) -> None:
    (repo / name).write_text(text)
    _run(env, "git", "-C", repo, "add", "-A")
    _run(env, "git", "-C", repo, "commit", "-q", "-m", name)


@pytest.fixture
def repos(tmp_path, env) -> tuple[Path, Path]:
    """An upstream repository and an existing install cloned from it."""
    upstream, install = tmp_path / "upstream", tmp_path / "install"
    _run(env, "git", "init", "-q", upstream)
    _run(env, "git", "-C", upstream, "symbolic-ref", "HEAD", "refs/heads/trunk")
    (upstream / "setup.sh").write_text("echo setup ran\n")
    _commit(env, upstream, "config.py", "port = 8000\n")
    _run(env, "git", "clone", "-q", upstream, install)
    return upstream, install


def test_successful_update_keeps_local_changes(env, repos):
    upstream, install = repos
    _commit(env, upstream, "new.py", "new = True\n")
    (install / "config.py").write_text("port = 9000\n")

    assert "setup ran" in _run(env, "bash", INSTALL_SH)

    assert (install / "new.py").exists()
    assert (install / "config.py").read_text() == "port = 9000\n"


def test_diverged_install_still_falls_back_to_reset(env, repos):
    upstream, install = repos
    _commit(env, upstream, "new.py", "new = True\n")
    _commit(env, install, "local.py", "local = True\n")

    assert "setup ran" in _run(env, "bash", INSTALL_SH)

    assert (install / "new.py").exists()
    assert not (install / "local.py").exists()
