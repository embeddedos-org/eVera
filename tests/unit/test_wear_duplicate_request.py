"""Kotlin rejects two declarations of the same local name in one scope.

The Android modules are not compiled in this test suite, so check it in the source.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCES = sorted((ROOT / "mobile" / "android").rglob("*.kt"))


def duplicates(source):
    """Names declared twice in the same block, as (name, count)."""
    source = re.sub(r"//.*", "", source)
    scopes, found = [Counter()], []
    for token in re.finditer(r"\{|\}|\b(?:val|var) (\w+)\s*[:=]", source):
        if token.group() == "{":
            scopes.append(Counter())
        elif token.group() == "}":
            found += [(name, n) for name, n in scopes.pop().items() if n > 1]
        else:
            scopes[-1][token.group(1)] += 1
    return found


def test_the_check_finds_a_duplicate():
    assert duplicates("fun f() { val a = 1\n g { val a = 2 }\n val a = 3 }") == [("a", 2)]


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: p.name)
def test_no_conflicting_declarations(path):
    assert duplicates(path.read_text(encoding="utf-8")) == []
