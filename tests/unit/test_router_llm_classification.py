"""The LLM classification tiers must reach the model (vera/brain/router.py)."""

from __future__ import annotations

from types import SimpleNamespace

from vera.brain.router import TierRouter


class FakeProvider:
    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.prompts: list[str] = []

    async def complete(self, messages, **kwargs):
        self.prompts.append(messages[0]["content"])
        return SimpleNamespace(content=self.reply)


async def test_llm_decision_is_used():
    provider = FakeProvider('{"intent": "weather", "agent": "travel", "confidence": 0.9}')
    decision = await TierRouter(provider).classify("Will it rain in Oslo this weekend?")

    assert (decision.agent_name, decision.intent, decision.confidence) == ("travel", "weather", 0.9)
    assert len(provider.prompts) == 1


async def test_prompt_has_the_message_and_an_intact_json_example():
    provider = FakeProvider('{"intent": "chat", "agent": "companion", "confidence": 0.8}')
    await TierRouter(provider).classify("format {this} as {0}")

    prompt = provider.prompts[0]
    assert prompt.endswith("User message: format {this} as {0}")
    assert '{"intent": "<intent>", "agent": "<agent_name>", "confidence": <0.0-1.0>}' in prompt
