"""run_job_scan skips companies on the excluded list."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from config import settings
from vera.brain.agents import job_hunter
from vera.brain.agents.job_hunter import RunJobScanTool
from vera.brain.agents.job_hunter import _load_applications

JOB = {"title": "Developer", "url": "https://jobs.lever.co/other/1", "snippet": "text"}


@pytest.fixture
def scan(tmp_path, monkeypatch):
    """Isolate the data files and replace the tools that use the web, a browser or an LLM."""
    monkeypatch.setattr(job_hunter, "DATA_DIR", tmp_path)
    monkeypatch.setattr(job_hunter, "PROFILE_PATH", tmp_path / "profile.json")
    monkeypatch.setattr(job_hunter, "APPLICATIONS_PATH", tmp_path / "applications.json")
    monkeypatch.setattr(settings.job_hunter, "auto_apply", True)
    monkeypatch.setattr(settings.job_hunter, "excluded_companies", [])
    monkeypatch.setattr(settings.job_hunter, "fit_threshold", 0.5)
    job_hunter._save_profile({"summary": "Developer"})
    submitted = []

    def fake(name, func):
        class _FakeTool:
            async def execute(self, **kwargs):
                return func(kwargs)

        monkeypatch.setattr(job_hunter, name, _FakeTool)

    def submit(kwargs):
        submitted.append(kwargs["job_url"])
        return {"status": "success"}

    fake("SearchJobsTool", lambda kw: {"status": "success", "jobs": [dict(JOB)]})
    fake("ReadJobPostingTool", lambda kw: {"status": "success", "description": "Build things"})
    fake("GenerateCoverLetterTool", lambda kw: {"status": "success", "cover_letter": "Dear team"})
    fake("FillApplicationTool", lambda kw: {"status": "success"})
    fake("SubmitApplicationTool", submit)
    return SimpleNamespace(fake=fake, submitted=submitted)


class _Model:
    """Stands in for the LLM; evaluate_job_fit itself is the real one."""

    async def complete(self, **kwargs):
        return SimpleNamespace(content='{"score": 0.9, "reasoning": "fits", "recommendation": "apply"}')


async def _scan(scan, monkeypatch, excluded, **job):
    monkeypatch.setattr("vera.providers.manager.ProviderManager", _Model)
    monkeypatch.setattr(settings.job_hunter, "excluded_companies", excluded)
    scan.fake("SearchJobsTool", lambda kw: {"status": "success", "jobs": [{**JOB, **job}]})
    return await RunJobScanTool().execute(query="developer")


@pytest.mark.parametrize(
    ("excluded", "job"),
    [
        (["Acme"], {"title": "Senior Developer at ACME | LinkedIn"}),
        (["Acme"], {"url": "https://jobs.lever.co/acme/123"}),
        (["Other Corp", "Big Bank"], {"url": "https://boards.greenhouse.io/big-bank/jobs/9"}),
    ],
)
async def test_excluded_company_is_not_applied_to(scan, monkeypatch, excluded, job):
    result = await _scan(scan, monkeypatch, excluded, **job)
    assert scan.submitted == []
    assert result["skipped"] == 1
    logged = _load_applications()[0]
    assert logged["company"] in excluded
    assert "excluded" in logged["error"]


@pytest.mark.parametrize(
    ("excluded", "job"),
    [
        (["Acme"], {"title": "Developer at Acmeology"}),
        (["Lever"], {}),
        ([], {}),
    ],
)
async def test_other_companies_are_applied_to(scan, monkeypatch, excluded, job):
    result = await _scan(scan, monkeypatch, excluded, **job)
    assert len(scan.submitted) == 1
    assert result["applied"] == 1
