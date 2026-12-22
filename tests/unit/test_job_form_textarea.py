"""fill_application fills textareas, not only inputs.

The selectors are built by a script that runs in the page, so the test runs
that script in Node against stand-in elements.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest

from vera.brain.agents import browser, job_hunter
from vera.brain.agents.job_hunter import FillApplicationTool

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="needs Node.js to run the page script")


class _Page:
    """A page with the given elements; fill() works only if tag and name match."""

    def __init__(self, elements):
        self.elements = elements
        self.filled = {}

    async def goto(self, url, **kwargs):
        pass

    async def wait_for_timeout(self, ms):
        pass

    async def eval_on_selector_all(self, selector, script):
        program = f"console.log(JSON.stringify(({script})({json.dumps(self.elements)})))"
        done = subprocess.run([NODE, "-e", program], capture_output=True, text=True, check=True)
        return json.loads(done.stdout)

    async def fill(self, selector, value, timeout=None):
        tag, name = re.fullmatch(r'(\w+)\[name="([^"]+)"\]', selector).groups()
        if not any(el["tagName"].lower() == tag and el["name"] == name for el in self.elements):
            raise TimeoutError(f"no element matches {selector}")
        self.filled[name] = value


@pytest.fixture
def fill(tmp_path, monkeypatch):
    monkeypatch.setattr(job_hunter, "DATA_DIR", tmp_path)
    monkeypatch.setattr(job_hunter, "PROFILE_PATH", tmp_path / "profile.json")
    job_hunter._save_profile({"personal": {"email": "ada@example.com"}})

    async def run(tag, name):
        page = _Page([{"tagName": tag, "name": name, "offsetParent": {}}])

        async def get_page():
            return page

        async def save_cookies():
            pass

        monkeypatch.setattr(browser, "_get_page", get_page)
        monkeypatch.setattr(browser, "_save_cookies", save_cookies)
        result = await FillApplicationTool().execute(url="https://jobs.example.com/1", cover_letter="Dear team")
        assert result["status"] == "success", result
        return page.filled, result["fields_filled"]

    return run


async def test_cover_letter_textarea_is_filled(fill):
    assert await fill("TEXTAREA", "Cover_Letter") == ({"Cover_Letter": "Dear team"}, 1)


async def test_named_input_is_filled(fill):
    assert await fill("INPUT", "Email") == ({"Email": "ada@example.com"}, 1)
