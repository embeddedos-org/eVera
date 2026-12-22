"""The selection toolbar's actions must be sent from an origin the server allows."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from unittest.mock import MagicMock

import pytest

ROOT = Path(__file__).resolve().parents[2]
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")


def run_node(tmp_path, script, **data):
    """Run a script in node with DATA and ROOT defined; return the JSON it prints."""
    path = tmp_path / "case.cjs"
    header = f"const DATA = {json.dumps(data)};\nconst ROOT = {json.dumps(ROOT.as_posix())};\n"
    path.write_text(header + script, encoding="utf-8")
    result = subprocess.run([NODE, str(path)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)

SCRIPT = """
const fs = require("fs"), vm = require("vm");
const silent = { log() {}, error() {} };
const requests = [];
// Records who sent each request: a content script's requests have the page's origin.
const fetchAs = (origin) => async (url, init) => {
  requests.push({ origin, path: new URL(url).pathname, body: JSON.parse(init.body) });
  return new Response(JSON.stringify(DATA.reply), { status: DATA.status });
};
const event = (add) => ({ addListener: add || (() => {}) });

let toBackground;
const backgroundChrome = {
  runtime: { onInstalled: event(), onMessage: event((fn) => { toBackground = fn; }) },
  contextMenus: { create() {}, onClicked: event() },
  storage: { sync: { get: (_k, cb) => (cb ? cb({ serverUrl: "http://localhost:8000" })
                                         : Promise.resolve({ serverUrl: "http://localhost:8000" })) } },
  action: { setBadgeBackgroundColor() {}, setBadgeText() {} },
  sidePanel: { setPanelBehavior: async () => {} },
};
class WebSocket {}
vm.runInNewContext(fs.readFileSync(ROOT + "/extension/background.js", "utf8"), {
  chrome: backgroundChrome, WebSocket, console: silent, setInterval() {}, setTimeout() {}, clearTimeout() {},
  fetch: fetchAs("extension"),
});

const made = [], on = {};
const element = () => {
  const el = { style: {}, dataset: {}, handlers: {}, classList: { add() {}, remove() {} }, remove() {},
    addEventListener(t, fn) { this.handlers[t] = fn; }, querySelector: () => element(),
    getBoundingClientRect: () => ({ width: 1, height: 1 }),
    set textContent(v) { this.innerHTML = v; } };
  made.push(el);
  return el;
};
const range = { getBoundingClientRect: () => ({ left: 0, top: 0, bottom: 0 }) };
const window = { innerWidth: 900, innerHeight: 900, scrollX: 0, scrollY: 0,
  getSelection: () => ({ toString: () => "selected text", rangeCount: 1, getRangeAt: () => range }) };
const contentChrome = { storage: { sync: { get: (_k, cb) => cb({}) }, onChanged: event() }, runtime: { onMessage: event(),
  sendMessage: (m, cb) => {
    const reply = new Promise((resolve) => toBackground(m, {}, resolve));
    return cb ? void reply.then(cb) : reply;
  } } };
vm.runInNewContext(fs.readFileSync(ROOT + "/extension/content.js", "utf8"), {
  chrome: contentChrome, window, console: silent, navigator: {}, setTimeout() {}, fetch: fetchAs("page"),
  document: { createElement: element, body: { appendChild() {} }, addEventListener: (t, fn) => { on[t] = fn; } },
});

(async () => {
  on.mouseup({ target: { closest: () => null } });
  const toolbar = made.find((el) => el.id === "vera-toolbar");
  toolbar.handlers.click({ target: { closest: () => ({ dataset: { action: "summarize" } }) } });
  await new Promise((r) => setTimeout(r, 50));
  const shown = made.find((el) => el.id === "vera-result-tooltip").innerHTML;
  console.log(JSON.stringify({ requests, shown }));
})();
"""


def test_toolbar_action_comes_from_the_extension_origin(tmp_path):
    out = run_node(tmp_path, SCRIPT, status=200, reply={"result": "a summary"})
    assert out["requests"] == [
        {"origin": "extension", "path": "/extension/summarize", "body": {"text": "selected text"}}
    ]
    assert "a summary" in out["shown"]


def test_server_error_is_reported(tmp_path):
    out = run_node(tmp_path, SCRIPT, status=401, reply={"detail": "Authentication required for this zone"})
    assert "eVera server returned 401" in out["shown"]
    assert "undefined" not in out["shown"]


@pytest.mark.parametrize(("origin", "allowed"), [("https://example.com", False), ("chrome-extension://abc", True)])
def test_server_accepts_the_extension_but_not_the_page(origin, allowed):
    from fastapi.testclient import TestClient

    from vera.app import create_app

    headers = {
        "Origin": origin,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    }
    reply = TestClient(create_app(MagicMock())).options("/extension/summarize", headers=headers)
    assert (reply.status_code == 200) is allowed
