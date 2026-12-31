"""find_papers must not report an unread response as "no papers".

It requested ``http://export.arxiv.org``, which redirects to https.  httpx does
not follow redirects by default, so the empty 301 body was parsed and every
search returned success with 0 papers.  ``httpx.MockTransport`` answers here;
no request leaves the machine.
"""

from __future__ import annotations

import httpx
import pytest

from vera.brain.agents.researcher import FindPapersTool

FEED = """<feed><entry>
<id>http://arxiv.org/abs/1706.03762v7</id>
<title>Attention Is All You Need</title>
<summary>The dominant sequence transduction models.</summary>
<author><name>Ashish Vaswani</name></author>
</entry></feed>"""


@pytest.fixture
def arxiv(monkeypatch):
    real_client = httpx.AsyncClient

    def install(https_response):
        def handler(request):
            if request.url.scheme == "http":
                return httpx.Response(301, headers={"Location": str(request.url.copy_with(scheme="https"))})
            return https_response

        def client(**kwargs):
            return real_client(transport=httpx.MockTransport(handler), **kwargs)

        monkeypatch.setattr(httpx, "AsyncClient", client)

    return install


async def test_papers_are_found(arxiv):
    arxiv(httpx.Response(200, text=FEED))

    result = await FindPapersTool().execute(topic="attention", max_results=1)

    assert result["status"] == "success"
    assert [p["title"] for p in result["papers"]] == ["Attention Is All You Need"]


@pytest.mark.parametrize("status", [429, 503])
async def test_http_error_is_not_reported_as_no_papers(arxiv, status):
    arxiv(httpx.Response(status, text="Rate exceeded."))

    result = await FindPapersTool().execute(topic="attention")

    assert result["status"] == "error"
    assert str(status) in result["message"]


async def test_no_matches_is_still_a_success(arxiv):
    arxiv(httpx.Response(200, text="<feed></feed>"))

    result = await FindPapersTool().execute(topic="zzzz")

    assert (result["status"], result["count"]) == ("success", 0)
