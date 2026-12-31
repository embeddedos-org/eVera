"""Speech recognition listens in the language the web page opens in."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parents[2] / "vera" / "static"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

# Runs the page's language detection, listener.js and app.js with a stand-in page
# and speech recognizer, and prints the languages the recognizer was started in.
HARNESS = """
const fs = require("fs");
const vm = require("vm");
const [folder, browser, saved] = process.argv.slice(2);
const read = (name) => fs.readFileSync(`${folder}/${name}`, "utf8");
const anything = new Proxy(function () {}, {
  get: (_, name) => {
    if (name === Symbol.toPrimitive) return () => "";
    if (name === Symbol.iterator) return [][Symbol.iterator].bind([]);
    return name === "length" ? 0 : anything;
  },
  set: () => true,
  apply: () => anything,
  construct: () => anything,
});
const started = [];
const never = () => new Promise(() => {});
const page = {
  console, URL, URLSearchParams,
  document: anything, location: anything, WebSocket: anything, EventSource: anything,
  addEventListener() {}, setTimeout() {}, setInterval() {}, clearTimeout() {}, clearInterval() {},
  requestAnimationFrame() {}, fetch: never,
  localStorage: { getItem: (key) => (key === "vera_lang" && saved ? saved : null), setItem() {} },
  navigator: { language: browser, mediaDevices: { getUserMedia: never } },
  SpeechRecognition: class { start() { started.push(this.lang); } stop() {} },
};
page.window = page;
vm.createContext(page);
const inline = read("index.html").split("<script>").map((part) => part.split("</script>")[0]);
const detection = inline.find((script) => script.includes("window.VERA_LANG ="));
for (const script of [detection, read("listener.js"), read("app.js")]) vm.runInContext(script, page);
console.log(JSON.stringify(started));
"""


@pytest.mark.parametrize(
    ("browser", "saved", "expected"),
    [
        ("en-US", "es", "es-ES"),  # picked earlier, then the page was reloaded
        ("fr-FR", "ja", "ja-JP"),
        ("es-ES", "en", "en-US"),
        ("fr-FR", "", "fr-FR"),  # first visit
        ("de", "", "de-DE"),
        ("en-GB", "", "en-US"),
        ("sv-SE", "", "en-US"),  # not one of the page's languages
    ],
)
def test_recognizer_starts_in_the_language_of_the_page(tmp_path, browser, saved, expected):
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
    assert json.loads(result.stdout) == [expected]
