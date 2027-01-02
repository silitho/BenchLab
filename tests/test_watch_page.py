"""Runs the acceptance tests of the spectator page (SPEC WATCH-01 to WATCH-12)."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HELPER = os.path.join(HERE, "watch_page_test.py")
sys.path.insert(0, HERE)

import private_ps  # noqa: E402,F401  (hides other programs of this computer from the tests)


def playwright():
    return shutil.which("node") and subprocess.run(
        ["node", "-e", "require('playwright')"], capture_output=True).returncode == 0


class SpectatorPage(unittest.TestCase):
    def check(self, command):
        with tempfile.TemporaryDirectory() as work:
            done = subprocess.run([*command, ROOT, work], capture_output=True, text=True, timeout=300)
        lines = done.stdout.splitlines()
        self.assertEqual((done.returncode, [x for x in lines if x.startswith("FAIL")]), (0, []), done.stderr)
        self.assertTrue(any(x.startswith("PASS") for x in lines), done.stdout)

    @unittest.skipUnless(playwright(), "Node with Playwright is not installed")
    def test_watch55_results_against_other_engines(self):
        done = subprocess.run(["node", os.path.join(HERE, "opptable_browser.js")], capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)

    @unittest.skipUnless(playwright(), "Node with Playwright is not installed")
    def test_watch61_the_name_column_keeps_its_room(self):
        done = subprocess.run(["node", os.path.join(HERE, "tables_browser.js")], capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)

    @unittest.skipUnless(playwright(), "Node with Playwright is not installed")
    def test_watch75_the_replay_in_blocks(self):
        done = subprocess.run(["node", os.path.join(HERE, "replay_browser.js")], capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_watch11_no_function_replaces_another(self):
        """A second top-level function of one name silently replaces the first (ME-1098)."""
        static = os.path.join(HERE, "..", "watch", "static")
        for name in sorted(os.listdir(static)):
            if name.endswith(".js"):
                with open(os.path.join(static, name), encoding="utf-8") as script:
                    found = re.findall(r"^(?:async )?function\s+([\w$]+)", script.read(), re.M)
                self.assertEqual(sorted({f for f in found if found.count(f) > 1}), [], name)

    def test_server_and_data(self):
        self.check([sys.executable, "-B", HELPER])

    @unittest.skipUnless(playwright(), "Node with Playwright is not installed")
    def test_in_the_browser(self):
        self.check(["node", os.path.join(HERE, "watch_page_browser.js"), HELPER])


if __name__ == "__main__":
    unittest.main()
