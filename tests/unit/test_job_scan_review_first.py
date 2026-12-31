"""run_job_scan honours auto_apply=False (review-first mode)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from config import settings
from vera.brain.agents import job_hunter
from vera.brain.agents.job_hunter import RunJobScanTool
from vera.brain.agents.job_hunter import CheckApplicationStatusTool, _load_applications, _today_application_count

JOB = {"title": "Developer", "url": "https://jobs.example.com/1", "snippet": "text"}
MATCH = {"status": "success", "score": 0.9, "recommendation": "apply"}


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


async def test_review_first_submits_nothing(scan, monkeypatch):
    scan.fake("EvaluateJobFitTool", lambda kw: MATCH)
    monkeypatch.setattr(settings.job_hunter, "auto_apply", False)
    result = await RunJobScanTool().execute(query="developer")
    assert scan.submitted == []
    assert result["applied"] == 0
    assert result["pending_review"] == 1
    assert [(a["url"], a["status"]) for a in _load_applications()] == [(JOB["url"], "pending_review")]


async def test_pending_matches_are_listed(scan, monkeypatch):
    scan.fake("EvaluateJobFitTool", lambda kw: MATCH)
    monkeypatch.setattr(settings.job_hunter, "auto_apply", False)
    await RunJobScanTool().execute(query="developer")
    result = await CheckApplicationStatusTool().execute(status_filter="pending_review")
    assert result["total"] == 1
    assert result["summary"]["pending_review"] == 1


async def test_review_first_does_not_use_the_daily_cap(scan, monkeypatch):
    scan.fake("EvaluateJobFitTool", lambda kw: MATCH)
    monkeypatch.setattr(settings.job_hunter, "auto_apply", False)
    await RunJobScanTool().execute(query="developer")
    assert scan.submitted == []
    assert _today_application_count() == 0


async def test_auto_apply_still_submits(scan):
    scan.fake("EvaluateJobFitTool", lambda kw: MATCH)
    result = await RunJobScanTool().execute(query="developer")
    assert scan.submitted == [JOB["url"]]
    assert result["applied"] == 1
