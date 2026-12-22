"""edit_file must leave the line endings of the rest of the file alone.

It read and wrote with universal newlines, so one small edit converted every
CRLF in the file to the platform's line ending.
"""

from __future__ import annotations

import pytest

from vera.brain.agents import coder


@pytest.fixture
def edit(tmp_path, monkeypatch):
    monkeypatch.setattr(coder, "ALLOWED_ROOTS", [tmp_path])
    monkeypatch.setattr(coder, "BLOCKED_PATHS", [])

    async def _edit(before: bytes, old: str, new: str) -> tuple[str, bytes]:
        path = tmp_path / "file.txt"
        path.write_bytes(before)
        result = await coder.EditFileTool().execute(path=str(path), old_text=old, new_text=new)
        return result["status"], path.read_bytes()

    return _edit


async def test_crlf_file_keeps_its_line_endings(edit):
    assert await edit(b"a\r\nb\r\nc\r\n", "b", "B") == ("success", b"a\r\nB\r\nc\r\n")


async def test_multi_line_edit_of_a_crlf_file(edit):
    assert await edit(b"a\r\nb\r\nc\r\n", "a\nb", "x\ny\nz") == ("success", b"x\r\ny\r\nz\r\nc\r\n")


async def test_mixed_line_endings_are_kept(edit):
    assert await edit(b"a\r\nb\nc\n", "b\nc", "B\nC") == ("success", b"a\r\nB\nC\n")


async def test_lf_file_stays_lf(edit):
    assert await edit(b"a\nb\nc\n", "a\nb", "A\nB") == ("success", b"A\nB\nc\n")


async def test_missing_text_leaves_the_file_untouched(edit):
    assert await edit(b"a\r\nb\r\n", "zzz", "y") == ("error", b"a\r\nb\r\n")
