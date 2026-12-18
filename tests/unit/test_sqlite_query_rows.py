"""sqlite_query must return rows for every row-producing statement.

``SQLiteTool`` decided whether to return rows by checking that the SQL
started with ``SELECT``, so ``WITH ... SELECT``, ``PRAGMA`` and ``EXPLAIN``
returned ``{"affected": -1}`` and no rows.  Its ``finally: conn.close()``
also ran when ``connect`` itself had failed, so the real error was replaced
by ``UnboundLocalError``.
"""

from __future__ import annotations

import sqlite3

import pytest

from vera.brain.agents.database_agent import SQLiteTool


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "test.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE t (x INTEGER)")
    conn.executemany("INSERT INTO t VALUES (?)", [(1,), (2,)])
    conn.commit()
    conn.close()
    return str(path)


def _rows_in_db(path):
    conn = sqlite3.connect(path)
    try:
        return [r[0] for r in conn.execute("SELECT x FROM t ORDER BY x")]
    finally:
        conn.close()


async def _query(db, sql):
    return await SQLiteTool().execute(database=db, query=sql)


async def test_with_query_returns_rows(db):
    result = await _query(db, "WITH c AS (SELECT x FROM t) SELECT x FROM c ORDER BY x")

    assert result["status"] == "success"
    assert result["rows"] == [{"x": 1}, {"x": 2}]
    assert result["columns"] == ["x"]


async def test_pragma_returns_rows(db):
    result = await _query(db, "PRAGMA table_info(t)")

    assert result["status"] == "success"
    assert [r["name"] for r in result["rows"]] == ["x"]


async def test_select_still_returns_rows(db):
    result = await _query(db, "  select x from t order by x")

    assert result["rows"] == [{"x": 1}, {"x": 2}]
    assert result["count"] == 2


async def test_insert_returning_is_committed(db):
    result = await _query(db, "INSERT INTO t VALUES (3) RETURNING x")

    assert result["status"] == "success"
    assert result["rows"] == [{"x": 3}]
    assert _rows_in_db(db) == [1, 2, 3]


async def test_plain_insert_is_committed_and_counted(db):
    result = await _query(db, "INSERT INTO t VALUES (4)")

    assert result == {"status": "success", "affected": 1}
    assert _rows_in_db(db) == [1, 2, 4]


async def test_connect_failure_reports_the_sqlite_error(tmp_path):
    missing = tmp_path / "no-such-dir" / "x.db"

    result = await _query(str(missing), "SELECT 1")

    assert result["status"] == "error"
    assert "unable to open database file" in result["message"]
