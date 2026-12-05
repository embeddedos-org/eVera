"""Verify that PDFSplitTool reads pages while the file handle is still open.

Regression test for the bug where PdfReader was created inside a ``with``
block but its pages were accessed after the block exited, causing reads
from a closed file handle.
"""

import asyncio
import os
import tempfile

import pytest

PyPDF2 = pytest.importorskip("PyPDF2")

from vera.brain.agents.pdf_agent import PDFSplitTool  # noqa: E402


def _make_pdf(path: str, num_pages: int = 3) -> None:
    """Create a minimal multi-page PDF at *path*."""
    writer = PyPDF2.PdfWriter()
    for i in range(num_pages):
        writer.add_blank_page(width=72, height=72)
    with open(path, "wb") as f:
        writer.write(f)


class TestPDFSplitClosedHandle:
    """Pages must be read while the source file handle is open."""

    def test_split_single_page(self, tmp_path):
        src = str(tmp_path / "input.pdf")
        out = str(tmp_path / "out.pdf")
        _make_pdf(src, num_pages=3)

        tool = PDFSplitTool()
        result = asyncio.run(
            tool.execute(file_path=src, pages="2", output=out)
        )

        assert result["status"] == "success"
        assert result["pages"] == 1
        assert os.path.exists(out)

        reader = PyPDF2.PdfReader(out)
        assert len(reader.pages) == 1

    def test_split_range(self, tmp_path):
        src = str(tmp_path / "input.pdf")
        out = str(tmp_path / "out.pdf")
        _make_pdf(src, num_pages=5)

        tool = PDFSplitTool()
        result = asyncio.run(
            tool.execute(file_path=src, pages="2-4", output=out)
        )

        assert result["status"] == "success"
        assert result["pages"] == 3

    def test_split_comma_list(self, tmp_path):
        src = str(tmp_path / "input.pdf")
        out = str(tmp_path / "out.pdf")
        _make_pdf(src, num_pages=5)

        tool = PDFSplitTool()
        result = asyncio.run(
            tool.execute(file_path=src, pages="1,3,5", output=out)
        )

        assert result["status"] == "success"
        assert result["pages"] == 3
