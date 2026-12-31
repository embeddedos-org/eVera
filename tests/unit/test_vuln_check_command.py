"""vuln_check must run pip-audit, on the requested file.

It ran ``pip audit``, which is not a pip command, so every check returned
``warning`` with empty output.  ``requirements_file`` was ignored.  No command
is run: ``subprocess.run`` returns output captured from pip-audit.
"""

from __future__ import annotations

import subprocess

import pytest

from vera.brain.agents.cybersecurity_agent import VulnScanTool

FOUND = "Name   Version ID            Fix Versions\n------ ------- ------------- ------------\njinja2 2.10    PYSEC-2021-66 2.11.3\n"


@pytest.fixture
def pip_audit(monkeypatch):
    calls = []

    def install(returncode, stdout, stderr):
        def run(cmd, **kwargs):
            calls.append(cmd)
            if cmd[0] == "pip":
                return subprocess.CompletedProcess(cmd, 1, "", 'ERROR: unknown command "audit"\n')
            return subprocess.CompletedProcess(cmd, returncode, stdout, stderr)

        monkeypatch.setattr(subprocess, "run", run)
        return calls

    return install


async def test_vulnerabilities_are_reported(pip_audit):
    calls = pip_audit(1, FOUND, "Found 1 known vulnerability in 1 package\n")

    result = await VulnScanTool().execute(requirements_file="requirements.txt")

    assert calls == [["pip-audit", "-r", "requirements.txt"]]
    assert result["status"] == "warning"
    assert "PYSEC-2021-66" in result["output"]


async def test_clean_result(pip_audit):
    calls = pip_audit(0, "", "No known vulnerabilities found\n")

    result = await VulnScanTool().execute(requirements_file="")

    assert calls == [["pip-audit"]]
    assert result == {"status": "success", "output": "No known vulnerabilities found"}


async def test_failed_audit_is_an_error_not_a_finding(pip_audit):
    pip_audit(1, "", "ERROR:pip_audit._cli:invalid requirements input: missing.txt\n")

    result = await VulnScanTool().execute(requirements_file="missing.txt")

    assert result["status"] == "error"
    assert "missing.txt" in result["message"]


async def test_missing_pip_audit_says_how_to_install_it(monkeypatch):
    def run(cmd, **kwargs):
        raise FileNotFoundError(cmd[0])

    monkeypatch.setattr(subprocess, "run", run)

    assert await VulnScanTool().execute() == {"status": "error", "message": "pip install pip-audit"}
