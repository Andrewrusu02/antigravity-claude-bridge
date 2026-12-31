"""Checks that need no `agy` at all. They run on Windows, macOS and Linux and use no quota."""
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import bridge  # noqa: E402

PING = {"jsonrpc": "2.0", "id": 99, "method": "ping"}


def rpc(*messages):
    lines = "\n".join(json.dumps(m) for m in messages) + "\n"
    out = subprocess.run([sys.executable, str(ROOT / "bridge.py")], input=lines,
                         capture_output=True, text=True, encoding="utf-8", timeout=30)
    return [json.loads(x) for x in out.stdout.splitlines()], out.stderr


class ProtocolTest(unittest.TestCase):
    def test_malformed_requests_do_not_stop_the_server(self):
        for bad, code in (({"id": 1, "method": "tools/call", "params": [1]}, -32602),
                          ({"id": 1, "method": "tools/call", "params": {"name": ["x"]}}, -32602),
                          ({"id": 1, "method": "tools/call", "params": {"name": "nope"}}, -32602),
                          ({"id": 1, "method": "initialize", "params": []}, -32602),
                          ([1], -32600)):
            with self.subTest(bad=bad):
                replies, stderr = rpc(bad, PING)
                self.assertEqual(stderr, "")
                self.assertEqual(replies[0]["error"]["code"], code)
                self.assertEqual(replies[1], {"jsonrpc": "2.0", "id": 99, "result": {}})

    def test_unreadable_lines_do_not_stop_the_server(self):
        for bad in (b"\xff", b"[" * 200000 + b"]" * 200000):
            with self.subTest(bad=bad[:5]):
                out = subprocess.run([sys.executable, str(ROOT / "bridge.py")], timeout=30, capture_output=True,
                                     input=bad + b"\n" + json.dumps(PING).encode() + b"\n")
                replies = [json.loads(x) for x in out.stdout.splitlines()]
                self.assertEqual((replies[0]["error"]["code"], replies[1]["id"]), (-32700, 99))

    def test_protocol_version_is_negotiated(self):
        for asked, expected in (("2024-11-05", "2024-11-05"), ("1999-01-01", "2025-06-18"), (["x"], "2025-06-18")):
            replies, _ = rpc({"id": 1, "method": "initialize", "params": {"protocolVersion": asked}})
            self.assertEqual(replies[0]["result"]["protocolVersion"], expected)


class RunTest(unittest.TestCase):
    def run_with(self, reply, code=0, **arguments):
        with mock.patch.object(bridge, "execute", return_value=(code, json.dumps(reply), "")) as execute:
            return (*bridge.run_agent("hi", **arguments), execute)

    def test_wrong_types_are_refused(self):
        for arguments in ({"model": 5}, {"agent": ["x"]}, {"workspace": 5}, {"workspace": 0}, {"allow_write": "false"}):
            with self.subTest(arguments=arguments), self.assertRaises(bridge.BridgeError):
                self.run_with({"response": "ok"}, **arguments)

    def test_home_and_drive_root_are_refused_for_writing(self):
        for folder in (str(Path.home()), Path.home().anchor):
            with self.subTest(folder=folder), self.assertRaises(bridge.BridgeError):
                self.run_with({"response": "ok"}, workspace=folder, allow_write=True)

    @unittest.skipUnless(sys.platform == "win32", "Windows path forms")
    def test_home_is_refused_in_every_windows_form(self):
        home = str(Path.home())
        forms = ["\\\\?\\" + home, home.upper()]
        share = "\\\\localhost\\" + home[0] + "$" + home[2:]
        if Path(share).is_dir():
            forms.append(share)
        for folder in forms:
            with self.subTest(folder=folder), self.assertRaises(bridge.BridgeError):
                bridge.check_workspace(folder, True)

    def test_empty_image_prompt_never_reaches_agy(self):
        with mock.patch.object(bridge, "execute") as execute:
            for prompt in ("", "  ", None, 5):
                with self.subTest(prompt=prompt), self.assertRaises(bridge.BridgeError):
                    bridge.generate_image(prompt, str(ROOT), "x")
        execute.assert_not_called()

    def test_retry_that_worked_is_not_reported(self):
        with mock.patch.object(bridge, "execute", return_value=(0, json.dumps({"response": "ok"}), "HTTP 503, retrying")):
            self.assertEqual(bridge.run_agent("hi"), ("ok", False))

    def test_read_only_is_the_default(self):
        args = self.run_with({"response": "ok"})[2].call_args.args[0]
        self.assertEqual(args[args.index("--mode") + 1], "plan")
        self.assertIn("--sandbox", args)
        self.assertNotIn("--dangerously-skip-permissions", args)

    def test_long_answer_that_mentions_an_error_is_not_an_error(self):
        text, failed, _ = self.run_with({"status": "SUCCESS", "response": "HTTP 503 is a status code. " * 30})
        self.assertFalse(failed)
        self.assertNotIn("NO_CAPACITY", text)
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(bridge, "brain_dir", return_value=Path(folder) / "none"):
            text = self.run_with({"response": "Added HTTP 503 retry. " * 30}, workspace=folder, allow_write=True)[0]
        self.assertNotIn("NO_CAPACITY", text)

    def test_short_quota_reply_is_explained(self):
        text = self.run_with({"status": "SUCCESS", "response": "RESOURCE_EXHAUSTED, resets in 2h5m"})[0]
        self.assertIn("QUOTA_EXHAUSTED", text)
        self.assertIn("2h5m", text)

    def test_billing_variables_are_removed(self):
        with mock.patch.dict("os.environ", {"GEMINI_API_KEY": "test", "KEEP_ME": "1"}):
            env = bridge.child_env()
        self.assertNotIn("GEMINI_API_KEY", env)
        self.assertEqual(env["KEEP_ME"], "1")

    def test_batch_file_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            fake = Path(folder) / "agy.cmd"
            fake.write_text("")
            with mock.patch.dict("os.environ", {"AGY_PATH": str(fake)}), self.assertRaises(bridge.BridgeError):
                bridge.find_agy()


class ExecuteTest(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.object(bridge, "find_agy", return_value=sys.executable)
        patch.start()
        self.addCleanup(patch.stop)

    def test_output_is_utf8(self):
        code, out, err = bridge.execute(["-c", "import sys; sys.stdout.buffer.write('è ✓\\r\\nb'.encode())"])
        self.assertEqual((code, out, err), (0, "è ✓\nb", ""))

    def test_timeout_holds_when_a_helper_process_survives(self):
        helper = "import subprocess, sys; subprocess.run([sys.executable, '-c', 'import time; time.sleep(8)'])"
        started = time.monotonic()
        with self.assertRaises(bridge.BridgeError):
            bridge.execute(["-c", helper], timeout=1)
        self.assertLess(time.monotonic() - started, 5)


if __name__ == "__main__":
    unittest.main()
