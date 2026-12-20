"""_parse_email() decodes encoded and folded Subject and To headers.

Mail clients send a non-ASCII Subject or recipient name as RFC 2047 encoded
words (``=?UTF-8?B?...?=``), and long headers are folded over several lines.
read_inbox, search_emails and reply_email all read messages through
_parse_email(), which used to return the encoded words and line breaks as
they are.
"""

from __future__ import annotations

import asyncio
from email.header import decode_header, make_header
from unittest.mock import MagicMock, patch

from vera.brain.agents import email_manager
from vera.brain.agents.email_manager import ReplyEmailTool, _parse_email


def _raw(headers: list[str], body: bytes = b"hello\r\n") -> bytes:
    return ("\r\n".join(headers) + "\r\n\r\n").encode("ascii") + body


def test_base64_encoded_subject_is_decoded():
    msg = _parse_email(_raw(["Subject: =?UTF-8?B?Q2Fmw6kgbWVudQ==?="]))
    assert msg["subject"] == "Café menu"


def test_quoted_printable_subject_is_decoded():
    msg = _parse_email(_raw(["Subject: =?ISO-8859-1?Q?R=E9union_lundi?="]))
    assert msg["subject"] == "Réunion lundi"


def test_subject_mixing_plain_and_encoded_words():
    msg = _parse_email(_raw(["Subject: Invoice =?UTF-8?Q?n=C2=BA?= 42"]))
    assert msg["subject"] == "Invoice nº 42"


def test_folded_subject_of_two_encoded_words():
    msg = _parse_email(_raw(["Subject: =?UTF-8?B?w6l0w6k=?=", " =?UTF-8?B?IOKYgA==?="]))
    assert msg["subject"] == "été ☀"


def test_folded_ascii_subject_reads_as_one_line():
    msg = _parse_email(_raw(["Subject: Quarterly report for the", " north region"]))
    assert msg["subject"] == "Quarterly report for the north region"


def test_line_break_inside_an_encoded_subject_becomes_a_space():
    msg = _parse_email(_raw(["Subject: =?UTF-8?Q?Line_one=0D=0ALine_two?="]))
    assert msg["subject"] == "Line one Line two"


def test_encoded_to_header_is_decoded():
    msg = _parse_email(_raw(["To: =?UTF-8?Q?Jos=C3=A9?= <jose@example.com>"]))
    assert msg["to"] == "José <jose@example.com>"


def test_folded_to_header_reads_as_one_line():
    msg = _parse_email(_raw(["To: ann@example.com,", " bob@example.com"]))
    assert msg["to"] == "ann@example.com, bob@example.com"


def test_ascii_headers_are_unchanged():
    msg = _parse_email(_raw(["To: me@example.com", "Subject: Lunch at 12?"]))
    assert msg["subject"] == "Lunch at 12?"
    assert msg["to"] == "me@example.com"


def test_missing_and_empty_subject():
    assert _parse_email(_raw(["To: me@example.com"]))["subject"] == "(no subject)"
    assert _parse_email(_raw(["Subject: "]))["subject"] == ""


def test_unknown_charset_in_subject_is_left_as_is():
    msg = _parse_email(_raw(["Subject: =?x-unknown?Q?abc?="]))
    assert msg["subject"] == "=?x-unknown?Q?abc?="


def test_reply_subject_uses_the_decoded_subject(monkeypatch):
    raw = _raw(
        ["From: zoe@example.com", "Subject: =?UTF-8?B?Q2Fmw6kgbWVudQ==?="],
        b"See you there\r\n",
    )
    imap = MagicMock()
    imap.fetch.return_value = ("OK", [(b"1 (RFC822)", raw)])
    monkeypatch.setattr(email_manager, "_get_imap_connection", lambda: (imap, None))
    for name, value in {"VERA_SMTP_HOST": "smtp.example.com", "VERA_SMTP_USER": "me@example.com"}.items():
        monkeypatch.setenv(name, value)

    with patch.object(email_manager.smtplib, "SMTP") as smtp_cls:
        result = asyncio.run(ReplyEmailTool().execute(email_id="1", body="Thanks!"))

    assert result["status"] == "success"
    assert result["subject"] == "Re: Café menu"
    sent = smtp_cls.return_value.__enter__.return_value.send_message.call_args.args[0]
    assert str(make_header(decode_header(sent["Subject"]))) == "Re: Café menu"
    quoted = sent.get_payload()[0].get_payload(decode=True).decode("utf-8")
    assert "Subject: Café menu" in quoted
    sent.as_string()  # the reply serialises with the decoded subject
