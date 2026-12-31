"""Acceptance tests of Go on the start page (SPEC GO-17 and WATCH-52)."""

import os
import unittest

import test_go


def stats(first, second, wins, losses, elo, margin):
    return ('{"type":"stats","first":"%s","second":"%s","games":%d,"wins":%d,"losses":%d,"draws":0,'
            '"elo":%s,"margin":%s,"llr":0.1}' % (first, second, wins + losses, wins, losses, elo, margin))


class GoHome(unittest.TestCase):
    def setUp(self):
        self.go = test_go.GoMatch("test_go1_only_files_of_sigo_match")
        self.go.setUp()
        self.addCleanup(self.go.tearDown)

    def strength(self, reference):
        matches = test_go.gorun.GoMatches(self.go.dir)
        return matches.strength(reference, set(), False)

    def test_difference_without_a_rating(self):
        self.go.events(test_go.start(["SiGo", "Pachi"]), stats("SiGo", "Pachi", 166, 14, 429.54, 98.21))
        found = self.strength({})
        self.assertEqual((found["version"], found["against"], found["elo"], found["error"]), ("SiGo", "Pachi", 430, 98))

    def test_rating_of_a_known_opponent(self):
        self.go.events(test_go.start(["SiGo", "GnuGo"]), stats("SiGo", "GnuGo", 30, 20, 70.4, 100))
        found = self.strength({"gnugo": 1800})
        self.assertNotIn("against", found)
        self.assertEqual(found["elo"], 1870)

    def test_no_value_for_few_games_or_old_against_new(self):
        self.go.events(test_go.start(["SiGo", "Pachi"]), stats("SiGo", "Pachi", 20, 10, 120, 100))
        self.go.events(test_go.start(["neu", "alt"]), stats("neu", "alt", 30, 20, 70, 90), folder="sprt")
        self.assertIsNone(self.strength({}))

    def test_old_matches_are_listed_newest_first(self):
        for i, name in enumerate(("a", "b", "c", "d")):
            self.go.events(test_go.start(["neu", "alt"]), folder=name)
            os.utime(os.path.join(self.go.dir, "runs", name, "events.ndjson"), (1_000_000 + i, 1_000_000 + i))
        rows = test_go.gorun.GoMatches(self.go.dir).last(set(), False)
        self.assertEqual([r["id"] for r in rows], ["runs/d", "runs/c", "runs/b"])


if __name__ == "__main__":
    unittest.main()
