"""hashtag_generator must not return the same hashtag twice, or a bare "#".

The tool builds its list from the whole topic, the topic's first three words
and four fixed tags. A one-word topic is its own first word, so its hashtag
came out twice; an empty topic gave "#".
"""

from __future__ import annotations

import pytest

from vera.brain.agents.social_media_agent import HashtagGeneratorTool

FIXED = ["#trending", "#viral", "#instagood", "#explore"]


async def hashtags(**kw) -> list[str]:
    result = await HashtagGeneratorTool().execute(**kw)
    assert result["status"] == "success"
    return result["hashtags"]


async def test_one_word_topic_is_listed_once():
    assert await hashtags(topic="coffee") == ["#coffee", *FIXED]


async def test_one_word_topic_with_spaces_around_it():
    assert await hashtags(topic="  coffee  ") == ["#coffee", *FIXED]


@pytest.mark.parametrize("topic", ["coffee\t", "coffee\n", "\r\ncoffee", "coffee\u00a0"])
async def test_one_word_topic_with_other_whitespace(topic):
    """A tab, a line break or a no-break space is not part of the hashtag."""
    assert await hashtags(topic=topic) == ["#coffee", *FIXED]


async def test_words_separated_by_other_whitespace():
    assert await hashtags(topic="machine\tlearning") == ["#machinelearning", "#machine", "#learning", *FIXED]


async def test_count_is_not_used_up_by_a_repeat():
    """Three hashtags were asked for: three different ones come back."""
    assert await hashtags(topic="coffee", count=3) == ["#coffee", "#trending", "#viral"]


async def test_topic_that_is_a_fixed_tag():
    assert await hashtags(topic="trending") == FIXED


async def test_repeated_word_in_the_topic():
    assert await hashtags(topic="Coffee Coffee") == ["#coffeecoffee", "#coffee", *FIXED]


async def test_topic_ending_in_a_fixed_tag_word():
    assert await hashtags(topic="go viral") == ["#goviral", "#go", "#viral", "#trending", "#instagood", "#explore"]


@pytest.mark.parametrize("kw", [{"topic": ""}, {"topic": "   "}, {}])
async def test_no_topic_gives_no_bare_hash(kw):
    assert await hashtags(**kw) == FIXED


@pytest.mark.parametrize(
    "topic",
    [
        "coffee",
        "trending",
        "Coffee Coffee",
        "go viral",
        "a a a a",
        "",
        "\t\n",
        "coffee\tcoffee\n",
        "machine learning",
        "one two three four five",
    ],
)
async def test_no_hashtag_twice_and_none_empty(topic):
    tags = await hashtags(topic=topic)
    assert len(tags) == len(set(tags))
    assert "#" not in tags


async def test_topic_of_two_words_is_unchanged():
    """Control: this list had no repeat and stays as it was."""
    assert await hashtags(topic="machine learning") == ["#machinelearning", "#machine", "#learning", *FIXED]


async def test_only_the_first_three_words_get_their_own_tag():
    """Control: unchanged."""
    assert await hashtags(topic="one two three four five") == [
        "#onetwothreefourfive",
        "#one",
        "#two",
        "#three",
        *FIXED,
    ]


async def test_count_cuts_the_list():
    """Control: unchanged."""
    assert await hashtags(topic="machine learning", count=2) == ["#machinelearning", "#machine"]
