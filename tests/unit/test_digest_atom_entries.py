"""The digest must read Atom and RSS 1.0 entries, whose tags carry attributes."""

from __future__ import annotations

import httpx

from vera.brain.agents.digest import GenerateDigestTool


def _serve(monkeypatch, handler) -> None:
    """Answer every httpx.AsyncClient request with handler, without a network."""
    real_client = httpx.AsyncClient

    def client(**kwargs):
        return real_client(transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)


async def _items(monkeypatch, feed: str) -> list[dict]:
    _serve(monkeypatch, lambda request: httpx.Response(200, text=feed))
    return await GenerateDigestTool()._fetch_rss("https://example.com/feed", "Blog", "tech", 5)


async def test_atom_entry_with_typed_title_and_several_links(monkeypatch):
    feed = """<feed xmlns="http://www.w3.org/2005/Atom"><title>Blog</title><entry>
    <title type="html">Release 2.0</title><summary type="html">What is new</summary>
    <link rel="replies" type="text/html" href="https://example.com/r2#comments"/>
    <link rel="alternate" type="text/html" href="https://example.com/r2"/>
    </entry></feed>"""
    (item,) = await _items(monkeypatch, feed)
    assert item["title"] == "Release 2.0"
    assert item["snippet"] == "What is new"
    assert item["url"] == "https://example.com/r2"


async def test_rss_1_items(monkeypatch):
    feed = """<rdf:RDF><channel><items><rdf:Seq/></items></channel>
    <item rdf:about="https://example.com/a"><title>First</title><link>https://example.com/a</link></item>
    <item rdf:about="https://example.com/b"><title>Second</title><link>https://example.com/b</link></item>
    </rdf:RDF>"""
    items = await _items(monkeypatch, feed)
    assert [(i["title"], i["url"]) for i in items] == [
        ("First", "https://example.com/a"),
        ("Second", "https://example.com/b"),
    ]


async def test_plain_rss_2_unchanged(monkeypatch):
    feed = """<rss><channel><item><title><![CDATA[Hello]]></title><link>https://example.com/h</link>
    <description>Body</description></item></channel></rss>"""
    (item,) = await _items(monkeypatch, feed)
    assert (item["title"], item["url"], item["snippet"]) == ("Hello", "https://example.com/h", "Body")


async def test_atom_link_without_rel_unchanged(monkeypatch):
    feed = '<feed><entry><title>One</title><link href="https://example.com/1"/></entry></feed>'
    (item,) = await _items(monkeypatch, feed)
    assert (item["title"], item["url"]) == ("One", "https://example.com/1")
