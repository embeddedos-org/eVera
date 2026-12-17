"""Regression: spending analysis must match budgets regardless of category casing.

SetBudgetTool stores the category key as given, AddTransactionTool defaults to
lowercase "other", and SpendingAnalysisTool grouped by the raw string.  A budget
set for "Food" would never match a transaction logged under "food".
"""

from __future__ import annotations

import json
import asyncio
from pathlib import Path
from unittest.mock import patch

import pytest

from vera.brain.agents.finance import (
    AddTransactionTool,
    SetBudgetTool,
    SpendingAnalysisTool,
)


@pytest.fixture()
def finance_file(tmp_path: Path):
    """Provide a temporary finance.json and patch DATA_DIR to use it."""
    fp = tmp_path / "finance.json"
    fp.write_text("{}")
    with patch("vera.brain.agents.finance.DATA_DIR", tmp_path):
        yield fp


def _run(coro):
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


class TestSpendingCategoryCase:
    """Budget look-up must be case-insensitive."""

    def test_budget_matches_transaction_different_case(self, finance_file: Path):
        # Set budget with title-case
        result = _run(SetBudgetTool().execute(category="Food", amount=200))
        assert result["status"] == "success"

        # Add expense with lower-case
        _run(
            AddTransactionTool().execute(
                description="Groceries",
                amount=-50,
                category="food",
            )
        )

        analysis = _run(SpendingAnalysisTool().execute(period="month"))
        assert analysis["status"] == "success"

        budget_status = analysis["analysis"].get("budget_status", {})
        # The budget key (stored as "food" after normalisation) must show the spend
        food_entry = budget_status.get("food") or budget_status.get("Food")
        assert food_entry is not None, f"No budget entry for food/Food: {budget_status}"
        assert food_entry["spent"] == 50.0, f"Expected 50 spent, got {food_entry['spent']}"

    def test_default_category_is_lowercase(self, finance_file: Path):
        """AddTransactionTool defaults to 'other'; analysis must not use 'Other'."""
        _run(
            AddTransactionTool().execute(description="Misc", amount=-10)
        )

        data = json.loads(finance_file.read_text())
        txn = data["transactions"][0]
        assert txn["category"] == "other"

        analysis = _run(SpendingAnalysisTool().execute(period="month"))
        cats = analysis["analysis"]["categories"]
        assert "Other" not in cats, f"'Other' (title-case) should not appear: {cats}"
        assert "other" in cats

    def test_set_budget_normalises_key(self, finance_file: Path):
        """SetBudgetTool must store the key in a normalised form."""
        _run(SetBudgetTool().execute(category="TRANSPORT", amount=100))
        data = json.loads(finance_file.read_text())
        keys = list(data["budgets"].keys())
        assert keys == ["transport"], f"Expected ['transport'], got {keys}"
