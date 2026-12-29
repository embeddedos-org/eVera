"""Every data file that load_data opens must also work in the tools that use it.

load_data reads CSV, Excel, JSON and Parquet.  The other tools read only CSV
and passed everything else to the Excel reader, so a JSON file that had just
been loaded failed with "Excel file format cannot be determined".
"""

from __future__ import annotations

import json

import pandas as pd
import pytest

from vera.brain.agents.data_analyst import (
    AnalyzeDataTool,
    CleanDataTool,
    LoadDataTool,
    PivotTableTool,
    TrainModelTool,
)

ROWS = [
    {"dept": "Eng", "salary": 100},
    {"dept": "Eng", "salary": 120},
    {"dept": "Sales", "salary": 80},
    {"dept": "Sales", "salary": 80},
]


@pytest.fixture
def json_file(tmp_path):
    path = tmp_path / "staff.json"
    path.write_text(json.dumps(ROWS), encoding="utf-8")
    return str(path)


@pytest.fixture
def parquet_file(tmp_path, monkeypatch):
    """A .parquet path; the reader is replaced, as pyarrow is not a dependency."""
    path = str(tmp_path / "staff.parquet")

    def read_parquet(fp):
        assert fp == path
        return pd.DataFrame(ROWS)

    monkeypatch.setattr(pd, "read_parquet", read_parquet)
    return path


@pytest.fixture(params=["json_file", "parquet_file"])
def data_file(request):
    return request.getfixturevalue(request.param)


async def test_load_data(data_file):
    result = await LoadDataTool().execute(file_path=data_file)
    assert result["status"] == "success", result
    assert result["rows"] == 4


async def test_analyze_data(data_file):
    result = await AnalyzeDataTool().execute(file_path=data_file, analysis_type="distribution", column="salary")
    assert result["status"] == "success", result
    assert (result["min"], result["mean"], result["max"]) == (80.0, 95.0, 120.0)


async def test_clean_data(data_file, tmp_path):
    out = tmp_path / "cleaned.csv"
    result = await CleanDataTool().execute(file_path=data_file, action="drop_duplicates", output=str(out))
    assert result["status"] == "success", result
    assert out.read_text(encoding="utf-8").split() == ["dept,salary", "Eng,100", "Eng,120", "Sales,80"]


async def test_pivot_table(data_file):
    result = await PivotTableTool().execute(file_path=data_file, index="dept", values="salary", aggfunc="mean")
    assert result["status"] == "success", result
    assert result["pivot"] == {"salary": {"Eng": 110.0, "Sales": 80.0}}


async def test_train_model(tmp_path):
    pytest.importorskip("sklearn")
    path = tmp_path / "line.json"
    path.write_text(json.dumps([{"x": i, "y": 2 * i + 1} for i in range(40)]), encoding="utf-8")
    result = await TrainModelTool().execute(file_path=str(path), target_column="y", model_type="linear")
    assert result["status"] == "success", result
    assert result["metrics"]["r2"] == 1.0


@pytest.mark.parametrize("name", ["line.csv", "line.txt", "line.CSV", "line"])
async def test_train_model_reads_other_extensions_as_csv(tmp_path, name):
    pytest.importorskip("sklearn")
    path = tmp_path / name
    path.write_text("x,y\n" + "".join(f"{i},{2 * i + 1}\n" for i in range(40)), encoding="utf-8")
    result = await TrainModelTool().execute(file_path=str(path), target_column="y", model_type="linear")
    assert result["status"] == "success", result
    assert result["metrics"]["r2"] == 1.0


async def test_train_model_reads_excel(monkeypatch):
    pytest.importorskip("sklearn")
    table = pd.DataFrame({"x": range(40), "y": [2 * i + 1 for i in range(40)]})
    monkeypatch.setattr(pd, "read_excel", lambda fp: table)
    result = await TrainModelTool().execute(file_path="line.xlsx", target_column="y", model_type="linear")
    assert result["status"] == "success", result


async def test_other_extensions_still_use_the_excel_reader(tmp_path, monkeypatch):
    path = str(tmp_path / "staff.xlsx")
    seen = []
    monkeypatch.setattr(pd, "read_excel", lambda fp: seen.append(fp) or pd.DataFrame(ROWS))
    result = await AnalyzeDataTool().execute(file_path=path, analysis_type="missing")
    assert result["status"] == "success", result
    assert seen == [path]
