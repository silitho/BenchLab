"""Runs the acceptance tests of the spectator page (SPEC WATCH-01 to WATCH-12)."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HELPER = os.path.join(HERE, "watch_page_test.py")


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

    def test_server_and_data(self):
        self.check([sys.executable, "-B", HELPER])

    @unittest.skipUnless(playwright(), "Node with Playwright is not installed")
    def test_in_the_browser(self):
        self.check(["node", os.path.join(HERE, "watch_page_browser.js"), HELPER])


if __name__ == "__main__":
    unittest.main()
