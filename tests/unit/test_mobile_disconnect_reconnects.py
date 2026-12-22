"""disconnect() must end the connection for good, and updateConfig() must replace it."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NODE = shutil.which("node")


def _node_strips_types():
    if NODE is None:
        return False
    check = "process.exit(typeof require('module').stripTypeScriptTypes === 'function' ? 0 : 1)"
    return subprocess.run([NODE, "-e", check], capture_output=True, timeout=60).returncode == 0


pytestmark = pytest.mark.skipif(not _node_strips_types(), reason="needs node with module.stripTypeScriptTypes")

# Loads one TypeScript module with its imports replaced by stubs. Constructor
# parameter properties are expanded by hand: node only strips type annotations.
LOAD_TS = r"""
const fs = require("fs");
function loadTs(file, mocks) {
  let src = fs.readFileSync(ROOT + "/" + file, "utf8");
  const names = [...src.matchAll(/^export (?:default )?(?:async )?(?:class|function|const) (\w+)/gm)].map((m) => m[1]);
  src = src
    .replace(/^import \* as (\w+) from ["']([^"']+)["'];/gm, 'const $1 = require("$2");')
    .replace(/^import \{([^}]+)\} from ["']([^"']+)["'];/gm, 'const {$1} = require("$2");')
    .replace(/^import (\w+) from ["']([^"']+)["'];/gm, 'const $1 = require("$2");')
    .replace(/^export (default )?/gm, "")
    .replace(/constructor\(([^)]*)\)\s*\{(\s*super\([^;]*\);)?/g, (_all, params, sup) => {
      const props = [...params.matchAll(/(?:public|private) (?:readonly )?(\w+)/g)].map((m) => m[1]);
      const plain = params.replace(/(?:public|private) (?:readonly )?/g, "").replace(/readonly /g, "");
      return `constructor(${plain}) {${sup || ""}` + props.map((p) => `this.${p} = ${p};`).join("");
    });
  const js = require("module").stripTypeScriptTypes(src);
  const exports = {};
  new Function("require", "exports", js + "\n" + names.map((n) => `exports.${n} = ${n};`).join("\n"))(
    (name) => mocks[name] || {}, exports);
  return exports;
}
"""


def run_node(tmp_path, script, **data):
    """Run a script in node with DATA and ROOT defined; return the JSON it prints."""
    path = tmp_path / "case.cjs"
    header = f"const DATA = {json.dumps(data)};\nconst ROOT = {json.dumps(ROOT.as_posix())};\n"
    path.write_text(header + LOAD_TS + script, encoding="utf-8")
    result = subprocess.run([NODE, str(path)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)

SCRIPT = """
let clock = 0, timers = [], nextId = 1;
const sockets = [];
console.warn = () => {};
const print = console.log;
console.log = () => {};
globalThis.setTimeout = (fn, ms) => { timers.push({ id: nextId, at: clock + ms, fn }); return nextId++; };
globalThis.clearTimeout = (id) => { timers = timers.filter((t) => t.id !== id); };
let intervals = [];
globalThis.setInterval = (fn) => { intervals.push(nextId); return nextId++; };
globalThis.clearInterval = (id) => { intervals = intervals.filter((i) => i !== id); };
globalThis.WebSocket = class {
  static OPEN = 1;
  constructor(url) { this.url = url; this.readyState = 0; sockets.push(this);
    setTimeout(() => { if (this.readyState === 0) { this.readyState = 1; this.onopen && this.onopen(); } }, 10); }
  close(code) { this.readyState = 2;
    setTimeout(() => { this.readyState = 3; this.onclose && this.onclose({ code, reason: "" }); }, 50); }
};
function advance(ms) {
  const end = clock + ms;
  for (;;) {
    const due = timers.filter((t) => t.at <= end).sort((a, b) => a.at - b.at)[0];
    if (!due) break;
    timers = timers.filter((t) => t !== due); clock = due.at; due.fn();
  }
  clock = end;
}
const { VeraWebSocket } = loadTs("mobile/src/services/api.ts", {});
const client = new VeraWebSocket({ host: "old", port: 8000 });
const reported = [];
client.onConnection = (c) => reported.push(c);
client.connect();
advance(100);
if (DATA.action === "disconnect") client.disconnect(); else client.updateConfig({ host: "new", port: 8000 });
advance(120000);
print(JSON.stringify({ opened: sockets.map((s) => new URL(s.url).hostname), reported, pings: intervals.length }));
"""


def test_disconnect_does_not_reconnect(tmp_path):
    assert run_node(tmp_path, SCRIPT, action="disconnect") == {"opened": ["old"], "reported": [True, False], "pings": 0}


def test_update_config_moves_to_the_new_server_once(tmp_path):
    assert run_node(tmp_path, SCRIPT, action="update") == {
        "opened": ["old", "new"],
        "reported": [True, False, True],
        "pings": 1,
    }
