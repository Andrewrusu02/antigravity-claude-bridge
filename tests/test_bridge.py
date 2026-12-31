"""Runs the real server over stdio against a fake `agy`. Uses no quota. POSIX only."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAKE = '''#!%s
import json, os, sys, pathlib
a = sys.argv[1:]
if a[0] in ("agents", "models"):
    print("fake " + a[0]); sys.exit()
p = a[a.index("-p") + 1]
if "QUOTA" in p:
    print(json.dumps({"status": "SUCCESS", "conversation_id": "c1", "response": "HTTP 429 RESOURCE_EXHAUSTED quota will reset after 4h48m14s."}))
elif "CRASH" in p:
    sys.stderr.write("not signed in"); sys.exit(1)
elif "Generate exactly ONE" in p:
    d = pathlib.Path.home() / ".gemini/antigravity-cli/brain"
    for c in ("c1", "someone-else"):
        (d / c).mkdir(parents=True, exist_ok=True)
        (d / c / (c + "_pic.jpg")).write_bytes(b"x")
    print(json.dumps({"status": "SUCCESS", "conversation_id": "c1", "response": "done"}))
elif "BRIDGE-OK" in p:
    print(json.dumps({"status": "SUCCESS", "response": "BRIDGE-OK"}))
elif "hello.txt" in p:
    open("hello.txt", "w").write("hello")
    print(json.dumps({"status": "SUCCESS", "response": "created"}))
else:
    print(json.dumps({"status": "SUCCESS", "response": json.dumps({"args": a, "key": "GEMINI_API_KEY" in os.environ, "cwd": os.getcwd()})}))
''' % sys.executable


@unittest.skipIf(os.name == "nt", "the stand-in for agy is a POSIX script")
class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name).resolve()
        self.work = self.home / "project"
        self.work.mkdir()
        fake = self.home / "agy"
        fake.write_text(FAKE)
        fake.chmod(0o755)
        self.env = {**os.environ, "HOME": str(self.home), "AGY_PATH": str(fake), "GEMINI_API_KEY": "test"}

    def tearDown(self):
        self.tmp.cleanup()

    def rpc(self, *messages):
        lines = "\n".join(m if isinstance(m, str) else json.dumps(m) for m in messages) + "\n"
        out = subprocess.run([sys.executable, str(ROOT / "bridge.py")], input=lines, env=self.env,
                             capture_output=True, text=True, timeout=30)
        self.assertEqual(out.stderr, "")
        return [json.loads(x) for x in out.stdout.splitlines()]

    def call(self, tool, /, **arguments):
        r = self.rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                      "params": {"name": tool, "arguments": arguments}})[0]["result"]
        return r["content"][0]["text"], r["isError"]

    def test_protocol(self):
        r = self.rpc({"id": 1, "method": "initialize"}, {"method": "notifications/initialized"},
                     {"id": 2, "method": "tools/list"}, "not json", {"id": 3, "method": "nope"})
        self.assertEqual(r[0]["result"]["serverInfo"]["name"], "antigravity-bridge")
        self.assertEqual(len(r[1]["result"]["tools"]), 4)
        self.assertEqual([r[2]["error"]["code"], r[3]["error"]["code"]], [-32700, -32601])

    def test_read_only_default_and_no_api_key(self):
        text, failed = self.call("ask_antigravity_agent", prompt='è "$(x)" & y', agent="research")
        d = json.loads(text)
        self.assertFalse(failed)
        self.assertFalse(d["key"])
        self.assertEqual(d["args"][1], 'è "$(x)" & y')
        self.assertEqual(d["args"][d["args"].index("--mode") + 1], "plan")
        self.assertEqual(d["args"][d["args"].index("--agent") + 1], "research")
        self.assertNotIn("--dangerously-skip-permissions", d["args"])

    def test_write_needs_a_project_folder(self):
        for w in ("", "relative", str(self.home), "/", str(self.home / "missing")):
            self.assertTrue(self.call("ask_antigravity_agent", prompt="x", allow_write=True, workspace=w)[1], w)
        d = json.loads(self.call("ask_antigravity_agent", prompt="x", allow_write=True, workspace=str(self.work))[0])
        self.assertEqual(d["cwd"], str(self.work))
        self.assertIn("accept-edits", d["args"])

    def test_image_copies_only_this_run_and_never_overwrites(self):
        (self.work / "c1_pic.jpg").write_text("mine")
        text, failed = self.call("generate_image", prompt="lemon", workspace=str(self.work), name="lemon")
        self.assertFalse(failed, text)
        self.assertEqual((self.work / "c1_pic.jpg").read_text(), "mine")
        self.assertEqual(sorted(p.name for p in self.work.iterdir()), ["c1_pic-2.jpg", "c1_pic.jpg"])

    def test_quota_and_crash(self):
        text, failed = self.call("generate_image", prompt="QUOTA", workspace=str(self.work), name="q")
        self.assertTrue(failed)
        self.assertIn("QUOTA_EXHAUSTED: the plan quota is used up. Resets in 4h48m14s.", text)
        text, failed = self.call("ask_antigravity_agent", prompt="CRASH")
        self.assertTrue(failed and "not signed in" in text)

    def test_check_command(self):
        cmd = [sys.executable, str(ROOT / "bridge.py"), "--check"]
        good = subprocess.run(cmd, env=self.env, capture_output=True, text=True)
        self.assertEqual((good.returncode, good.stdout.splitlines()[-1]), (0, "RESULT: OK"))
        bad = subprocess.run(cmd, env={**self.env, "AGY_PATH": "/missing"}, capture_output=True, text=True)
        self.assertEqual((bad.returncode, bad.stdout.splitlines()[-1]), (1, "RESULT: FAIL"))

    def test_bad_input(self):
        w = str(self.work)
        self.assertTrue(self.call("generate_image", prompt="x", workspace=w, name="../x")[1])
        self.assertTrue(self.call("generate_image", prompt="x", workspace=w, name="x", aspect_ratio="4:5")[1])
        self.assertTrue(self.call("ask_antigravity_agent", prompt="x", model="--evil")[1])
        self.assertTrue(self.call("ask_antigravity_agent", prompt="")[1])
        self.assertIn("fake agents", self.call("list_antigravity_agents")[0])


if __name__ == "__main__":
    unittest.main()
