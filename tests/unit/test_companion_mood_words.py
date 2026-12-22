"""Companion offline mood replies must match whole words.

Moods were found as substrings, so "I'm feeling unhappy" matched "happy" and
got the celebration reply, and "retired" matched "tired".
"""

from __future__ import annotations

import pytest

from vera.brain.agents.companion import MOOD_RESPONSES, CompanionAgent


def _reply(transcript):
    return CompanionAgent().respond_offline({"transcript": transcript, "intent": "", "user_name": ""})


def test_unhappy_gets_the_sad_reply():
    assert _reply("I'm feeling unhappy") == MOOD_RESPONSES["sad"]


def test_mood_inside_another_word_is_ignored():
    assert _reply("I'm feeling great since I retired").startswith("How are you feeling")


@pytest.mark.parametrize("mood", ["happy", "sad", "tired", "stressed", "excited", "angry"])
def test_whole_words_still_match(mood):
    assert _reply(f"I'm feeling {mood}!") == MOOD_RESPONSES[mood]
