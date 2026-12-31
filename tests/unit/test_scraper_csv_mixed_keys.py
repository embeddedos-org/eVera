"""WebScraper.to_csv must handle items that do not all share the same keys.

The CSV columns were taken from ``items[0]`` only, and ``csv.DictWriter``
raises ``ValueError`` on any key not in its fieldnames, so one scraped item
with an extra field made ``POST /automation/scrape`` (output_format=csv)
fail with a 500.
"""

from __future__ import annotations

import csv
import io

from vera.brain.agents.scraper import WebScraper


def _parse(text):
    return list(csv.reader(io.StringIO(text)))


def test_later_item_with_extra_key():
    items = [{"name": "a"}, {"name": "b", "price": "3"}]

    rows = _parse(WebScraper.to_csv(items))

    assert rows == [["name", "price"], ["a", ""], ["b", "3"]]


def test_columns_keep_first_seen_order_and_missing_values_are_blank():
    items = [{"b": 1, "a": 2}, {"c": 3}, {"a": 4, "d": 5}]

    rows = _parse(WebScraper.to_csv(items))

    assert rows == [
        ["b", "a", "c", "d"],
        ["1", "2", "", ""],
        ["", "", "3", ""],
        ["", "4", "", "5"],
    ]


def test_items_with_identical_keys_are_unchanged():
    items = [{"name": "a", "price": "1"}, {"name": "b", "price": "2"}]

    rows = _parse(WebScraper.to_csv(items))

    assert rows == [["name", "price"], ["a", "1"], ["b", "2"]]


def test_no_items_is_empty_string():
    assert WebScraper.to_csv([]) == ""
