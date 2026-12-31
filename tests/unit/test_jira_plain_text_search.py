"""search_tickets tells plain text and JQL apart."""

from __future__ import annotations

import pytest

from vera.brain.agents import jira_agent
from vera.brain.agents.jira_agent import SearchTicketsTool


async def _sent_jql(monkeypatch, query: str) -> str:
    sent = []

    async def fake_request(method, endpoint, **kwargs):
        sent.append(kwargs["params"]["jql"])
        return {"status": "success", "data": {"issues": []}}

    monkeypatch.setattr(jira_agent, "_jira_request", fake_request)
    await SearchTicketsTool().execute(query=query)
    return sent[0]


@pytest.mark.parametrize(
    "query",
    ["login page", "login error", "android crash", "password reset form", "search and filter", "sort order by date"],
)
async def test_plain_text_is_wrapped(monkeypatch, query):
    assert await _sent_jql(monkeypatch, query) == f'text ~ "{query}" ORDER BY updated DESC'


@pytest.mark.parametrize(
    "query",
    [
        "project = PROJ",
        'project = PROJ AND status = "To Do"',
        'summary ~ "login"',
        "created > -7d",
        "project in (A, B)",
        "assignee is EMPTY",
        "resolution IS NOT EMPTY order by created",
        "ORDER BY created DESC",
    ],
)
async def test_jql_is_passed_through(monkeypatch, query):
    assert await _sent_jql(monkeypatch, query) == query
