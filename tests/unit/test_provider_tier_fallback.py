"""Tier fallback must escalate by capability, not alphabetically.

``ProviderManager.complete`` and ``stream`` fell back from a tier with no
models with ``if fallback_tier > tier``.  ``ModelTier`` is a ``str`` Enum, so
that compares the tier *names*: STRATEGIST (used by the income, live_trader
and work_pilot agents) was served by VISION models, ARCHITECT by FAST models,
and an empty EXECUTOR fell back *down* to FAST.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from vera.providers.manager import ProviderManager
from vera.providers.models import ALL_MODELS, ModelTier

TIER_OF = {m.id: m.tier for m in ALL_MODELS}
MESSAGES = [{"role": "user", "content": "hi"}]


@pytest.fixture
def litellm_mock():
    with patch("vera.providers.manager.litellm") as mock:
        response = MagicMock()
        response.choices = [MagicMock(message=MagicMock(content="ok", tool_calls=None))]
        response.usage = MagicMock(prompt_tokens=1, completion_tokens=1, total_tokens=2)
        mock.acompletion = AsyncMock(return_value=response)
        mock.completion_cost = MagicMock(return_value=0.0)
        yield mock


def _tier_called(litellm_mock):
    return TIER_OF[litellm_mock.acompletion.call_args.kwargs["model"]]


@pytest.mark.parametrize("alias", [ModelTier.STRATEGIST, ModelTier.ARCHITECT])
async def test_alias_tiers_are_served_by_specialist_models(litellm_mock, alias):
    await ProviderManager().complete(MESSAGES, tier=alias)

    assert _tier_called(litellm_mock) == ModelTier.SPECIALIST


@pytest.mark.parametrize(
    "empty, expected",
    [
        (ModelTier.FAST, ModelTier.EXECUTOR),
        (ModelTier.EXECUTOR, ModelTier.SPECIALIST),
        (ModelTier.SPECIALIST, ModelTier.REASONING),
    ],
)
async def test_empty_tier_escalates_to_the_next_more_capable_tier(litellm_mock, empty, expected):
    pm = ProviderManager()
    pm._models[empty] = []

    await pm.complete(MESSAGES, tier=empty)

    assert _tier_called(litellm_mock) == expected


async def test_no_models_at_or_above_the_tier_is_an_error(litellm_mock):
    pm = ProviderManager()
    pm._models[ModelTier.REASONING] = []

    with pytest.raises(RuntimeError, match="No models available"):
        await pm.complete(MESSAGES, tier=ModelTier.REASONING)
    litellm_mock.acompletion.assert_not_called()


async def test_stream_resolves_alias_tiers_the_same_way(litellm_mock):
    async def _chunks():
        chunk = MagicMock()
        chunk.choices = [MagicMock(delta=MagicMock(content="ok"))]
        yield chunk

    litellm_mock.acompletion = AsyncMock(return_value=_chunks())

    out = [c async for c in ProviderManager().stream(MESSAGES, tier=ModelTier.STRATEGIST)]

    assert out == ["ok"]
    assert _tier_called(litellm_mock) == ModelTier.SPECIALIST
