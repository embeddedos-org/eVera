"""CompanionAgent.respond_offline: "I'm ..." is an introduction only with a name.

Any transcript containing "i'm " or "i am " used to get the "Nice to meet
you!" greeting, so "I'm feeling stressed" or "I am so bored" never reached the
mood or activity replies.
"""

from __future__ import annotations

from typing import Any

import pytest

from vera.brain.agents.companion import ACTIVITIES, MOOD_RESPONSES, CompanionAgent


def _reply(transcript: str, user_name: str = "", intent: str = "") -> str:
    state: dict[str, Any] = {"transcript": transcript, "user_name": user_name, "intent": intent}
    return CompanionAgent().respond_offline(state)  # type: ignore[arg-type]


@pytest.mark.parametrize("mood", ["stressed", "sad", "tired", "angry"])
@pytest.mark.parametrize("user_name", ["", "Alex"])
def test_feeling_is_answered_as_a_mood(mood: str, user_name: str) -> None:
    reply = _reply(f"I'm feeling {mood} today", user_name=user_name)
    assert "Nice to meet you" not in reply
    assert reply == MOOD_RESPONSES[mood]


@pytest.mark.parametrize("transcript", ["I am so bored", "i'm bored, suggest something"])
def test_bored_gets_an_activity(transcript: str) -> None:
    assert _reply(transcript) in ACTIVITIES


def test_joke_request_with_im_gets_a_joke() -> None:
    reply = _reply("I'm in the mood for a joke", user_name="Alex")
    assert reply.startswith("Here's one for you, Alex!")


@pytest.mark.parametrize(
    ("transcript", "user_name", "expected"),
    [
        ("My name is Alex", "Alex", "Nice to meet you, Alex!"),
        ("I'm Alex", "Alex", "Nice to meet you, Alex!"),
        ("hi, I am alex.", "Alex", "Nice to meet you, Alex!"),
        ("call me Sam", "", "Nice to meet you!"),
    ],
)
def test_real_introductions_still_greeted(transcript: str, user_name: str, expected: str) -> None:
    assert _reply(transcript, user_name=user_name).startswith(expected)
