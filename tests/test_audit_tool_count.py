"""Regression: audit.py section 4 uses a stale ``path`` variable.

The os.walk loop at line 42 iterates agent files, but opens ``path``
(set by the earlier syntax-check loop) instead of building the path
from the current ``root`` and ``f``.  This means every agent file is
read as the last .py file found by the syntax walk, producing a wrong
tool count.
"""
import os
import unittest


class TestAuditToolCount(unittest.TestCase):
    def test_section4_uses_correct_path(self):
        """In the agent tool-count walk, open() must use os.path.join(root, f)."""
        audit_path = os.path.join(
            os.path.dirname(__file__), os.pardir, "audit.py"
        )
        with open(audit_path, encoding="utf-8") as fh:
            source = fh.read()

        lines = source.splitlines()

        # Find the second os.walk — the one walking vera/brain/agents
        walk2_start = None
        for i, line in enumerate(lines):
            if 'os.walk("vera/brain/agents")' in line:
                walk2_start = i
                break

        self.assertIsNotNone(walk2_start,
                             "Could not find os.walk(\"vera/brain/agents\")")

        # In the block after that walk, every open() must use
        # os.path.join(root, f), not the bare stale `path`.
        for i in range(walk2_start + 1, min(walk2_start + 12, len(lines))):
            stripped = lines[i].strip()
            if stripped.startswith("with open("):
                self.assertIn(
                    "os.path.join(root, f)",
                    stripped,
                    f"Line {i+1}: open() uses stale variable instead of "
                    f"os.path.join(root, f): {stripped}",
                )


if __name__ == "__main__":
    unittest.main()
