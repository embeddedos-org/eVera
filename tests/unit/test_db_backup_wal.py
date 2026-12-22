"""db_backup must include, and restore must discard, SQLite's write-ahead log.

In WAL mode recent commits live in ``<db>-wal`` until a checkpoint.  Backup
copied only the main file, so those commits were missing from it.  Restore
left the old log in place, and SQLite applied it to the restored database.
"""

from __future__ import annotations

import shutil
import sqlite3
from contextlib import closing

import pytest

from vera.brain.agents.database_agent import BackupTool


@pytest.fixture(autouse=True)
def workdir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # backups go to data/backups under the working directory


def _rows(path):
    with closing(sqlite3.connect(path)) as conn:
        return [r[0] for r in conn.execute("SELECT x FROM t ORDER BY x")]


def _create(path, rows):
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("CREATE TABLE t (x INTEGER)")
    conn.executemany("INSERT INTO t VALUES (?)", [(r,) for r in rows])
    conn.commit()
    return conn  # while this is open, the rows are only in <path>-wal


async def test_backup_contains_commits_still_in_the_log(tmp_path):
    db = tmp_path / "app.db"
    with closing(_create(db, [1, 2])):
        result = await BackupTool().execute(action="backup", database=str(db))

    assert result["status"] == "success"
    assert _rows(result["backup"]) == [1, 2]


async def test_restore_is_not_overwritten_by_the_old_log(tmp_path):
    good = tmp_path / "good.db"
    _create(good, [1, 2]).close()
    # A crashed process leaves the database and its log behind.
    live, db = tmp_path / "live.db", tmp_path / "app.db"
    with closing(_create(live, [7, 8, 9])):
        shutil.copy(live, db)
        shutil.copy(f"{live}-wal", f"{db}-wal")

    result = await BackupTool().execute(action="restore", database=str(db), backup_path=str(good))

    assert result["status"] == "success"
    assert _rows(db) == [1, 2]


async def test_backup_of_a_missing_database_fails_without_creating_it(tmp_path):
    db = tmp_path / "missing.db"

    with pytest.raises((OSError, sqlite3.OperationalError)):
        await BackupTool().execute(action="backup", database=str(db))

    assert not db.exists()
