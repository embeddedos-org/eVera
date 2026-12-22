"""export_slides_pdf reports what LibreOffice did and honours the output path."""

from __future__ import annotations

import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from vera.brain.agents.presentation_agent import ExportPDFTool


@pytest.fixture
def office(tmp_path, monkeypatch):
    """Replace LibreOffice: writes <input stem>.pdf to --outdir, or the working directory."""
    workdir = tmp_path / "cwd"
    workdir.mkdir()
    monkeypatch.chdir(workdir)
    state = SimpleNamespace(returncode=0, writes=True)

    def run(args, **kwargs):
        folder = Path(args[args.index("--outdir") + 1]) if "--outdir" in args else Path.cwd()
        if state.writes:
            (folder / f"{Path(args[-1]).stem}.pdf").write_bytes(b"%PDF-1.4")
        stderr = "" if state.writes else "source file could not be loaded"
        return SimpleNamespace(returncode=state.returncode, stdout="", stderr=stderr)

    monkeypatch.setattr(subprocess, "run", run)
    return state


@pytest.fixture
def deck(tmp_path):
    folder = tmp_path / "slides"
    folder.mkdir()
    path = folder / "deck.pptx"
    path.write_bytes(b"pptx")
    return path


async def test_pdf_is_written_to_the_output_path(office, deck, tmp_path):
    out = tmp_path / "final.pdf"
    result = await ExportPDFTool().execute(input=str(deck), output=str(out))
    assert result == {"status": "success", "output": str(out)}
    assert out.read_bytes() == b"%PDF-1.4"


async def test_default_output_is_next_to_the_input(office, deck):
    result = await ExportPDFTool().execute(input=str(deck))
    assert result["status"] == "success"
    assert Path(result["output"]) == deck.with_suffix(".pdf")
    assert deck.with_suffix(".pdf").exists()


@pytest.mark.parametrize("returncode", [1, 0])
async def test_failed_conversion_is_an_error(office, deck, tmp_path, returncode):
    office.writes = False
    office.returncode = returncode
    result = await ExportPDFTool().execute(input=str(deck), output=str(tmp_path / "final.pdf"))
    assert result["status"] == "error"
    assert "could not be loaded" in result["message"]
