"""The VS Code model list must come from the server's /models route and format."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from unittest.mock import MagicMock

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

MODELS = {
    "openai": [{"model_name": "gpt-4o-mini", "provider": "openai", "description": "Fast"}],
    "ollama": [{"model_name": "ollama/qwen3:8b", "provider": "ollama", "description": "Local"}],
}

SCRIPT = """
globalThis.fetch = async (url) => {
  const body = DATA.replies[new URL(url).pathname];
  return new Response(body === undefined ? "{}" : body, { status: body === undefined ? 404 : 200 });
};
class TreeItem { constructor(label) { this.label = label; } }
const vscode = { TreeItem, ThemeIcon: class { constructor(id) { this.id = id; } }, EventEmitter: class {},
                 TreeItemCollapsibleState: { None: 0 } };
const { EveraApiClient } = loadTs("vscode-extension/src/apiClient.ts", {});
const { EveraModelsViewProvider } = loadTs("vscode-extension/src/modelsViewProvider.ts", { vscode });
const view = new EveraModelsViewProvider(new EveraApiClient("http://localhost:8000", ""));
view.getChildren().then((items) => console.log(JSON.stringify(
  items.map((i) => ({ label: i.label, description: i.description, icon: i.iconPath.id })))));
"""


def test_models_view_lists_the_server_models(tmp_path):
    from fastapi.testclient import TestClient

    from vera.app import create_app

    brain = MagicMock()
    brain.provider_manager.get_available_models.return_value = MODELS
    reply = TestClient(create_app(brain)).get("/models")
    assert reply.status_code == 200

    assert run_node(tmp_path, SCRIPT, replies={"/models": reply.text}) == [
        {"label": "gpt-4o-mini", "description": "Fast", "icon": "cloud"},
        {"label": "ollama/qwen3:8b", "description": "Local", "icon": "circle-filled"},
    ]


def test_provider_manager_still_reports_the_fields_the_client_reads():
    from vera.providers.manager import ProviderManager

    models = [m for group in ProviderManager().get_available_models().values() for m in group]
    assert models
    assert all({"model_name", "provider", "description"} <= m.keys() for m in models)
