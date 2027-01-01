"""Acceptance test of the layout of the dashboard overview (SPEC DASH-20)."""

import os
import shutil
import subprocess
import unittest


class Overview(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node") and subprocess.run(
        ["node", "-e", "require('playwright')"], capture_output=True).returncode == 0, "Node with Playwright is not installed")
    def test_dash20_no_large_empty_areas(self):
        here = os.path.dirname(os.path.abspath(__file__))
        done = subprocess.run(["node", os.path.join(here, "overview_browser.js")], capture_output=True, text=True, timeout=180)
        self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()
