"""Restarting the backend must leave exactly one backend, tracked by the app."""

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
    path.write_text(header + MAIN + script, encoding="utf-8")
    result = subprocess.run([NODE, str(path)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


# Loads electron/main.js with Electron, the backend process, HTTP and time stubbed.
MAIN = """
const { EventEmitter } = require("events");
let clock = 0, timers = [];
Date.now = () => clock;
globalThis.setTimeout = (fn, ms) => { timers.push({ at: clock + ms, fn }); };
const turn = () => new Promise((r) => setImmediate(r));
async function advance(ms) {
  const end = clock + ms;
  for (;;) {
    await turn();
    const due = timers.filter((t) => t.at <= end).sort((a, b) => a.at - b.at)[0];
    if (!due) break;
    timers = timers.filter((t) => t !== due); clock = due.at; due.fn();
  }
  clock = end;
}
const print = console.log;
console.log = console.error = console.warn = () => {};

const windows = [], ipc = {}, backends = [];
const app = Object.assign(new EventEmitter(), {
  isPackaged: false, requestSingleInstanceLock: () => true, quit() {}, getPath: () => "", getVersion: () => "",
  setLoginItemSettings() {},
});
class BrowserWindow extends EventEmitter {
  constructor(options) { super(); this.options = options; this.webContents = { setWindowOpenHandler() {} }; windows.push(this); }
  loadURL(url) { this.url = url; }
  show() {} focus() {} hide() {} close() {} setAlwaysOnTop() {}
}
class Tray { setToolTip() {} setContextMenu() {} on() {} }
const electron = {
  app, BrowserWindow, Tray, Menu: { buildFromTemplate: (t) => t }, globalShortcut: { register: () => true },
  Notification: class {}, nativeImage: { createFromPath: () => ({}) }, shell: {}, dialog: { showErrorBox() {} },
  ipcMain: { on() {}, handle: (name, fn) => { ipc[name] = fn; } },
};
// Like a real ChildProcess: kill() sets `killed` when the signal was sent,
// exitCode and signalCode are set when the process has ended.
function spawn() {
  const proc = Object.assign(new EventEmitter(), {
    pid: 100 + backends.length, stdout: new EventEmitter(), stderr: new EventEmitter(),
    killed: false, exitCode: null, signalCode: null, signals: [],
    kill(signal) { this.signals.push(signal); this.killed = true; return true; },
    end(code, signal) { this.exitCode = code; this.signalCode = signal; this.emit("exit", code, signal); },
  });
  backends.push(proc);
  return proc;
}
const http = { get: (url, onResponse) => { onResponse({ statusCode: 200 }); return { on() {}, setTimeout() {} }; } };
const load = require("module")._load;
require("module")._load = (name, ...rest) => {
  if (name === "electron-store") throw new Error("not installed");
  return { electron, http, child_process: { spawn } }[name] || load(name, ...rest);
};
Object.defineProperty(process, "platform", { value: "linux" });
const start = () => { require(ROOT + "/electron/main.js"); app.emit("ready"); };
"""

SCRIPT = """
(async () => {
  start();
  await advance(0);
  ipc["restart-backend"]();
  await advance(DATA.exitsAfter);
  backends[0].end(null, "SIGTERM");
  await advance(20000);
  print(JSON.stringify({ started: backends.length, tracked: ipc["get-backend-status"]().pid }));
})();
"""

CRASH = """
(async () => {
  start();
  await advance(0);
  backends[0].end(1, null);
  await advance(20000);
  print(JSON.stringify({ started: backends.length, tracked: ipc["get-backend-status"]().pid }));
})();
"""


@pytest.mark.parametrize("exits_after", [500, 3000], ids=["before the new one starts", "after the new one started"])
def test_restart_starts_one_backend(tmp_path, exits_after):
    out = run_node(tmp_path, SCRIPT, exitsAfter=exits_after)
    assert out == {"started": 2, "tracked": 101}


def test_crashed_backend_is_still_restarted(tmp_path):
    assert run_node(tmp_path, CRASH) == {"started": 2, "tracked": 101}
