"""The page must send audio in the frame size the server's voice detector accepts."""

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

VOICE = """
const recorder = { onaudioprocess: null, connect() {}, disconnect() {} };
const played = [];
page.AudioContext = class {
  createMediaStreamSource() { return { connect() {} }; }
  createScriptProcessor() { return recorder; }
  createBufferSource() { return { connect() {}, start() { played.push(this.buffer); } }; }
  async decodeAudioData(data) { return Buffer.from(data).toString(); }
  close() {}
};
page.navigator.mediaDevices = { getUserMedia: async () => ({ getTracks: () => [] }) };
async function openVoice() {
  load("app.js");
  byId.voiceMicBtn.fire("click");
  await wait(10);
  return sockets.find((s) => s.url.includes("/ws/voice"));
}
"""

SCRIPT = VOICE + """
(async () => {
  const voice = await openVoice();
  let n = 0;
  for (let i = 0; i < DATA.blocks; i++) {
    const block = Float32Array.from({ length: 512 }, () => (n++ % 1000) / 32767);
    recorder.onaudioprocess({ inputBuffer: { getChannelData: () => block } });
  }
  console.log(JSON.stringify(voice.sent.map((b) => [...new Int16Array(b)])));
  process.exit();
})();
"""


def test_audio_is_sent_in_30_ms_frames_without_losing_samples(tmp_path):
    from vera.perception.vad import VoiceActivityDetector

    vad = VoiceActivityDetector()
    frame_samples = vad._sample_rate * vad._chunk_ms // 1000

    frames = run_node(tmp_path, SCRIPT, blocks=15)

    assert [len(f) for f in frames] == [frame_samples] * (15 * 512 // frame_samples)
    assert [s for f in frames for s in f] == [i % 1000 for i in range(15 * 512)]


def test_the_detector_rejects_the_browser_block_size():
    webrtcvad = pytest.importorskip("webrtcvad")
    assert webrtcvad.valid_rate_and_frame_length(16000, 480)
    assert not webrtcvad.valid_rate_and_frame_length(16000, 512)
