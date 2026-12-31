"""The review reminder: when it speaks, and that it always fails silently."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "review_reminder.py"


def user(text):
    return {"type": "user", "message": {"content": text}}


def use(name, **data):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": data}]}}


RISKY = use("Edit", file_path="a.py", old_string="x", new_string="db.execute('DELETE FROM users')")


class ReminderTest(unittest.TestCase):
    def run_hook(self, *entries, env=None, **extra):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "t.jsonl"
            path.write_text("\n".join(map(json.dumps, entries)), encoding="utf-8")
            return self.raw(json.dumps({"transcript_path": str(path), **extra}), env)

    def raw(self, text, env=None):
        out = subprocess.run([sys.executable, str(HOOK)], input=text, capture_output=True, text=True, timeout=20,
                             env={**os.environ, "ANTIGRAVITY_REVIEW": "", **(env or {})})
        self.assertEqual((out.returncode, out.stderr), (0, ""))
        return out.stdout

    def test_speaks_for_risky_and_large_changes(self):
        self.assertEqual(json.loads(self.run_hook(user("go"), RISKY))["decision"], "block")
        self.assertIn("large", self.run_hook(user("go"), use("Write", file_path="a.ts", content="x\n" * 200)))

    def test_stays_silent(self):
        cases = {
            "typo": [user("go"), use("Edit", file_path="a.py", old_string="Helo", new_string="Hello")],
            "text file": [user("go"), use("Write", file_path="a.md", content="password\n" * 300)],
            "already reviewed": [user("go"), RISKY, use("mcp__x__ask_antigravity_agent", prompt="p")],
            "earlier turn": [user("go"), RISKY, user("thanks")],
            "no edits": [user("go")],
        }
        for name, entries in cases.items():
            with self.subTest(name):
                self.assertEqual(self.run_hook(*entries), "")

    def test_never_twice_and_can_be_disabled(self):
        self.assertEqual(self.run_hook(user("go"), RISKY, stop_hook_active=True), "")
        self.assertEqual(self.run_hook(user("go"), RISKY, env={"ANTIGRAVITY_REVIEW": "off"}), "")

    def test_bad_input_is_silent(self):
        for text in ("", "not json", "{}", '{"transcript_path": "/missing"}'):
            self.assertEqual(self.raw(text), "")


if __name__ == "__main__":
    unittest.main()
