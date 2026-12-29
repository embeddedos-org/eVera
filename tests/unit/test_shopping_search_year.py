"""deal_finder and product_review must search for this year's results.

Both tools added a fixed "2025" to the search query, so from 2026 on they
asked for last year's coupons and reviews.
"""

from __future__ import annotations

import sys
import types
from datetime import date

import pytest

from vera.brain.agents import shopping_agent
from vera.brain.agents.shopping_agent import DealFinderTool, ProductReviewTool


def _fake_ddgs(monkeypatch) -> list[str]:
    queries: list[str] = []

    class FakeDDGS:
        def __enter__(self) -> FakeDDGS:
            return self

        def __exit__(self, *exc) -> None:
            return None

        def text(self, query: str, max_results: int = 5) -> list[dict]:
            queries.append(query)
            return [{"title": "t", "href": "https://example.com", "body": "b"}]

    module = types.ModuleType("duckduckgo_search")
    setattr(module, "DDGS", FakeDDGS)
    monkeypatch.setitem(sys.modules, "duckduckgo_search", module)
    return queries


def _today_is(monkeypatch, year: int) -> None:
    class FixedDate(date):
        @classmethod
        def today(cls) -> FixedDate:
            return cls(year, 6, 15)

    monkeypatch.setattr(shopping_agent, "date", FixedDate, raising=False)


@pytest.mark.parametrize("year", [2026, 2027, 2031])
async def test_deal_finder_searches_current_year(monkeypatch, year):
    queries = _fake_ddgs(monkeypatch)
    _today_is(monkeypatch, year)
    result = await DealFinderTool().execute(query="headphones")
    assert result["status"] == "success"
    assert queries == [f"headphones coupon deal discount {year}"]


@pytest.mark.parametrize("year", [2026, 2027, 2031])
async def test_product_review_searches_current_year(monkeypatch, year):
    queries = _fake_ddgs(monkeypatch)
    _today_is(monkeypatch, year)
    result = await ProductReviewTool().execute(product="headphones")
    assert result["status"] == "success"
    assert queries == [f"headphones review rating {year}"]


async def test_queries_use_the_real_date_by_default(monkeypatch):
    queries = _fake_ddgs(monkeypatch)
    await DealFinderTool().execute(query="tv")
    await ProductReviewTool().execute(product="tv")
    year = str(date.today().year)
    assert all(q.endswith(year) for q in queries), queries
