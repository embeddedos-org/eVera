"""_parse_email() decodes a body with the charset declared in Content-Type."""

from __future__ import annotations

import pytest

from vera.brain.agents.email_manager import _parse_email

CASES = [
    ("Un caf\u00e9 \u00e0 Orl\u00e9ans", "iso-8859-1"),
    ("\u201cquoted\u201d \u20ac20", "windows-1252"),
    ("\u3053\u3093\u306b\u3061\u306f", "shift_jis"),
]


@pytest.mark.parametrize(("text", "charset"), CASES)
def test_single_part_body_uses_the_declared_charset(text, charset):
    raw = f"Content-Type: text/plain; charset={charset}\r\n\r\n".encode("ascii") + text.encode(charset)
    assert _parse_email(raw)["body"] == text


@pytest.mark.parametrize(("text", "charset"), CASES)
def test_multipart_body_uses_the_declared_charset(text, charset):
    raw = (
        b'Content-Type: multipart/alternative; boundary="b"\r\n\r\n'
        + f"--b\r\nContent-Type: text/plain; charset={charset}\r\n\r\n".encode("ascii")
        + text.encode(charset)
        + b"\r\n--b--\r\n"
    )
    assert _parse_email(raw)["body"] == text


@pytest.mark.parametrize("header", ["", "; charset=x-unknown", "; charset=us-ascii", "; charset=utf-8"])
def test_utf8_is_used_when_the_charset_does_not_help(header):
    raw = f"Content-Type: text/plain{header}\r\n\r\n".encode("ascii") + "caf\u00e9".encode()
    assert _parse_email(raw)["body"] == "caf\u00e9"
