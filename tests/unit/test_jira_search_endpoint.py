"""get_my_tickets and search_tickets use the current Jira Cloud search API."""

from __future__ import annotations

import pytest

from vera.brain.agents import jira_agent
from vera.brain.agents.jira_agent import GetMyTicketsTool, SearchTicketsTool

ISSUE = {
    "key": "PROJ-1",
    "fields": {"summary": "Fix login", "status": {"name": "To Do"}, "priority": {"name": "High"}},
}
GONE = {"status": "error", "http_status": 410, "message": "The requested API has been removed."}
TOOLS = [(GetMyTicketsTool, {}), (SearchTicketsTool, {"query": "login page"})]


def _install(monkeypatch, data):
    calls = []

    async def fake_request(method, endpoint, **kwargs):
        calls.append((method, endpoint, kwargs))
        if endpoint == "/rest/api/3/search/jql":
            return {"status": "success", "data": data}
        return dict(GONE)

    monkeypatch.setattr(jira_agent, "_jira_request", fake_request)
    return calls


@pytest.mark.parametrize(("tool", "kwargs"), TOOLS)
async def test_search_uses_the_current_endpoint(monkeypatch, tool, kwargs):
    _install(monkeypatch, {"issues": [ISSUE], "isLast": True})
    result = await tool().execute(**kwargs)
    assert result["status"] == "success"
    assert result["tickets"][0]["key"] == "PROJ-1"
    assert result["tickets"][0]["summary"] == "Fix login"


@pytest.mark.parametrize(("tool", "kwargs"), TOOLS)
async def test_fields_read_by_format_issue_are_requested(monkeypatch, tool, kwargs):
    calls = _install(monkeypatch, {"issues": [], "isLast": True})
    await tool().execute(**kwargs)
    fields = set(calls[0][2]["params"].get("fields", "").split(","))
    assert {"summary", "status", "priority", "issuetype", "assignee", "updated", "labels"} <= fields


@pytest.mark.parametrize("is_last", [True, False])
async def test_has_more_reflects_the_last_page_flag(monkeypatch, is_last):
    _install(monkeypatch, {"issues": [ISSUE], "isLast": is_last})
    result = await GetMyTicketsTool().execute()
    assert result["total"] == 1
    assert result["has_more"] is not is_last


async def test_errors_are_passed_through(monkeypatch):
    async def failing(method, endpoint, **kwargs):
        return {"status": "error", "http_status": 401, "message": "Unauthorized"}

    monkeypatch.setattr(jira_agent, "_jira_request", failing)
    result = await GetMyTicketsTool().execute()
    assert result["status"] == "error"
    assert result["http_status"] == 401
