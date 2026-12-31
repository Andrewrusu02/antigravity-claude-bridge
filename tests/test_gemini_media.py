"""The Gemini app helper: picks up new downloads only, and never overwrites. Opens no browser."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "antigravity-agents" / "scripts" / "gemini_media.py"
sys.path.insert(0, str(SCRIPT.parent))
import gemini_media  # noqa: E402


class GeminiMediaTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.downloads, self.out = Path(folder.name) / "downloads", Path(folder.name) / "out"
        self.downloads.mkdir()
        self.out.mkdir()

    def run_script(self, during, *extra, kind="image", minutes="0.3"):
        env = {**os.environ, "GEMINI_DOWNLOADS": str(self.downloads)}
        with subprocess.Popen([sys.executable, str(SCRIPT), "--kind", kind, "--out", str(self.out), "--name", "x",
                               "--minutes", minutes, *extra], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, encoding="utf-8", env=env) as process:
            try:
                process.stdout.readline()  # WAITING: the list of existing files is taken
                during()
                out, err = process.communicate(timeout=40)
            except BaseException:
                process.kill()
                raise
        return process.returncode, [json.loads(x) for x in out.splitlines()], err

    def test_copies_the_new_file_and_overwrites_nothing(self):
        (self.downloads / "old.png").write_bytes(b"old")
        (self.out / "x.png").write_bytes(b"mine")
        code, results, _ = self.run_script(lambda: (self.downloads / "è new.png").write_bytes(b"new"))
        self.assertEqual(code, 0)
        self.assertEqual([r["downloaded_as"] for r in results], ["è new.png"])
        self.assertEqual((self.out / "x.png").read_bytes(), b"mine")
        self.assertEqual((self.out / "x-2.png").read_bytes(), b"new")
        self.assertTrue((self.downloads / "è new.png").exists())

    def test_waits_until_the_download_is_complete(self):
        def slow():
            with open(self.downloads / "v.mp4", "wb") as file:
                for _ in range(6):
                    file.write(b"0" * 1000)
                    file.flush()
                    time.sleep(0.6)
        code, _, _ = self.run_script(slow, kind="video")
        self.assertEqual((code, (self.out / "x.mp4").stat().st_size), (0, 6000))

    def test_failed_crop_keeps_the_image(self):
        code, results, _ = self.run_script(lambda: (self.downloads / "a.png").write_bytes(b"no image"), "--crop", "4:5")
        self.assertEqual(code, 0)
        self.assertIn("crop_failed", results[0])
        self.assertTrue((self.out / "x.png").exists())

    def test_file_that_was_there_before_is_ignored_even_if_it_changes(self):
        (self.downloads / "old.png").write_bytes(b"")
        code, _, _ = self.run_script(lambda: (self.downloads / "old.png").write_bytes(b"late"), minutes="0.1")
        self.assertEqual((code, list(self.out.iterdir())), (1, []))

    def test_partial_download_is_not_taken(self):
        def partial():
            (self.downloads / "a.png").write_bytes(b"half")
            (self.downloads / "a.png.part").write_bytes(b"half")
        self.assertEqual(self.run_script(partial, minutes="0.1")[0], 1)

    def test_prompt_path_never_becomes_part_of_a_command(self):
        prompt = self.out / "p\u2019); New-Item x; #.txt"
        prompt.write_text("Una tazza di caffè", encoding="utf-8")
        with mock.patch.object(gemini_media.subprocess, "run") as run:
            gemini_media.copy_text(prompt)
        self.assertNotIn("New-Item", " ".join(run.call_args.args[0]))

    def test_ignores_other_files_and_reports_no_file(self):
        code, _, err = self.run_script(lambda: (self.downloads / "a.pdf").write_bytes(b"x"), minutes="0.05")
        self.assertEqual((code, list(self.out.iterdir())), (1, []))
        self.assertIn("NO FILE", err)


if __name__ == "__main__":
    unittest.main()
