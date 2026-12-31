"""Regression tests: a whole message finds the stored facts it refers to."""

from __future__ import annotations

import pytest

from vera.memory.semantic import SemanticMemory


@pytest.fixture
def memory() -> SemanticMemory:
    store = SemanticMemory()
    store.remember("favorite_food", "sushi")
    store.remember("location", "New York")
    store.remember("dog", "Rex, a beagle")
    return store


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("What is my favorite food?", {"favorite_food"}),
        ("Please order some sushi for tonight.", {"favorite_food"}),
        ("How long is the flight from Oslo to New York?", {"location"}),
        ("Is Rex old enough to run with me?", {"dog"}),
    ],
)
def test_message_finds_the_facts_it_mentions(memory, message, expected):
    assert set(memory.search(message)) == expected


def test_unrelated_message_finds_nothing(memory):
    assert memory.search("Turn on the kitchen light") == {}


def test_common_words_do_not_match(memory):
    memory.remember("commute", "drives with the car and a bike")
    assert memory.search("What is the time and what will you do with it?") == {}


def test_only_whole_words_match(memory):
    memory.remember("pet", "cat")
    assert memory.search("Concatenate these petty strings") == {}


def test_partial_query_still_matches(memory):
    assert memory.search("favorite") == {"favorite_food": "sushi"}
    assert memory.search("sus") == {"favorite_food": "sushi"}
    assert memory.search("new yo") == {"location": "New York"}
