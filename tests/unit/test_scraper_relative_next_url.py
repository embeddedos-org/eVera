"""WebScraper must follow a relative "next page" link.

The link found in the page was passed to ``page.goto`` as is.  A browser page
rejects a relative URL, so scraping stopped after page 1 with an error.  The
page and the model are doubles: no browser, network or LLM is used.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from urllib.parse import urlparse

import pytest

from vera.brain.agents import browser
from vera.brain.agents.scraper import WebScraper


class _Page:
    """Navigates like Playwright: absolute URLs only."""

    def __init__(self):
        self.url = "about:blank"
        self.visited = []

    async def goto(self, url, **kwargs):
        if not urlparse(url).scheme:
            raise ValueError(f"Cannot navigate to invalid URL: {url}")
        self.url = url
        self.visited.append(url)

    async def content(self):
        return "<html></html>"


class _Provider:
    def __init__(self, next_url):
        self.next_url = next_url

    async def complete(self, messages, **kwargs):
        if "next page" in messages[0]["content"]:
            reply = {"has_next": True, "next_url": self.next_url}
        else:
            reply = [{"name": "item"}]
        return SimpleNamespace(content=json.dumps(reply))


@pytest.mark.parametrize(
    ("next_url", "expected"),
    [
        ("?page=2", "https://shop.example/list/items?page=2"),
        ("/list/2", "https://shop.example/list/2"),
        ("page2.html", "https://shop.example/list/page2.html"),
        ("https://other.example/2", "https://other.example/2"),
    ],
)
async def test_next_page_is_followed(monkeypatch, next_url, expected):
    page = _Page()

    async def get_page():
        return page

    monkeypatch.setattr(browser, "_get_page", get_page)

    start = "https://shop.example/list/items"
    result = await WebScraper(_Provider(next_url)).scrape(start, {"name": "name"}, max_pages=2)

    assert (result.status, result.error) == ("success", None)
    assert page.visited == [start, expected]
    assert result.total_items == 2
