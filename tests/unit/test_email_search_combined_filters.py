"""search_emails combines the keyword with the sender and subject filters."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from vera.brain.agents import email_manager
from vera.brain.agents.email_manager import SearchEmailsTool


async def _criteria(monkeypatch, **kwargs) -> str:
    imap = MagicMock()
    imap.search.return_value = ("OK", [b""])
    monkeypatch.setattr(email_manager, "_get_imap_connection", lambda: (imap, None))
    result = await SearchEmailsTool().execute(**kwargs)
    assert result["status"] == "success"
    return imap.search.call_args.args[1]


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        ({"query": "invoice", "from_addr": "bob@example.com"}, 'FROM "bob@example.com" TEXT "invoice"'),
        ({"query": "invoice", "subject": "March"}, 'SUBJECT "March" TEXT "invoice"'),
        (
            {"query": "invoice", "from_addr": "bob@example.com", "subject": "March"},
            'FROM "bob@example.com" SUBJECT "March" TEXT "invoice"',
        ),
    ],
)
async def test_keyword_is_combined_with_other_filters(monkeypatch, kwargs, expected):
    assert await _criteria(monkeypatch, **kwargs) == expected


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        ({"query": "invoice"}, 'TEXT "invoice"'),
        ({"query": "", "from_addr": "bob@example.com"}, 'FROM "bob@example.com"'),
        ({}, "ALL"),
    ],
)
async def test_single_filters_are_unchanged(monkeypatch, kwargs, expected):
    assert await _criteria(monkeypatch, **kwargs) == expected
