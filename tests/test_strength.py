"""Acceptance tests of the current rating (SPEC DASH-16)."""

import json
import os
import sys
import unittest

from test_benchlab import ROOT, Folder, put

sys.path.insert(0, os.path.join(ROOT, "watch"))
sys.path.insert(0, ROOT)
import benchlab_config  # noqa: E402
import strength  # noqa: E402
from test_benchlab import Watch  # noqa: E402


def match(date, versus, levels=None, version="Mine 2"):
    return {"version": version, "date": date, "tc": "10+0.1", "versus": versus, "levels": levels or {}}


class Current(unittest.TestCase):
    def test_dash16_rating_and_range_against_one_reference(self):
        out = strength.current([match(1, [["Ref 1", 30, 0, 20]])], {"ref 1": 3000})
        self.assertEqual((out["elo"], out["error"], out["games"], out["version"]), (3070, 98, 50, "Mine 2"))
        self.assertEqual(out["opponents"], [{"name": "Ref 1", "rating": 3000, "games": 50}])

    def test_dash16_opponents_without_a_rating_do_not_count(self):
        out = strength.current([match(1, [["Ref", 25, 0, 25], ["Unknown", 50, 0, 0]])], {"ref": 2800})
        self.assertEqual((out["elo"], out["games"]), (2800, 50))
        self.assertIsNone(strength.current([match(1, [["Unknown", 30, 0, 20]])], {}))

    def test_dash16_levels_of_the_run_go_before_the_file(self):
        out = strength.current([match(1, [["SF @ 1500", 25, 0, 25]], {"SF @ 1500": 1500})], {"sf @ 1500": 9000})
        self.assertEqual(out["elo"], 1500)

    def test_dash16_newest_match_with_enough_games(self):
        old = match(1, [["Ref", 25, 0, 25]], version="Mine 1")
        new = match(2, [["Ref", 30, 0, 20]])
        short = match(3, [["Ref", 6, 0, 4]], version="Mine 3")
        self.assertEqual(strength.current([old, new, short], {"ref": 3000})["version"], "Mine 2")

    def test_dash16_a_match_with_a_held_back_engine_does_not_count(self):
        full = match(1, [["Ref", 30, 0, 20]], version="Mine UCI_LimitStrength=false NpsLimit=0 OwnBook=false")
        for held in ("UCI_LimitStrength=true UCI_Elo=1600", "UCI_LimitStrength=false NpsLimit=15000", "EvalBlur=40",
                     "Skill Level=3"):
            small = match(2, [["Ref", 20, 0, 30]], version="Mine " + held)
            self.assertEqual(strength.current([full, small], {"ref": 3000})["elo"], 3070, held)
            self.assertIsNone(strength.current([small], {"ref": 3000}), held)

    def test_dash16_no_value_if_all_points_went_one_way(self):
        self.assertIsNone(strength.current([match(1, [["Ref", 50, 0, 0]])], {"ref": 3000}))


class Settings(Folder):
    def test_dash16_reference_in_benchlab_ini(self):
        put(self.dir, "benchlab.ini", "[reference]\nStockfish 19 = 3000\n")
        self.assertEqual(benchlab_config.load(folder=self.dir).ratings(), {"stockfish 19": 3000})
        put(self.dir, "benchlab.ini", "[reference]\nStockfish 19 = strong\n")
        with self.assertRaises(ValueError):
            benchlab_config.load(folder=self.dir)


class Page(Folder):
    serve = Watch.serve

    def test_dash16_state_names_version_value_and_date(self):
        put(self.dir, "benchlab.ini", "[reference]\nOther 1 = 3000\n")
        put(self.dir, "runs/g/run.json", json.dumps({"new": "Mine 2", "tc": "10+0.1", "opponents": {"opp1": "Other 1"}}))
        put(self.dir, "runs/g/games.pgn", "".join(
            '[White "new"]\n[Black "opp1"]\n[Result "%s"]\n\n1. e4 e5 %s\n\n' % (r, r)
            for r in ["1-0"] * 30 + ["0-1"] * 20))
        put(self.dir, "runs/g/output.txt", "")
        out = json.loads(self.serve()("/api/state"))["strength"]
        self.assertEqual((out["version"], out["elo"], out["error"], out["games"], out["tc"]),
                         ("Mine 2", 3070, 98, 50, "10+0.1"))
        self.assertGreater(out["date"], 0)


if __name__ == "__main__":
    unittest.main()
