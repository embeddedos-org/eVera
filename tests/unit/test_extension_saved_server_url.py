"""The extension must use the saved server URL every time its worker starts.

Chrome fires onInstalled only on install and update. After a browser restart,
or after the idle worker was stopped, background.js runs again without it.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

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
const listeners = {}, sockets = [], fetched = [];
const event = (name) => ({ addListener: (fn) => { listeners[name] = fn; } });
class WebSocket { constructor(url) { sockets.push(url); this.readyState = 0; } }
Object.assign(WebSocket, { CONNECTING: 0, OPEN: 1, CLOSING: 2, CLOSED: 3 });
const chrome = {
  runtime: { onInstalled: event("installed"), onMessage: event("message") },
  contextMenus: { create() {}, onClicked: event("menu") },
  storage: { sync: { get: async (_k, cb) => (cb ? setImmediate(cb, DATA.saved) : DATA.saved) } },
  action: { setBadgeBackgroundColor() {}, setBadgeText() {} },
  sidePanel: { setPanelBehavior: async () => {} },
  tabs: { sendMessage() {} },
};
vm.runInNewContext(fs.readFileSync(ROOT + "/extension/background.js", "utf8"), {
  chrome, WebSocket, console: { log() {}, error() {} }, setInterval() {}, setTimeout() {}, clearTimeout() {},
  fetch: async (url) => { fetched.push(url); return { ok: true, json: async () => ({ result: "x" }) }; },
});
(async () => {
  if (DATA.installed) listeners.installed();
  // The event that woke the worker arrives before storage has answered.
  const status = new Promise((r) => listeners.message({ type: "get-status" }, {}, r));
  await listeners.menu({ menuItemId: "vera-explain", selectionText: "text" }, { id: 1 });
  console.log(JSON.stringify({ sockets, fetched, statusUrl: (await status).serverUrl }));
})();
"""

SAVED = "http://localhost:8000"


@pytest.mark.parametrize("installed", [False, True])
def test_saved_server_is_used_on_every_worker_start(tmp_path, installed):
    assert run_node(tmp_path, SCRIPT, saved={"serverUrl": SAVED}, installed=installed) == {
        "sockets": ["ws://localhost:8000/ws"],
        "fetched": [f"{SAVED}/extension/explain"],
        "statusUrl": SAVED,
    }


def test_default_server_is_used_when_none_is_saved(tmp_path):
    out = run_node(tmp_path, SCRIPT, saved={}, installed=False)
    assert out["sockets"] == ["wss://evera-api.embeddedos.org/ws"]
