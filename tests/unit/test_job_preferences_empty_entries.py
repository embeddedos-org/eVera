"""set_preferences drops empty entries from its comma-separated lists."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from config import settings
from vera.brain.agents import job_hunter
from vera.brain.agents.job_hunter import EvaluateJobFitTool, SetPreferencesTool

LISTS = ["target_titles", "target_locations", "excluded_companies"]


@pytest.fixture(autouse=True)
def restore_settings(monkeypatch):
    for name in LISTS:
        monkeypatch.setattr(settings.job_hunter, name, [])


@pytest.mark.parametrize("name", LISTS)
@pytest.mark.parametrize("value", ["One, Two, ", ",One,Two", "One,, Two"])
async def test_empty_entries_are_dropped(name, value):
    result = await SetPreferencesTool().execute(**{name: value})
    assert result["updated"] == {name: ["One", "Two"]}
    assert getattr(settings.job_hunter, name) == ["One", "Two"]


async def test_plain_lists_are_unchanged():
    await SetPreferencesTool().execute(excluded_companies="Acme, Big Bank")
    assert settings.job_hunter.excluded_companies == ["Acme", "Big Bank"]


async def test_job_without_a_company_is_evaluated(tmp_path, monkeypatch):
    class _Model:
        async def complete(self, **kwargs):
            return SimpleNamespace(content='{"score": 0.9, "reasoning": "fits", "recommendation": "apply"}')

    monkeypatch.setattr("vera.providers.manager.ProviderManager", _Model)
    monkeypatch.setattr(job_hunter, "DATA_DIR", tmp_path)
    monkeypatch.setattr(job_hunter, "PROFILE_PATH", tmp_path / "profile.json")
    job_hunter._save_profile({"summary": "Developer"})
    await SetPreferencesTool().execute(excluded_companies="Acme, ")
    result = await EvaluateJobFitTool().execute(job_description="Build things", job_title="Developer", company="")
    assert result["status"] == "success"
    assert result["recommendation"] == "apply"
