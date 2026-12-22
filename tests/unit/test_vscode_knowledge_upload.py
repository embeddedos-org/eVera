"""The VS Code client must upload files the way /knowledge/upload accepts them."""

from __future__ import annotations

import base64
import json
import shutil
import subprocess
from pathlib import Path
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

SCRIPT = """
const { EveraApiClient } = loadTs("vscode-extension/src/apiClient.ts", {});
let sent;
globalThis.fetch = async (url, init) => {
  const req = new Request(url, init);
  sent = { path: new URL(url).pathname, headers: Object.fromEntries(req.headers),
           body: Buffer.from(await req.arrayBuffer()).toString("base64") };
  return new Response(JSON.stringify(DATA.reply));
};
new EveraApiClient("http://localhost:8000", "k").addToKnowledge("notes.py", "x = 'é'")
  .then(() => null, (e) => e.message)
  .then((error) => console.log(JSON.stringify({ sent, error })));
"""


def test_upload_goes_to_a_route_the_server_has(tmp_path):
    from vera.app import create_app

    sent = run_node(tmp_path, SCRIPT, reply={"status": "success"})["sent"]
    paths = create_app(MagicMock()).openapi()["paths"]
    assert "post" in paths.get(sent["path"], {})
    assert sent["headers"]["content-type"].startswith("multipart/form-data; boundary=")


def test_upload_is_accepted_by_the_server(tmp_path, monkeypatch):
    pytest.importorskip("python_multipart")
    from fastapi.testclient import TestClient

    from vera.app import create_app
    from vera.knowledge.rag import RAGPipeline

    ingest = AsyncMock(return_value={"status": "success"})
    monkeypatch.setattr(RAGPipeline, "ingest_document", ingest)

    out = run_node(tmp_path, SCRIPT, reply={"status": "success"})
    sent = out["sent"]
    reply = TestClient(create_app(MagicMock())).post(
        sent["path"], content=base64.b64decode(sent["body"]), headers=sent["headers"]
    )

    assert reply.status_code == 200
    assert ingest.await_args.kwargs["filename"] == "notes.py"
    assert ingest.await_args.kwargs["content"] == "x = 'é'".encode()
    assert sent["headers"]["authorization"] == "Bearer k"
    assert out["error"] is None


def test_ingest_error_in_a_200_reply_is_raised(tmp_path):
    reply = {"status": "error", "message": "Could not extract text from document"}
    assert run_node(tmp_path, SCRIPT, reply=reply)["error"] == "Could not extract text from document"
