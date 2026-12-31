"""On first launch, the chat screen must not be opened before it has a server config."""

from __future__ import annotations

import json
import re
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
const { stripTypeScriptTypes } = require("module");
const events = [];
let stored = null;
const setServerConfig = (config) => events.push(["config", config]);
const AsyncStorage = { setItem: async (_key, value) => { await null; stored = value; } };
const props = { navigation: { navigate: (screen) => events.push(["open", screen]) } };
const code = stripTypeScriptTypes(DATA.saveConfig) + ";(" + stripTypeScriptTypes("(" + DATA.onSave + ")") + ")(DATA.config);";
new Function("setServerConfig", "AsyncStorage", "props", "DATA", code)(setServerConfig, AsyncStorage, props, DATA);
setTimeout(() => console.log(JSON.stringify({ events, stored })), 20);
"""


def test_config_is_set_before_the_chat_screen_opens(tmp_path):
    source = (ROOT / "mobile/src/App.tsx").read_text(encoding="utf-8")
    save_config = re.search(r"const saveConfig = .*?\n  \};", source, re.DOTALL).group()
    on_save = re.search(r"onSave=\{(\(config\) => \{.*?\n\s*\})\}", source, re.DOTALL).group(1)
    config = {"host": "server", "port": 8000}

    out = run_node(tmp_path, SCRIPT, saveConfig=save_config, onSave=on_save, config=config)

    assert out["events"] == [["config", config], ["open", "Chat"]]
    assert json.loads(out["stored"]) == config
