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


def use(name, id="1", **data):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": id, "name": name, "input": data}]}}


RISKY = use("Edit", file_path="a.py", old_string="x", new_string="db.execute('DELETE FROM users')")

ASK = "mcp__x__ask_antigravity_agent"
REVIEW = use(ASK, prompt="You are an independent code reviewer. FILES: /project/a.py")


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
        self.assertIn("large", self.run_hook(user("go"), use("Write", file_path="a.ts", content="x\n" * 60)))
        for code in ("subprocess.run(cmd, shell=True)", "el.innerHTML = name", "API_KEY = load()", "save_upload(file)"):
            with self.subTest(code):
                self.assertIn("sensitive", self.run_hook(user("go"), use("Write", file_path="a.py", content=code)))

    def test_new_form_and_large_deletion(self):
        self.assertIn("new form", self.run_hook(user("go"), use("Write", file_path="i.html", content="<form></form>")))
        self.assertIn("large", self.run_hook(user("go"), use("Edit", file_path="a.py", old_string="x\n" * 80, new_string="")))

    def test_only_a_review_of_the_same_file_counts(self):
        other = use("Write", file_path="b.py", content="DELETE FROM users")
        cases = {
            "plan check first": [use(ASK, prompt="plan check"), RISKY],
            "second opinion": [RISKY, use(ASK, prompt="three likely causes of the error in a.py"), RISKY],
            "review only in a path": [RISKY, use(ASK, prompt="why does /code-review/a.py or C:\\reviews\\a.py fail?")],
            "parallel work": [RISKY, use(ASK, prompt="review and edit a.py", allow_write=True)],
            "new file after the review": [RISKY, REVIEW, other],
            "only one of two files": [other, RISKY, REVIEW],
        }
        for name, entries in cases.items():
            with self.subTest(name):
                self.assertIn("sensitive", self.run_hook(user("go"), *entries))

    def test_stays_silent(self):
        failed = {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "f", "is_error": True}]}}
        half = {"file_path": "a.py", "content": "x\n" * 30}
        context = "a = 1\n" * 10
        small = use("Edit", file_path="a.py", old_string=context + "b", new_string=context + "c")
        cases = {
            "typo": [user("go"), use("Edit", file_path="a.py", old_string="Helo", new_string="Hello")],
            "small feature": [user("go"), use("Write", file_path="a.py", content="x = 1\n" * 20)],
            "small edits with context": [user("go")] + [small] * 5,
            "typo beside login code": [user("go"), use("Edit", file_path="a.py", old_string="def login():\n  # Helo",
                                                       new_string="def login():\n  # Hello")],
            "not a form": [user("go"), use("Write", file_path="a.py", content="usage: export <format>")],
            "failed edit": [user("go"), use("Write", "f", **half), failed, use("Write", "g", **half)],
            "fix after review": [user("go"), RISKY, REVIEW, RISKY],
            "same file, other spelling": [user("go"), RISKY, REVIEW, use("Edit", file_path="./a.py", old_string="",
                                                                          new_string="DELETE FROM x")],
            "text file": [user("go"), use("Write", file_path="a.md", content="password\n" * 300)],
            "already reviewed": [user("go"), RISKY, REVIEW],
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
