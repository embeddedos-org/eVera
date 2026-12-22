"""The chat view's toolbar buttons must work under the view's own CSP."""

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

HTML = """
const { EveraChatViewProvider } = loadTs("vscode-extension/src/chatViewProvider.ts", { vscode: {} });
console.log(JSON.stringify(new EveraChatViewProvider({}, {})._getHtml({})));
"""

CLICK = """
const posted = [];
const element = () => ({ handlers: {}, dataset: {}, style: {}, classList: {},
  addEventListener(type, fn) { this.handlers[type] = fn; } });
const buttons = DATA.commands.map((command) => Object.assign(element(), { dataset: { command } }));
const document = { getElementById: element, querySelectorAll: () => buttons };
new Function("document", "window", "acquireVsCodeApi", DATA.code)(
  document, element(), () => ({ postMessage: (m) => posted.push(m.type) }));
posted.length = 0; // only the clicks below count
buttons.forEach((b) => b.handlers.click && b.handlers.click());
console.log(JSON.stringify(posted));
"""


def test_no_inline_handlers_under_a_nonce_policy(tmp_path):
    html = run_node(tmp_path, HTML)
    policy = re.search(r'Content-Security-Policy" content="([^"]+)"', html).group(1)
    assert "script-src 'nonce-" in policy and "script-src 'unsafe-inline'" not in policy
    # A nonce policy blocks every inline event handler attribute.
    assert re.findall(r"<[^>]+\son\w+=", html) == []


def test_each_toolbar_button_posts_its_command(tmp_path):
    html = run_node(tmp_path, HTML)
    toolbar = html.split('<div id="toolbar">')[1].split("</div>")[0]
    commands = re.findall(r'data-command="(\w+)"', toolbar)
    code = re.search(r"<script nonce=[^>]+>(.*)</script>", html, re.DOTALL).group(1)

    assert commands == ["switchModel", "switchMode", "openDashboard", "openSettings"]
    assert run_node(tmp_path, CLICK, commands=commands, code=code) == commands
