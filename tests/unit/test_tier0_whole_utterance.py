"""Tier 0 canned replies must not swallow real requests (vera/brain/router.py)."""

from __future__ import annotations

import pytest

from vera.brain.router import TierRouter


@pytest.mark.parametrize(
    "text",
    [
        "Cancel my 3pm meeting tomorrow",
        "Stop the music",
        "Help me write an email",
        "Hey, turn on the lights",
        "What time is my dentist appointment?",
        "What time is it in Tokyo?",
        "Write a thank you note to my boss",
        "Say goodbye to Sam in French",
    ],
)
def test_requests_are_left_for_an_agent(text):
    assert TierRouter(None).try_tier0(text) is None


@pytest.mark.parametrize(
    ("text", "intent"),
    [
        ("Stop", "cancel"),
        ("Hey Vera, never mind that", "cancel"),
        ("Hello there", "greeting"),
        ("Hi", "greeting"),
        ("Good morning Vera!", "greeting"),
        ("Thank you so much", "thanks"),
        ("Bye, see you later", "goodbye"),
        ("Good night", "goodbye"),
        ("What time is it?", "get_time"),
        ("What's the current time please", "get_time"),
        ("What's today's date?", "get_date"),
        ("What day is it today?", "get_date"),
        ("Who are you?", "identity"),
        ("Help", "help"),
        ("Hey Vera, what can you do?", "help"),
        ("Set a timer for 5 minutes", "set_timer"),
    ],
)
def test_small_talk_still_answers_instantly(text, intent):
    decision = TierRouter(None).try_tier0(text)
    assert decision is not None
    assert decision.intent == intent
