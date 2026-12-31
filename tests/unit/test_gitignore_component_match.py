"""Ignore patterns must match path components, not substrings of the full path.

"build" is a default pattern, and it was searched for anywhere in the absolute
path.  ``builder.py`` was left out of the index, and a project under a
directory such as ``build/`` indexed no files at all.
"""

from __future__ import annotations

import pytest

from vera.brain.agents import codebase_indexer
from vera.brain.agents.codebase_indexer import FindRelatedFilesTool, IndexProjectTool, _build_tree
from vera.brain.tools.dependency_parser import parse_dependencies


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(codebase_indexer, "DATA_DIR", tmp_path / "data")


def _write(root, *names):
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("import target\n\n\ndef f():\n    pass\n")


def _tree_files(node, prefix=""):
    found = set()
    for child in node["children"]:
        if child["type"] == "directory":
            found |= _tree_files(child, f"{prefix}{child['name']}/")
        else:
            found.add(prefix + child["name"])
    return found


def _graph_files(root):
    return {n["path"].replace("\\", "/") for n in parse_dependencies(str(root))["nodes"] if n["type"] == "file"} - {""}


def test_names_that_only_contain_a_pattern_are_kept(tmp_path):
    _write(tmp_path / "proj", "builder.py", "distance.py", "app/rebuild/run.py", "build/out.py", "app/dist/out.py")

    expected = {"builder.py", "distance.py", "app/rebuild/run.py"}
    assert _tree_files(_build_tree(tmp_path / "proj")) == expected
    assert _graph_files(tmp_path / "proj") == expected


async def test_project_below_a_directory_named_like_a_pattern(tmp_path):
    project = tmp_path / "build" / "proj"
    _write(project, "main.py")

    assert _tree_files(_build_tree(project)) == {"main.py"}
    assert _graph_files(project) == {"main.py"}
    assert (await IndexProjectTool().execute(project_path=str(project)))["files_indexed"] == 1
    related = await FindRelatedFilesTool().execute(file_path="target.py", project_path=str(project))
    assert [r["file"] for r in related["related_files"]] == ["main.py"]


def test_ignored_paths_stay_ignored(tmp_path):
    project = tmp_path / "proj"
    _write(
        project,
        "main.py",
        "main.pyc",
        "node_modules/pkg/a.js",
        "sub/__pycache__/a.py",
        "demo.egg-info/a.py",
        "docs/_build/a.py",
        "generated/a.py",
        "secret.py",
    )
    (project / ".gitignore").write_text("docs/_build/\n/generated\nsecret.py\n")

    assert _graph_files(project) == {"main.py"}
    assert _tree_files(_build_tree(project)) == {"main.py", ".gitignore"}
