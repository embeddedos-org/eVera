"""pdf_info reads the page count and metadata before the file is closed."""

from __future__ import annotations

import pytest

PyPDF2 = pytest.importorskip("PyPDF2")

from vera.brain.agents.pdf_agent import PDFInfoTool  # noqa: E402


def _make_pdf(path, pages, metadata=None):
    writer = PyPDF2.PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=72, height=72)
    if metadata:
        writer.add_metadata(metadata)
    with open(path, "wb") as f:
        writer.write(f)
    return str(path)


async def test_page_count_and_metadata(tmp_path):
    path = _make_pdf(tmp_path / "a.pdf", 3, {"/Title": "Report", "/Author": "Ann"})
    result = await PDFInfoTool().execute(file_path=path)
    assert result["status"] == "success", result
    assert (result["pages"], result["title"], result["author"]) == (3, "Report", "Ann")


async def test_pdf_without_metadata(tmp_path):
    result = await PDFInfoTool().execute(file_path=_make_pdf(tmp_path / "a.pdf", 1))
    assert result["status"] == "success", result
    assert result["pages"] == 1
