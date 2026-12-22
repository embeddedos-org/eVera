"""Regression tests: the setup scripts pass version ranges to pip, not to the shell.

An unquoted ``pkg>=1.0`` is a redirection to a file named "=1.0". The commands
run in the real shell, with a stub that records its arguments in place of pip.
Nothing is installed.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from packaging.requirements import Requirement

import setup_vera

SETUP_SH = Path(__file__).resolve().parents[2] / "setup.sh"

# Exits with 1, so that no follow-up step (such as downloading a browser) runs.
FAKE_PIP = """\
import json, sys
with open("calls.jsonl", "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\\n")
sys.exit(1)
"""


@pytest.mark.parametrize(
    ("install", "packages"),
    [
        (setup_vera.install_langgraph, {"langchain-core"}),
        (setup_vera.install_memory, {"faiss-cpu", "sentence-transformers"}),
        (setup_vera.install_search, {"duckduckgo-search", "beautifulsoup4"}),
        (setup_vera.install_trading, {"yfinance", "alpaca-trade-api"}),
        (setup_vera.install_browser, {"playwright"}),
        (setup_vera.install_dev, {"pytest", "pytest-asyncio", "pytest-cov", "ruff"}),
    ],
)
def test_setup_vera_passes_minimum_versions(tmp_path, monkeypatch, install, packages):
    (tmp_path / "pip.py").write_text(FAKE_PIP)
    monkeypatch.chdir(tmp_path)

    install(f'"{sys.executable}" pip.py')

    calls = [json.loads(line) for line in (tmp_path / "calls.jsonl").read_text().splitlines()]
    requirements = [Requirement(arg) for call in calls for arg in call[1:]]
    assert {r.name for r in requirements if ">=" in str(r.specifier)} == packages
    assert sorted(p.name for p in tmp_path.iterdir()) == ["calls.jsonl", "pip.py"]


@pytest.mark.skipif(sys.platform == "win32" or not shutil.which("bash"), reason="needs bash")
def test_setup_sh_minimal_passes_every_package(tmp_path):
    text = SETUP_SH.read_text(encoding="utf-8")
    step = text[text.index("# ── Step 3:") : text.index("# ── Step 4:")]
    pip = tmp_path / "pip"
    pip.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > args.txt\n')
    pip.chmod(0o755)
    prelude = f'set -euo pipefail\nstep() {{ :; }}\nok() {{ :; }}\nMINIMAL=true\nPIP="{pip}"\n'

    result = subprocess.run(
        ["bash", "-c", prelude + step], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8"
    )

    assert result.returncode == 0, result.stderr
    args = (tmp_path / "args.txt").read_text().split()
    litellm = next(Requirement(a) for a in args if a.startswith("litellm"))
    assert {s.operator for s in litellm.specifier} == {">=", "<"}
    assert "cryptography" in args  # the last package of the list
    assert sorted(p.name for p in tmp_path.iterdir()) == ["args.txt", "pip"]
