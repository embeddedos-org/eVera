"""The CI type check has to get past mypy's module discovery (#215).

Without --explicit-package-bases, `mypy .` finds evera/location/osm_client.py
under two module names and exits before it checks a file. The step is
non-blocking, so CI stays green and nothing else would show it.
"""

import re
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"


def test_mypy_runs_with_explicit_package_bases():
    text = "\n".join(p.read_text(encoding="utf-8") for p in sorted(WORKFLOWS.glob("*.yml")))
    # A command, not a comment or the pip line that installs mypy.
    commands = re.findall(r"^\s*(?:run:\s*)?((?:python -m )?mypy\s.*)$", text, re.MULTILINE)
    assert commands, "no workflow runs mypy"
    for command in commands:
        assert "--explicit-package-bases" in command.split(), command
