"""Regression test: install.sh clones a branch that the repository has.

Runs the real script. Git is told to use a local repository in place of the
GitHub URL, and that repository's setup.sh is a one-line stub.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

INSTALL_SH = Path(__file__).resolve().parents[2] / "install.sh"
REPO_URL = "https://github.com/embeddedos-org/eVera.git"


@pytest.mark.skipif(
    sys.platform == "win32" or not shutil.which("git") or not shutil.which("bash"),
    reason="needs bash and git",
)
def test_fresh_install_without_options(tmp_path):
    upstream, install = tmp_path / "upstream", tmp_path / "install"
    env = {
        "PATH": os.environ["PATH"],
        "HOME": str(tmp_path),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": f"url.{upstream.as_uri()}.insteadOf",
        "GIT_CONFIG_VALUE_0": REPO_URL,
        "GIT_ALLOW_PROTOCOL": "file",
        "EVERA_DIR": str(install),
    }
    for args in (
        ["init", "-q", upstream],
        ["-C", upstream, "symbolic-ref", "HEAD", "refs/heads/master"],  # the only branch on GitHub
    ):
        subprocess.run(["git", *map(str, args)], env=env, check=True)
    (upstream / "setup.sh").write_text("echo setup ran\n")
    subprocess.run(["git", "-C", str(upstream), "add", "-A"], env=env, check=True)
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(["git", "-C", str(upstream), *identity, "commit", "-q", "-m", "init"], env=env, check=True)

    result = subprocess.run(["bash", str(INSTALL_SH)], env=env, capture_output=True, text=True, encoding="utf-8")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "setup ran" in result.stdout
