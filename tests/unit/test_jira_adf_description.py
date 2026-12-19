"""Jira tools with an ADF description.

``get_ticket`` reads ``GET /rest/api/3/issue/{id}``. Jira Cloud REST API v3
returns an issue's ``description`` there as an Atlassian Document Format
(ADF) tree (a dict), not a string; ``create_ticket`` in the same module sends
it in that form. ``_format_issue`` sliced the field as a string, so
``get_ticket`` (and ``start_work_on_ticket``, which calls it) raised
``KeyError: slice(None, 500, None)`` for a ticket with a description.

``_format_issue`` is shared, so the list tools are also checked here with an
ADF description in their (stubbed) responses.
"""

from __future__ import annotations

import asyncio

import pytest

from vera.brain.agents import jira_agent


def _text(t: str) -> dict:
    return {"type": "text", "text": t}


def _para(*inline: dict) -> dict:
    return {"type": "paragraph", "content": list(inline)}


ADF = {
    "type": "doc",
    "version": 1,
    "content": [
        _para(_text("Login fails for "), {"type": "mention", "attrs": {"id": "1", "text": "@Asha"}}, _text(".")),
        {"type": "heading", "attrs": {"level": 3}, "content": [_text("Steps")]},
        {
            "type": "orderedList",
            "content": [
                {"type": "listItem", "content": [_para(_text("Open the app"))]},
                {"type": "listItem", "content": [_para(_text("Sign in"), {"type": "hardBreak"}, _text("as admin"))]},
            ],
        },
    ],
}

ADF_TEXT = "Login fails for @Asha.\nSteps\nOpen the app\nSign in\nas admin"


def _issue(key: str, description) -> dict:
    return {
        "key": key,
        "fields": {
            "summary": "Login fails",
            "status": {"name": "To Do"},
            "priority": {"name": "High"},
            "issuetype": {"name": "Bug"},
            "description": description,
        },
    }


@pytest.fixture
def jira(monkeypatch):
    """Answer every Jira call from a fixed issue list; no network."""
    issues: list[dict] = []

    async def fake_request(method: str, endpoint: str, **kwargs):
        if endpoint.endswith("/sprint"):
            return {"status": "success", "data": {"values": [{"id": 9, "name": "Sprint 9"}]}}
        if endpoint.startswith("/rest/api/3/issue/"):
            return {"status": "success", "data": issues[0]}
        return {"status": "success", "data": {"issues": issues, "total": len(issues)}}

    monkeypatch.setattr(jira_agent, "_jira_request", fake_request)
    monkeypatch.setattr(
        jira_agent,
        "_get_jira_settings",
        lambda: type("Cfg", (), {"board_id": "1", "project_key": "PROJ", "base_url": "https://x.example"})(),
    )
    return issues


def _run(tool, **kwargs):
    return asyncio.run(tool.execute(**kwargs))


def test_get_ticket_reads_adf_description(jira):
    jira.append(_issue("PROJ-7", ADF))
    result = _run(jira_agent.GetTicketTool(), ticket_id="PROJ-7")
    assert result["status"] == "success"
    assert result["ticket"]["description"] == ADF_TEXT


@pytest.mark.parametrize(
    ("tool", "kwargs"),
    [
        (jira_agent.GetMyTicketsTool, {}),
        (jira_agent.ListSprintTicketsTool, {"board_id": "1"}),
        (jira_agent.SearchTicketsTool, {"query": "project = PROJ"}),
    ],
)
def test_ticket_lists_read_adf_descriptions(jira, tool, kwargs):
    jira.append(_issue("PROJ-7", ADF))
    jira.append(_issue("PROJ-8", None))
    result = _run(tool(), **kwargs)
    assert result["status"] == "success"
    assert [t["description"] for t in result["tickets"]] == [ADF_TEXT, ""]


@pytest.mark.parametrize(
    ("description", "expected"),
    [
        ("Plain text from API v2", "Plain text from API v2"),
        (None, ""),
        ({"type": "doc", "version": 1, "content": []}, ""),
        ({"type": "doc", "version": 1, "content": [_para()]}, ""),
        ({"type": "doc", "version": 1, "content": [_para(_text("a")), _para(_text("b"))]}, "a\nb"),
    ],
)
def test_description_forms(description, expected):
    assert jira_agent._format_issue(_issue("PROJ-1", description))["description"] == expected


def test_long_adf_description_is_cut_at_500_characters():
    long_doc = {"type": "doc", "version": 1, "content": [_para(_text("x" * 800))]}
    assert jira_agent._format_issue(_issue("PROJ-1", long_doc))["description"] == "x" * 500
