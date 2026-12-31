"""_parse_email() reads the sender from a From header with no angle brackets."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from vera.brain.agents import email_manager
from vera.brain.agents.email_manager import ReplyEmailTool, _parse_email


def _raw(sender: str) -> bytes:
    return f"From: {sender}\r\nSubject: Hi\r\n\r\nhello\r\n".encode("ascii")


def test_bare_address():
    msg = _parse_email(_raw("bob@example.com"))
    assert msg["from"] == "bob@example.com"
    assert msg["from_name"] == ""


@pytest.mark.parametrize(
    ("header", "name"),
    [
        ("Bob Lee <bob@example.com>", "Bob Lee"),
        ('"Lee, Bob" <bob@example.com>', "Lee, Bob"),
        ("<bob@example.com>", ""),
    ],
)
def test_address_in_angle_brackets(header, name):
    msg = _parse_email(_raw(header))
    assert msg["from"] == "bob@example.com"
    assert msg["from_name"] == name


async def test_reply_goes_to_a_bare_address(monkeypatch):
    imap = MagicMock()
    imap.fetch.return_value = ("OK", [(b"1 (RFC822)", _raw("bob@example.com"))])
    monkeypatch.setattr(email_manager, "_get_imap_connection", lambda: (imap, None))
    smtp = MagicMock()
    monkeypatch.setattr(email_manager.smtplib, "SMTP", smtp)
    monkeypatch.setenv("VERA_SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("VERA_SMTP_USER", "me@example.com")
    monkeypatch.setenv("VERA_SMTP_PASS", "unused")

    result = await ReplyEmailTool().execute(email_id="1", body="Thanks")

    sent = smtp.return_value.__enter__.return_value.send_message.call_args.args[0]
    assert sent["To"] == "bob@example.com"
    assert result["replied_to"] == "bob@example.com"
