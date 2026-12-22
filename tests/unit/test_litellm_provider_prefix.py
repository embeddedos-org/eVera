"""Every registry model must be routable by LiteLLM (vera/providers/manager.py)."""

from __future__ import annotations

from types import SimpleNamespace

import litellm
import pytest

from vera.providers import manager as manager_module
from vera.providers.manager import ProviderManager
from vera.providers.models import ALL_MODELS, ModelTier

# LiteLLM's name for each of our providers, where it differs
EXPECTED = {"together": "together_ai", "lmstudio": "openai", "jan": "openai", "llamacpp": "openai"}


@pytest.fixture
def sent(monkeypatch):
    """Capture the kwargs of each LiteLLM call instead of making it."""
    calls: list[dict] = []

    async def acompletion(**kwargs):
        calls.append(kwargs)
        if kwargs.get("stream"):

            async def chunks():
                yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="ok"))])

            return chunks()
        message = SimpleNamespace(content="ok", tool_calls=None)
        usage = SimpleNamespace(prompt_tokens=1, completion_tokens=1, total_tokens=2)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)

    monkeypatch.setattr(ProviderManager, "_configure_providers", lambda self: None)
    monkeypatch.setattr(manager_module.litellm, "acompletion", acompletion)
    return calls


@pytest.mark.parametrize("provider", sorted({m.provider for m in ALL_MODELS}))
async def test_litellm_resolves_every_model_to_our_provider(sent, provider):
    manager = ProviderManager()
    for config in [m for m in ALL_MODELS if m.provider == provider]:
        result = await manager.complete([], config.tier, model_override=config.id)
        async for _ in manager.stream([], config.tier, model_override=config.id):
            pass
        assert result.model == config.id  # callers and metrics keep the registry id

        for call in sent[-2:]:
            _, resolved, *_ = litellm.get_llm_provider(call["model"], api_base=call.get("api_base"))
            assert resolved == EXPECTED.get(provider, provider), config.id


@pytest.mark.parametrize(
    ("model_id", "name"),
    [
        ("pplx/sonar", "perplexity/sonar"),
        ("deepseek-chat", "deepseek/deepseek-chat"),
        ("lmstudio/auto", "openai/auto"),
        ("ollama/qwen3:8b", "ollama/qwen3:8b"),
        ("custom/model", "custom/model"),  # not in the registry: passed through
    ],
)
async def test_model_name_sent(sent, model_id, name):
    await ProviderManager().complete([], ModelTier.EXECUTOR, model_override=model_id)
    assert sent[0]["model"] == name
