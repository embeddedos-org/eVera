"""Test that the flowchart tool escapes quotes in Mermaid labels."""

import asyncio
import os
import tempfile
import textwrap

import pytest


@pytest.fixture
def _event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


def test_flowchart_escapes_double_quotes_in_labels(_event_loop):
    """A function whose AST contains double-quote characters must produce
    valid Mermaid: every label ``"..."`` must not have unescaped inner quotes.
    """
    from vera.brain.agents.diagram_tools import GenerateFlowchartTool

    code = textwrap.dedent("""\
        def check():
            if x == "it's broken":
                return True
            return False
    """)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(code)
        tmp = f.name

    try:
        tool = GenerateFlowchartTool()
        result = _event_loop.run_until_complete(
            tool.execute(file_path=tmp, function_name="check")
        )
        mermaid = result["mermaid"]

        for line in mermaid.splitlines():
            stripped = line.strip()
            if '["' in stripped or '{"' in stripped or '(["' in stripped:
                first = stripped.index('"')
                last = stripped.rindex('"')
                label = stripped[first + 1 : last]
                assert '"' not in label, (
                    f"Unescaped double quote in Mermaid label: {stripped}"
                )
    finally:
        os.unlink(tmp)
