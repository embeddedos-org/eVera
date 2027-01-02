"""The web page opens in a language its selector offers.

``i18n.js`` opened the page in the browser's language whatever it was. For a
language the selector has no option for (Swedish, Greek, Hebrew, ...) the
selector was left blank, the English text was marked as that language and the
code was saved as the user's choice.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parents[2] / "vera" / "static"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

OFFERED = re.findall(
    r'<option value="([^"]+)">',
    (STATIC / "index.html").read_text(encoding="utf-8").split('id="langSelector"')[1].split("</select>")[0],
)

# Runs the page's language detection and i18n.js with a stand-in page, and prints
# what the page ends up with: the selector, <html lang/dir>, the page language,
# the saved choice and the strings asked of the server.
HARNESS = r"""
const fs = require("fs");
const vm = require("vm");
const [folder, browser, saved] = process.argv.slice(2);
const read = (name) => fs.readFileSync(`${folder}/${name}`, "utf8");
const html = read("index.html");

// The selector with the options index.html gives it; value works as in a browser:
// setting a value no option has leaves nothing selected, and value is then "".
const block = html.split('id="langSelector"')[1].split("</select>")[0];
const options = [...block.matchAll(/<option value="([^"]+)">([^<]*)<\/option>/g)].map((m) => ({ value: m[1], text: m[2] }));
const selector = {
  selectedIndex: 0,
  get value() { return this.selectedIndex < 0 ? "" : options[this.selectedIndex].value; },
  set value(v) { this.selectedIndex = options.findIndex((o) => o.value === String(v)); },
  get options() { return options; },
  addEventListener() {},
};
const store = new Map(saved ? [["vera_lang", saved]] : []);
const asked = [];
const page = {
  console: { warn() {}, log() {}, error() {} },
  document: {
    documentElement: { lang: "en", dir: "" },
    readyState: "complete",
    getElementById: (id) => (id === "langSelector" ? selector : null),
    querySelectorAll: () => [],
    addEventListener() {},
  },
  localStorage: { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)) },
  navigator: { language: browser },
  // The server answers every code; one it has no strings for gets the English ones (vera/app.py).
  fetch: async (url) => { asked.push(url); return { ok: true, json: async () => ({ lang: url.split("/").pop(), strings: { send: "Send" } }) }; },
};
page.window = page;
vm.createContext(page);
const inline = html.split("<script>").map((part) => part.split("</script>")[0]);
vm.runInContext(inline.find((script) => script.includes("window.VERA_LANG =")), page);
vm.runInContext(read("i18n.js"), page);
setTimeout(() => {
  const shown = selector.selectedIndex < 0 ? "(blank)" : options[selector.selectedIndex].text;
  console.log(JSON.stringify({
    browser, saved: saved || "", selector: shown, selector_value: selector.value,
    html_lang: page.document.documentElement.lang, html_dir: page.document.documentElement.dir,
    page_lang: page.VERA_LANG, saved_after: store.get("vera_lang") || "", strings_asked: asked,
  }));
}, 20);
"""


def _open_page(tmp_path, browser: str, saved: str = "") -> dict:
    harness = tmp_path / "harness.js"
    harness.write_text(HARNESS, encoding="utf-8")
    result = subprocess.run(
        [NODE, str(harness), str(STATIC), browser, saved],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def _in_english() -> dict:
    return {
        "selector_value": "en",
        "html_lang": "en",
        "html_dir": "ltr",
        "page_lang": "en",
        "saved_after": "en",
        "strings_asked": ["/i18n/strings/en"],
    }


def _state(page: dict) -> dict:
    return {key: page[key] for key in _in_english()}


def test_the_selector_offers_the_nineteen_languages():
    assert len(OFFERED) == 19
    assert "en" in OFFERED and "sv" not in OFFERED


@pytest.mark.parametrize("browser", ["sv-SE", "el-GR", "he-IL", "uk-UA", "id", "da-DK", "fi", "cs-CZ"])
def test_a_browser_language_without_an_option_opens_in_english(tmp_path, browser):
    page = _open_page(tmp_path, browser)
    assert page["selector"] != "(blank)"
    assert _state(page) == _in_english()


@pytest.mark.parametrize("saved", ["sv", "he", "xx"])
def test_a_saved_language_without_an_option_opens_in_english(tmp_path, saved):
    page = _open_page(tmp_path, "en-US", saved)
    assert page["selector"] != "(blank)"
    assert _state(page) == _in_english()


@pytest.mark.parametrize("code", OFFERED)
def test_a_browser_language_with_an_option_is_kept(tmp_path, code):
    page = _open_page(tmp_path, f"{code}-XX")
    assert _state(page) == {
        "selector_value": code,
        "html_lang": code,
        "html_dir": "rtl" if code == "ar" else "ltr",
        "page_lang": code,
        "saved_after": code,
        "strings_asked": [f"/i18n/strings/{code}"],
    }


@pytest.mark.parametrize(("browser", "saved"), [("sv-SE", "fr"), ("en-US", "ja"), ("he-IL", "ar")])
def test_a_saved_language_with_an_option_is_kept(tmp_path, browser, saved):
    page = _open_page(tmp_path, browser, saved)
    assert page["selector_value"] == saved
    assert page["html_lang"] == saved
    assert page["saved_after"] == saved
