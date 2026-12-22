"""The VS Code client must call chat routes the server has and read their format.

The responses are produced by the real FastAPI app, then replayed to the real
client through a stub fetch that answers 404 for any other path.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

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


def server_replies(chunks, fail=False):
    from fastapi.testclient import TestClient

    from vera.app import create_app

    async def stream(messages, tier=None):
        for chunk in chunks:
            yield chunk
        if fail:
            raise RuntimeError("provider down")

    brain = MagicMock()
    brain.provider_manager.stream = stream
    brain.process = AsyncMock(
        return_value=SimpleNamespace(
            response="hello", agent="companion", tier="reflex", intent="", needs_confirmation=False, mood="neutral", metadata=None
        )
    )
    client = TestClient(create_app(brain))
    body = {"transcript": "hi", "session_id": "vscode"}
    replies = {path: client.post(path, json=body) for path in ("/chat", "/chat/stream")}
    assert all(r.status_code == 200 for r in replies.values())
    return {path: r.text for path, r in replies.items()}


SCRIPT = """
globalThis.fetch = async (url, init) => {
  const body = DATA.replies[new URL(url).pathname];
  if (body === undefined) return new Response("{}", { status: 404 });
  const bytes = new TextEncoder().encode(body);
  const size = DATA.size || bytes.length;
  return new Response(new ReadableStream({
    start(c) {
      for (let i = 0; i < bytes.length; i += size) c.enqueue(bytes.slice(i, i + size));
      c.close();
    },
  }));
};
const { EveraApiClient } = loadTs("vscode-extension/src/apiClient.ts", {});
const client = new EveraApiClient("http://localhost:8000", "");
(async () => {
  const out = { tokens: [], error: null };
  try {
    if (DATA.stream) for await (const t of client.chatStream("hi")) out.tokens.push(t);
    else out.reply = await client.chat("hi");
  } catch (e) { out.error = e.message; }
  console.log(JSON.stringify(out));
})();
"""


def test_chat_reaches_the_server(tmp_path):
    out = run_node(tmp_path, SCRIPT, replies=server_replies([]), stream=False)
    assert out["error"] is None
    assert out["reply"] == "hello"


def test_chat_stream_yields_the_server_tokens(tmp_path):
    out = run_node(tmp_path, SCRIPT, replies=server_replies(["Hel", "lo é"]), stream=True)
    assert out == {"tokens": ["Hel", "lo é"], "error": None}


def test_events_split_across_network_chunks_are_not_lost(tmp_path):
    out = run_node(tmp_path, SCRIPT, replies=server_replies(["Hel", "lo é"]), stream=True, size=7)
    assert out == {"tokens": ["Hel", "lo é"], "error": None}


def test_stream_error_event_is_raised(tmp_path):
    out = run_node(tmp_path, SCRIPT, replies=server_replies(["Hel"], fail=True), stream=True)
    assert out == {"tokens": ["Hel"], "error": "provider down"}
