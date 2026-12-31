"""Token usage must include the calls agents make (vera/providers/manager.py)."""

from __future__ import annotations

from types import SimpleNamespace

from vera.brain.agents.companion import CompanionAgent
from vera.providers import manager as manager_module
from vera.providers.manager import ProviderManager


async def test_agent_calls_show_up_in_the_brains_usage(monkeypatch):
    async def acompletion(**kwargs):
        message = SimpleNamespace(content="Hi!", tool_calls=None)
        usage = SimpleNamespace(prompt_tokens=100, completion_tokens=20, total_tokens=120)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)

    monkeypatch.setattr(manager_module.litellm, "acompletion", acompletion)
    brain_manager = ProviderManager()

    def totals() -> tuple[int, int, int]:
        usage = brain_manager.get_usage().values()
        return (
            sum(u.call_count for u in usage),
            sum(u.prompt_tokens for u in usage),
            sum(u.completion_tokens for u in usage),
        )

    before = totals()
    state = await CompanionAgent().run({"transcript": "hello"})

    assert state["agent_response"] == "Hi!"
    assert tuple(b - a for a, b in zip(before, totals())) == (1, 100, 20)
