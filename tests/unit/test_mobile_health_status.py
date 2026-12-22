"""The mobile connection test must accept the server's real /health reply."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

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
const { fetchHealth } = loadTs("mobile/src/services/api.ts", {});
globalThis.fetch = async () => new Response(DATA.body, { status: DATA.status });
fetchHealth({ host: "server", port: 8000 }).then((ok) => console.log(JSON.stringify(ok)));
"""


def health_body(active_loops):
    from fastapi.testclient import TestClient

    from vera.app import create_app

    task = SimpleNamespace(done=lambda: not active_loops)
    brain = SimpleNamespace(
        memory_vault=SimpleNamespace(semantic=SimpleNamespace(get_all=dict), get_stats=dict),
        scheduler=SimpleNamespace(_tasks=[task]),
        provider_manager=SimpleNamespace(_provider_health={}),
    )
    return TestClient(create_app(brain)).get("/health").text


@pytest.mark.parametrize(("active_loops", "status"), [(True, "healthy"), (False, "degraded")])
def test_a_running_server_passes_the_connection_test(tmp_path, active_loops, status):
    body = health_body(active_loops)
    assert json.loads(body)["status"] == status
    assert run_node(tmp_path, SCRIPT, body=body, status=200) is True


@pytest.mark.parametrize(("body", "status"), [("<html>not eVera</html>", 200), ('{"detail": "Not Found"}', 404)])
def test_other_servers_fail_the_connection_test(tmp_path, body, status):
    assert run_node(tmp_path, SCRIPT, body=body, status=status) is False
