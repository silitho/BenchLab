"""WATCH-44: what a line of "all tests at a glance" needs is in the archive."""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "watch"))
import sources

GAME = '[White "new"]\n[Black "base"]\n[Round "%d"]\n[Result "%s"]\n\n1. e4 e5 %s\n\n'


class Dense(unittest.TestCase):
    def test_watch44_archive_has_counts_pairs_and_code(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        os.mkdir(os.path.join(root, "m"))
        with open(os.path.join(root, "m", "games.pgn"), "w") as f:
            f.write(GAME % (1, "1-0", "1-0") + GAME % (1, "1/2-1/2", "1/2-1/2"))
        row = sources.Matches(root).archive(False)[0]
        self.assertEqual(row["stats"]["games"], 2)
        self.assertEqual(len(row["stats"]["penta"]), 5)
        self.assertIn("code", row)
        self.assertIn("timing", row)


if __name__ == "__main__":
    unittest.main()
