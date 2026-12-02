"""WeeklyReviewTool and MonthlyReviewTool must use the ISO year (%G) with ISO
week numbers (%V), not the calendar year (%Y).

At year boundaries these two diverge: on 2024-12-30 (Monday of ISO week 1 of
2025) ``strftime("%Y-W%V")`` produces ``"2024-W01"`` while
``strftime("%G-W%V")`` produces ``"2025-W01"``.  Since
``WeeklyReviewTool`` parses the identifier with ``%G-W%V-%u``, a
``%Y``-generated string selects the wrong week (early January of the
*previous* year).  ``MonthlyReviewTool`` has the same mismatch when it
builds week IDs for each day of the month.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from vera.brain.agents.planner import (
    DATA_DIR,
    MonthlyReviewTool,
    WeeklyReviewTool,
    _ensure_dirs,
)


@pytest.fixture(autouse=True)
def _isolate_data(tmp_path, monkeypatch):
    """Point the planner's data directory at a temp directory."""
    monkeypatch.setattr("vera.brain.agents.planner.DATA_DIR", tmp_path)
    monkeypatch.setattr("vera.brain.agents.planner.REVIEWS_DIR", tmp_path / "reviews")
    (tmp_path / "reviews" / "daily").mkdir(parents=True)
    (tmp_path / "reviews" / "weekly").mkdir(parents=True)
    (tmp_path / "reviews" / "monthly").mkdir(parents=True)
    (tmp_path / "goals.json").write_text("[]")


def _write_daily(tmp_path: Path, date_str: str) -> None:
    path = tmp_path / "reviews" / "daily" / f"{date_str}.json"
    path.write_text(json.dumps({"date": date_str, "review": {"date": date_str}}))


# ── WeeklyReviewTool ─────────────────────────────────────────────────────────


async def test_weekly_default_week_at_year_boundary(tmp_path):
    """On 2024-12-30 (Mon of ISO week 2025-W01) the default 'this_week' must
    collect daily reviews from 2024-12-30 to 2025-01-05, not from 2024-01-01
    to 2024-01-07.
    """
    # Seed daily reviews for the correct week (2024-12-30 .. 2025-01-05)
    for day in range(30, 32):
        _write_daily(tmp_path, f"2024-12-{day:02d}")
    for day in range(1, 6):
        _write_daily(tmp_path, f"2025-01-{day:02d}")

    # Also seed daily reviews for the wrong week (2024-01-01 .. 2024-01-07)
    # so that if the bug is present, the tool will find them instead.
    for day in range(1, 8):
        _write_daily(tmp_path, f"2024-01-{day:02d}")

    fake_now = datetime(2024, 12, 30, 10, 0)
    with patch("vera.brain.agents.planner.datetime") as mock_dt:
        mock_dt.now.return_value = fake_now
        mock_dt.strptime = datetime.strptime
        mock_dt.side_effect = lambda *a, **k: datetime(*a, **k)

        result = await WeeklyReviewTool().execute(week="this_week")

    assert result["status"] == "success"
    review = result["review"]
    # Must find the 7 daily reviews from the actual week, not the wrong year.
    assert review["daily_reviews_found"] == 7
    dates = sorted(r.get("date", "") for r in review["daily_reviews"])
    assert dates[0] == "2024-12-30"
    assert dates[-1] == "2025-01-05"


async def test_weekly_explicit_week_at_boundary(tmp_path):
    """An explicit '2025-W01' must map to 2024-12-30 .. 2025-01-05."""
    for day in range(30, 32):
        _write_daily(tmp_path, f"2024-12-{day:02d}")
    for day in range(1, 6):
        _write_daily(tmp_path, f"2025-01-{day:02d}")

    result = await WeeklyReviewTool().execute(week="2025-W01")
    assert result["status"] == "success"
    assert result["review"]["daily_reviews_found"] == 7


# ── MonthlyReviewTool ────────────────────────────────────────────────────────


async def test_monthly_december_at_year_boundary(tmp_path):
    """December 2024's monthly review must include '2025-W01' because
    2024-12-30 and 2024-12-31 fall in ISO week 2025-W01.
    """
    # Save a weekly review under the correct ISO-year name.
    weekly_dir = tmp_path / "reviews" / "weekly"
    (weekly_dir / "2025-W01.json").write_text(json.dumps({"week": "2025-W01"}))
    # Also save one under the wrong (calendar-year) name.
    (weekly_dir / "2024-W01.json").write_text(json.dumps({"week": "2024-W01"}))

    result = await MonthlyReviewTool().execute(month="2024-12")
    assert result["status"] == "success"
    review = result["review"]

    # The last two days of December 2024 are in ISO week 2025-W01.
    # The monthly review must reference that file, not 2024-W01.
    week_ids_found = [r.get("week") for r in review["weekly_reviews"]]
    assert "2025-W01" in week_ids_found
    # 2024-W01 belongs to January 2024, NOT December 2024.
    assert "2024-W01" not in week_ids_found
