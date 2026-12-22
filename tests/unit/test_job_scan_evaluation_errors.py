"""run_job_scan does not record a verdict for a job it could not evaluate."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from config import settings
from vera.brain.agents import job_hunter
from vera.brain.agents.job_hunter import RunJobScanTool
from vera.brain.agents.job_hunter import _load_applications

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


async def test_failed_evaluation_is_retried_by_the_next_scan(scan):
    scan.fake("EvaluateJobFitTool", lambda kw: {"status": "error", "message": "LLM unavailable"})
    first = await RunJobScanTool().execute(query="developer")
    assert _load_applications() == []
    assert (first["skipped"], first["failed"]) == (0, 1)

    scan.fake("EvaluateJobFitTool", lambda kw: MATCH)
    second = await RunJobScanTool().execute(query="developer")
    assert second["applied"] == 1
    assert scan.submitted == [JOB["url"]]


async def test_no_profile_stops_the_scan(scan):
    job_hunter.PROFILE_PATH.unlink()
    searched = []
    scan.fake("SearchJobsTool", lambda kw: searched.append(kw) or {"status": "success", "jobs": [dict(JOB)]})
    result = await RunJobScanTool().execute(query="developer")
    assert result["status"] == "error"
    assert "profile" in result["message"]
    assert searched == []
    assert _load_applications() == []


async def test_poor_match_is_still_logged_as_skipped(scan):
    scan.fake("EvaluateJobFitTool", lambda kw: {"status": "success", "score": 0.1, "recommendation": "skip"})
    result = await RunJobScanTool().execute(query="developer")
    assert result["skipped"] == 1
    assert [a["status"] for a in _load_applications()] == ["skipped"]
