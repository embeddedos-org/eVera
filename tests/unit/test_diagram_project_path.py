"""Call graphs and class diagrams must work on a project directory.

``_safe_walk`` passed the ``project_path`` string to ``_load_gitignore``, which
needs a ``Path``, so both tools raised ``TypeError`` for every project.  The
``_should_ignore`` call had the same mistake, hidden by ``except Exception``.
"""

from __future__ import annotations

import pytest

from vera.brain.agents.diagram_tools import GenerateCallGraphTool, GenerateClassDiagramTool, _safe_walk


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "demo"
    (root / "generated").mkdir(parents=True)
    (root / ".gitignore").write_text("generated/\n")
    (root / "shapes.py").write_text(
        "class Shape:\n"
        "    def area(self):\n"
        "        return compute()\n\n\n"
        "class Square(Shape):\n"
        "    pass\n\n\n"
        "def compute():\n"
        "    return 1\n"
    )
    (root / "generated" / "stub.py").write_text("class Stub:\n    pass\n")
    return str(root)


async def test_call_graph_of_a_project(project):
    result = await GenerateCallGraphTool().execute(project_path=project)

    assert result["edges"] == 1
    assert '["area"]' in result["mermaid"]
    assert '["compute"]' in result["mermaid"]


async def test_class_diagram_of_a_project(project):
    result = await GenerateClassDiagramTool().execute(project_path=project)

    assert result["classes"] == 2
    assert "Shape <|-- Square" in result["mermaid"]


def test_gitignored_directory_is_skipped(project):
    files = _safe_walk(project)

    assert [f.replace("\\", "/").rsplit("/", 1)[-1] for f in files] == ["shapes.py"]
