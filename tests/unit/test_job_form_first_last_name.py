"""fill_application puts the first and last name in their own fields."""

from __future__ import annotations

import pytest

from vera.brain.agents import browser, job_hunter
from vera.brain.agents.job_hunter import FillApplicationTool


class _Page:
    """A stand-in browser page: records what is filled into which selector."""

    def __init__(self, inputs):
        self.inputs = inputs
        self.filled = {}

    async def goto(self, url, **kwargs):
        pass

    async def wait_for_timeout(self, ms):
        pass

    async def eval_on_selector_all(self, selector, script):
        return self.inputs

    async def fill(self, selector, value, timeout=None):
        self.filled[selector] = value


@pytest.fixture
def fill(tmp_path, monkeypatch):
    monkeypatch.setattr(job_hunter, "DATA_DIR", tmp_path)
    monkeypatch.setattr(job_hunter, "PROFILE_PATH", tmp_path / "profile.json")
    job_hunter._save_profile({"personal": {"name": "Ada King Lovelace", "email": "ada@example.com"}})

    async def run(*fields):
        page = _Page([{"visible": True, "selector": f"#{i}", **field} for i, field in enumerate(fields)])

        async def get_page():
            return page

        async def save_cookies():
            pass

        monkeypatch.setattr(browser, "_get_page", get_page)
        monkeypatch.setattr(browser, "_save_cookies", save_cookies)
        result = await FillApplicationTool().execute(url="https://jobs.example.com/1")
        assert result["status"] == "success", result
        return list(page.filled.values())

    return run


@pytest.mark.parametrize(
    ("first", "last"),
    [
        ({"name": "first_name"}, {"name": "last_name"}),
        ({"name": "firstname"}, {"name": "lastname"}),
        ({"label": "first name"}, {"label": "last name"}),
        ({"placeholder": "your first name"}, {"placeholder": "your last name"}),
    ],
)
async def test_first_and_last_name_fields(fill, first, last):
    assert await fill(first, last) == ["Ada", "Lovelace"]


async def test_full_name_field(fill):
    assert await fill({"name": "full_name"}, {"name": "email"}) == ["Ada King Lovelace", "ada@example.com"]
