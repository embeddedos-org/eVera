"""translate_text must accept the language codes its own description lists."""

from __future__ import annotations

import sys
import types

import pytest

from vera.brain.agents.translation_agent import TranslateTool


@pytest.fixture(autouse=True)
def fake_translator(monkeypatch):
    class GoogleTranslator:
        # The real class rejects "zh" and "he" in its constructor.
        codes = {"auto", "en", "es", "ko", "iw", "zh-CN", "zh-TW"}

        def __init__(self, source: str, target: str) -> None:
            for code in (source, target):
                if code not in self.codes:
                    raise ValueError(f"{code} --> No support for the provided language.")
            self.pair = f"{source}>{target}"

        def translate(self, text: str) -> str:
            return self.pair

    monkeypatch.setitem(sys.modules, "deep_translator", types.SimpleNamespace(GoogleTranslator=GoogleTranslator))


@pytest.mark.parametrize(
    "source, target, used",
    [
        ("auto", "zh", "auto>zh-CN"),
        ("zh", "en", "zh-CN>en"),
        ("en", "he", "en>iw"),
        # Unchanged.
        ("auto", "zh-TW", "auto>zh-TW"),
        ("en", "ko", "en>ko"),
    ],
)
async def test_language_codes(source, target, used):
    result = await TranslateTool().execute(text="hello", source=source, target=target)
    assert result["status"] == "success"
    assert result["translated"] == used
    assert result["target"] == target


async def test_unknown_code_is_still_an_error():
    assert (await TranslateTool().execute(text="hello", target="xx"))["status"] == "error"
