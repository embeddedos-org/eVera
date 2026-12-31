"""The MyMemory fallback must send the whole text and must not pass errors off as translations."""

from __future__ import annotations

import sys

import httpx
import pytest

from vera.brain.agents.translation_agent import TranslateTool


@pytest.fixture(autouse=True)
def service(monkeypatch):
    """Stand-in for MyMemory: errors have HTTP 200 and a "responseStatus" in the body."""

    def handler(request: httpx.Request) -> httpx.Response:
        text = request.url.params["q"]
        source, _, target = request.url.params.get("langpair", "").partition("|")
        if source == "auto":
            status, answer = "403", "'AUTO' IS AN INVALID SOURCE LANGUAGE"
        elif len(text) > 500:
            status, answer = "403", "QUERY LENGTH LIMIT EXCEEDED"
        else:
            status, answer = 200, f"{source}>{target}: {text}"
        return httpx.Response(200, json={"responseStatus": status, "responseData": {"translatedText": answer}})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(httpx, "AsyncClient", lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setitem(sys.modules, "deep_translator", None)  # not installed


async def test_auto_source_is_detected():
    result = await TranslateTool().execute(text="hello", source="auto", target="es")
    assert result == {"status": "success", "translated": "Autodetect>es: hello"}


@pytest.mark.parametrize("text", ["Tom & Jerry", "Issue #5 is fixed", "50% + 1 = ?"])
async def test_special_characters_are_kept(text):
    result = await TranslateTool().execute(text=text, source="en", target="es")
    assert result == {"status": "success", "translated": f"en>es: {text}"}


async def test_service_error_is_an_error():
    result = await TranslateTool().execute(text="x" * 501, source="en", target="es")
    assert result["status"] == "error"
    assert "QUERY LENGTH LIMIT EXCEEDED" in result["message"]


async def test_plain_request_unchanged():
    result = await TranslateTool().execute(text="hello", source="en", target="fr")
    assert result == {"status": "success", "translated": "en>fr: hello"}
