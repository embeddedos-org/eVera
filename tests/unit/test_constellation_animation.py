"""The constellation view runs one animation loop, however many agent events arrive."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

# Loads agents-view.js with a stand-in page and frame queue, sends it the agent
# events, and prints how often the canvas is cleared in one browser frame.
HARNESS = """
const fs = require("fs");
const [script, eventCount] = process.argv.slice(2);
let clears = 0, frames = new Map(), nextId = 0;
globalThis.requestAnimationFrame = (cb) => { frames.set(++nextId, cb); return nextId; };
globalThis.cancelAnimationFrame = (id) => frames.delete(id);
const runFrame = () => {
  const due = frames;
  frames = new Map();
  clears = 0;
  due.forEach((cb) => cb());
  return clears;
};
const ctx = new Proxy({}, {
  get: (_, name) => (...args) => {
    if (name === "clearRect") clears++;
    if (name === "createRadialGradient") return { addColorStop() {} };
  },
  set: () => true,
});
const container = {
  innerHTML: "", children: [],
  contains(el) { return this.children.includes(el); },
  appendChild(el) { this.children.push(el); },
  getBoundingClientRect: () => ({ width: 400, height: 300 }),
};
globalThis.window = { devicePixelRatio: 1 };
globalThis.document = {
  readyState: "complete",
  getElementById: () => container,
  createElement: () => ({ style: {}, innerHTML: "", getContext: () => ctx }),
};
const view = new Function(fs.readFileSync(script, "utf8") + "; return VeraAgentsView;")();
view.handleAgentEvent({ agent: "coder", status: "working" });
view.switchView("graph");
const opened = runFrame();
for (let i = 0; i < Number(eventCount); i++) {
  view.handleAgentEvent({ agent: "coder", status: "working", progress: i / 10 });
}
const afterEvents = runFrame();
const stillRunning = runFrame();
view.switchView("cards");
console.log(JSON.stringify({ opened, afterEvents, stillRunning, afterLeaving: runFrame() }));
"""


@pytest.fixture(scope="module")
def draws(tmp_path_factory):
    harness = tmp_path_factory.mktemp("constellation") / "harness.js"
    harness.write_text(HARNESS, encoding="utf-8")
    result = subprocess.run(
        [NODE, str(harness), str(ROOT / "vera" / "static" / "agents-view.js"), "10"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_view_is_drawn_once_per_frame_after_ten_events(draws):
    assert draws["opened"] == 1
    assert draws["afterEvents"] == 1


def test_animation_keeps_running(draws):
    assert draws["stillRunning"] >= 1


def test_leaving_the_view_stops_the_animation(draws):
    assert draws["afterLeaving"] == 0
