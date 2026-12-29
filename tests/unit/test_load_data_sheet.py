"""load_data must read the Excel sheet that was asked for, not always the first."""

from __future__ import annotations

import pandas as pd
import pytest

from vera.brain.agents.data_analyst import LoadDataTool

SHEETS = {
    "Q1": pd.DataFrame({"region": ["North"], "sales": [10]}),
    "Q2": pd.DataFrame({"region": ["North", "South"], "sales": [70, 80]}),
}


@pytest.fixture(autouse=True)
def _workbook(monkeypatch):
    """Stand in for the Excel engine, with pandas' own sheet_name rules."""

    def read_excel(fp, sheet_name=0):
        assert fp == "sales.xlsx"
        if isinstance(sheet_name, int):
            return list(SHEETS.values())[sheet_name]
        if sheet_name not in SHEETS:
            raise ValueError(f"Worksheet named '{sheet_name}' not found")
        return SHEETS[sheet_name]

    monkeypatch.setattr(pd, "read_excel", read_excel)


async def test_reads_the_named_sheet():
    result = await LoadDataTool().execute(file_path="sales.xlsx", sheet_name="Q2")
    assert result["status"] == "success", result
    assert result["preview"] == [{"region": "North", "sales": 70}, {"region": "South", "sales": 80}]


async def test_unknown_sheet_is_an_error():
    result = await LoadDataTool().execute(file_path="sales.xlsx", sheet_name="Q3")
    assert result["status"] == "error", result
    assert "Q3" in result["message"]


@pytest.mark.parametrize("args", [{}, {"sheet_name": ""}, {"sheet_name": None}])
async def test_first_sheet_without_a_name(args):
    result = await LoadDataTool().execute(file_path="sales.xlsx", **args)
    assert result["status"] == "success", result
    assert result["preview"] == [{"region": "North", "sales": 10}]
