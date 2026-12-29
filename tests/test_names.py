"""Acceptance tests of the titles and names the pages show (SPEC WATCH-21)."""

import json
import os
import sys
import unittest

from test_benchlab import ROOT, Folder, put

sys.path.insert(0, os.path.join(ROOT, "watch"))
import events  # noqa: E402
import sources  # noqa: E402
import tuning  # noqa: E402
from i18n import Dec, Msg  # noqa: E402


class Names(Folder):
    def match(self, info):
        folder = os.path.join(self.dir, "runs", "cup")
        os.makedirs(folder)
        put(folder, "run.json", json.dumps(info))
        put(folder, "games.pgn", '[White "new"]\n[Black "opp1"]\n[Result "1-0"]\n\n1. e4 e5 1-0\n\n')
        return sources.Matches(self.dir).make(folder)

    def test_watch21_opponents_by_name(self):
        run = self.match({"new": "Mine", "opponents": {"opp1": "Other"}})
        run.update()
        row = run.summary(None)["finished"][0]
        self.assertEqual((row["white"], row["black"]), ("Mine", "Other"))

    def test_watch21_two_versions_stay_new_and_base(self):
        self.assertEqual(self.match({"new": "Mine 2", "base": "Mine 1"}).naming(), {})

    def test_watch21_message_names_the_queue_title(self):
        self.match({"new": "Mine"})
        box = events.Events(sources.Matches(self.dir), tuning.Tunings(self.dir), notify=False)
        folder = os.path.join(self.dir, "runs", "cup")
        self.assertEqual(box.title("runs/cup", folder), "runs/cup")
        box.names = lambda: {"runs": "The cup"}
        self.assertEqual(box.title("runs/cup", folder), "The cup")

    def test_watch21_german_messages_have_a_decimal_comma(self):
        text = Msg(", %s ± %s Elo", Dec("%+.1f", 101.8), Dec("%.1f", 30.2))
        self.assertEqual((str(text), text.english()), (", +101,8 ± 30,2 Elo", ", +101.8 ± 30.2 Elo"))


if __name__ == "__main__":
    unittest.main()
