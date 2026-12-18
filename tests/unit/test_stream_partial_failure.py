"""stream() must not fall back to another model once output has started.

``ProviderManager.stream`` moved on to the next model whenever a model's
stream raised, even after that model had already yielded tokens.  The
caller then received the first model's partial answer followed by the
second model's complete answer ("The capitalThe capital of France is
Paris.").
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from vera.providers.manager import ProviderManager
from vera.providers.models import ModelTier

MESSAGES = [{"role": "user", "content": "capital of France?"}]


def _chunk(text):
    chunk = MagicMock()
    chunk.choices = [MagicMock(delta=MagicMock(content=text))]
    return chunk


def _stream(*texts, fail_after=False):
    async def gen():
        for text in texts:
            yield _chunk(text)
        if fail_after:
            raise ConnectionError("connection dropped")

    return gen()


@pytest.fixture
def litellm_mock():
    with patch("vera.providers.manager.litellm") as mock:
        yield mock


async def _collect(pm):
    out = []
    async for chunk in pm.stream(MESSAGES, tier=ModelTier.SPECIALIST):
        out.append(chunk)
    return out


async def test_failure_after_output_is_raised_not_followed_by_another_answer(litellm_mock):
    litellm_mock.acompletion = AsyncMock(
        side_effect=[
            _stream("The capital", fail_after=True),
            _stream("The capital of France is Paris."),
        ]
    )
    out = []

    with pytest.raises(ConnectionError, match="connection dropped"):
        async for chunk in ProviderManager().stream(MESSAGES, tier=ModelTier.SPECIALIST):
            out.append(chunk)

    assert out == ["The capital"]
    assert litellm_mock.acompletion.await_count == 1


async def test_failure_before_output_still_falls_back(litellm_mock):
    litellm_mock.acompletion = AsyncMock(
        side_effect=[
            ConnectionError("refused"),
            _stream(fail_after=True),  # fails before its first token too
            _stream("Paris."),
        ]
    )

    out = await _collect(ProviderManager())

    assert out == ["Paris."]
    assert litellm_mock.acompletion.await_count == 3


async def test_successful_stream_is_unchanged(litellm_mock):
    litellm_mock.acompletion = AsyncMock(return_value=_stream("Par", "is."))

    out = await _collect(ProviderManager())

    assert out == ["Par", "is."]
    assert litellm_mock.acompletion.await_count == 1
