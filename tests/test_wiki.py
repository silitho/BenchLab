"""The wiki is built from the documentation; a link it cannot resolve stops the build (DOC)."""
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Wiki(unittest.TestCase):
    def test_builds_from_the_documentation(self):
        with tempfile.TemporaryDirectory() as out:
            run = subprocess.run([sys.executable, "-I", os.path.join(REPO, "tools", "build_wiki.py"), REPO, out],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            with open(os.path.join(out, "Installation.md"), encoding="utf-8") as f:
                self.assertIn("](Requirements)", f.read())


if __name__ == "__main__":
    unittest.main()
