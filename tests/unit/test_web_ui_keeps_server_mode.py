"""Opening the web UI must not change the server's operating mode."""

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
    path.write_text(header + DOM + APP + script, encoding="utf-8")
    result = subprocess.run([NODE, str(path)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


# A minimal DOM: elements remember their children, classes and handlers.
DOM = """
const fs = require("fs"), vm = require("vm");
class Element {
  constructor(tag) {
    Object.assign(this, { tagName: (tag || "div").toUpperCase(), style: {}, dataset: {}, attributes: {}, children: [],
                          handlers: {}, parts: {}, textContent: "", innerHTML: "", value: "", className: "" });
    const names = this.names = new Set();
    this.classList = {
      add: (...n) => n.forEach((x) => names.add(x)), remove: (...n) => n.forEach((x) => names.delete(x)),
      contains: (n) => names.has(n),
      toggle: (n, on = !names.has(n)) => { on ? names.add(n) : names.delete(n); return on; } };
  }
  get textContent() { return this.text; }
  set textContent(v) { this.text = String(v); this.innerHTML = this.text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  addEventListener(type, fn) { (this.handlers[type] = this.handlers[type] || []).push(fn); }
  removeEventListener() {}
  fire(type, event) { (this.handlers[type] || []).forEach((fn) => fn(event || { target: this })); }
  appendChild(child) { this.children.push(child); child.parentNode = this; return child; }
  insertBefore(child) { return this.appendChild(child); }
  insertAdjacentHTML() {}
  removeChild(child) { this.children = this.children.filter((c) => c !== child); return child; }
  remove() { if (this.parentNode) this.parentNode.removeChild(this); }
  setAttribute(k, v) { this.attributes[k] = v; }
  getAttribute(k) { return k in this.attributes ? this.attributes[k] : null; }
  contains(child) { return this.children.includes(child); }
  get firstChild() { return this.children[0]; }
  get lastChild() { return this.children[this.children.length - 1]; }
  get options() { return this.children; }
  querySelector(s) { if (!this.parts[s]) (this.parts[s] = new Element()).parentNode = this; return this.parts[s]; }
  querySelectorAll() { return []; }
  closest() { return null; }
  scrollIntoView() {}
  getBoundingClientRect() { return { left: 0, top: 0, width: 400, height: 400 }; }
  getContext() { return new Proxy({}, { get: () => () => ({ addColorStop() {}, width: 1 }), set: () => true }); }
}
const byId = {};
const document = Object.assign(new Element("document"), {
  readyState: "complete", hidden: false, body: new Element("body"), documentElement: new Element("html"),
  getElementById: (id) => { if (!byId[id]) document.body.appendChild(byId[id] = new Element()); return byId[id]; },
  createElement: (tag) => new Element(tag),
});
const storage = {};
const localStorage = { getItem: (k) => (k in storage ? storage[k] : null), setItem: (k, v) => { storage[k] = String(v); } };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const quiet = { log() {}, info() {}, debug() {}, warn() {}, error() {} };
const page = { document, localStorage, console: quiet, setTimeout, clearTimeout, setInterval() { return 1; }, clearInterval() {},
  requestAnimationFrame() { return 1; }, cancelAnimationFrame() {}, addEventListener() {}, innerWidth: 1200, innerHeight: 800,
  location: { protocol: "http:", host: "localhost:8000" }, navigator: { language: "en-US" },
  fetch: async () => ({ ok: true, status: 200, json: async () => ({}) }), URL, Blob };
page.window = page;
vm.createContext(page);
const load = (name) => vm.runInContext(fs.readFileSync(ROOT + "/vera/static/" + name, "utf8"), page);
"""

# What app.js needs besides the DOM.
APP = """
const sockets = [];
page.WebSocket = class {
  constructor(url) { this.url = url; this.readyState = 1; this.sent = []; sockets.push(this); }
  send(data) { this.sent.push(data); }
  close() { this.readyState = 3; }
};
page.WebSocket.OPEN = 1;
page.EventSource = class {};
"""

SCRIPT = """
let serverMode = DATA.serverMode;
if (DATA.saved) storage.vera_operating_mode = DATA.saved;
page.fetch = async (url, init = {}) => {
  if (url === "/mode" && init.method === "POST") serverMode = JSON.parse(init.body).mode;
  return { ok: true, status: 200, json: async () => (url === "/mode" ? { mode: serverMode } : {}) };
};
const buttons = ["local", "lan", "www"].map((mode) => Object.assign(new Element("button"), { dataset: { mode } }));
document.getElementById("operatingModeSelector").querySelectorAll = () => buttons;
(async () => {
  load("app.js");
  await wait(20);
  if (DATA.click) { buttons.find((b) => b.dataset.mode === DATA.click).fire("click"); await wait(20); }
  console.log(JSON.stringify({ serverMode, shown: buttons.filter((b) => b.classList.contains("active")).map((b) => b.dataset.mode) }));
  process.exit();
})();
"""


@pytest.mark.parametrize("server_mode", ["local", "www"])
@pytest.mark.parametrize("saved", [None, "lan"])
def test_opening_the_page_keeps_and_shows_the_server_mode(tmp_path, server_mode, saved):
    out = run_node(tmp_path, SCRIPT, serverMode=server_mode, saved=saved, click=None)
    assert out == {"serverMode": server_mode, "shown": [server_mode]}


def test_clicking_a_mode_changes_it(tmp_path):
    out = run_node(tmp_path, SCRIPT, serverMode="local", saved=None, click="www")
    assert out == {"serverMode": "www", "shown": ["www"]}
