"""read_spreadsheet reads a file whatever the case of its extension.

``ReadSpreadsheetTool`` chose the reader with ``file_path.endswith(".csv")``,
so ``STOCK.CSV`` or ``Report.Csv`` went to the Excel reader and came back as
an error, and for ``BOOK.XLSX`` the sheet names were replaced by ``Sheet1``.
``convert_spreadsheet`` already matches extensions without case.
"""

from __future__ import annotations

import pytest

from vera.brain.agents.spreadsheet_agent import ConvertFormatTool, ReadSpreadsheetTool

pd = pytest.importorskip("pandas")

CSV_TEXT = "name,qty\npen,3\nink,5\n"
CSV_RESULT = {
    "status": "success",
    "rows": 2,
    "columns": ["name", "qty"],
    "data": [{"name": "pen", "qty": 3}, {"name": "ink", "qty": 5}],
    "sheets": ["Sheet1"],
}


def _csv(tmp_path, name: str) -> str:
    path = tmp_path / name
    path.write_text(CSV_TEXT, encoding="utf-8")
    return str(path)


@pytest.mark.parametrize("name", ["STOCK.CSV", "Report.Csv", "stock.cSV", "a.b.CSV", "Stock 2026.CSV"])
async def test_csv_with_an_upper_case_extension_is_read(tmp_path, name):
    result = await ReadSpreadsheetTool().execute(file_path=_csv(tmp_path, name))
    assert result == CSV_RESULT


@pytest.mark.parametrize("name", ["stock.csv", "a.b.csv", "CSV.csv"])
async def test_csv_with_a_lower_case_extension_is_read_as_before(tmp_path, name):
    result = await ReadSpreadsheetTool().execute(file_path=_csv(tmp_path, name))
    assert result == CSV_RESULT


async def test_a_file_convert_spreadsheet_reads_is_read_here_too(tmp_path):
    path = _csv(tmp_path, "EXPORT.CSV")
    out = tmp_path / "export.json"
    converted = await ConvertFormatTool().execute(input=path, output=str(out))
    assert converted["status"] == "success"
    result = await ReadSpreadsheetTool().execute(file_path=path)
    assert result["status"] == "success"
    assert result["rows"] == converted["rows"] == 2


class _Workbook:
    """Stands in for the Excel readers, so the test needs no Excel engine."""

    def __init__(self):
        self.read: list[tuple[str, object]] = []
        self.opened: list[str] = []

    def read_excel(self, path, sheet_name=0):
        self.read.append((path, sheet_name))
        return pd.DataFrame([{"name": "pen", "qty": 3}])

    def excel_file(self, path):
        self.opened.append(path)

        class _File:
            sheet_names = [f"Stock in {path}", "Orders"]

        return _File()


@pytest.fixture
def workbook(monkeypatch):
    book = _Workbook()
    monkeypatch.setattr(pd, "read_excel", book.read_excel)
    monkeypatch.setattr(pd, "ExcelFile", book.excel_file)
    return book


@pytest.mark.parametrize("name", ["BOOK.XLSX", "Book.Xlsx", "OLD.XLS"])
async def test_excel_with_an_upper_case_extension_lists_its_sheets(workbook, name):
    result = await ReadSpreadsheetTool().execute(file_path=name)
    assert result["status"] == "success"
    assert workbook.read == [(name, 0)]
    assert workbook.opened == [name]
    assert result["sheets"] == [f"Stock in {name}", "Orders"]


@pytest.mark.parametrize("name", ["book.xlsx", "old.xls"])
async def test_excel_with_a_lower_case_extension_lists_its_sheets_as_before(workbook, name):
    result = await ReadSpreadsheetTool().execute(file_path=name, sheet_name="Orders")
    assert result["status"] == "success"
    assert workbook.read == [(name, "Orders")]
    assert workbook.opened == [name]
    assert result["sheets"] == [f"Stock in {name}", "Orders"]


async def test_a_csv_name_is_not_sent_to_the_excel_reader(workbook, tmp_path):
    result = await ReadSpreadsheetTool().execute(file_path=_csv(tmp_path, "STOCK.CSV"))
    assert result == CSV_RESULT
    assert workbook.read == []
    assert workbook.opened == []
