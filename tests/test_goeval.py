"""WATCH-46: win rates of finished Go games."""

import json
import os
import sys
import threading
import unittest

import test_go

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "watch"))
import goeval  # noqa: E402

# answers as SiGo does: the side to move wins with 70 %
ENGINE = """import sys
while True:
    words = sys.stdin.readline().split()
    if not words or words[0] == "quit":
        break
    if words[0] == "lz-analyze":
        print("=\\ninfo move C3 visits 5 winrate 7000 prior 100 order 0 pv C3", flush=True)
        words = sys.stdin.readline().split()
        print(flush=True)
    print("= ok\\n", flush=True)
"""


class GoEvaluation(unittest.TestCase):
    def setUp(self):
        self.go = test_go.GoMatch("test_go1_only_files_of_sigo_match")
        self.go.setUp()
        self.addCleanup(self.go.doCleanups)
        self.go.events(test_go.start(["new", "old"]), test_go.game(1, "new", "old", "B+R"))
        path = os.path.join(self.go.dir, "engine.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(ENGINE)
        self.evals = goeval.Evaluations("%s %s" % (sys.executable, path), 0.05, os.path.join(self.go.dir, "goeval"),
                                        test_go.gorun.GoMatches(self.go.dir), threading.Lock())
        self.evals.busy = lambda: False
        self.addCleanup(self.evals.stop)

    def replay(self):
        return self.evals.go.get("runs/change").replay(1)

    def test_finished_games_are_evaluated_without_being_asked(self):
        self.assertTrue(self.evals.one())
        data = self.replay()
        self.assertEqual(self.evals.add("runs/change", 1, data), "done")
        rates = [p["winrate"] for p in data["plies"]]
        self.assertEqual(rates, [70.0, 30.0, 70.0, 30.0])  # before the first and after each of three moves, from Black
        self.assertFalse(self.evals.one())  # nothing left

    def test_the_machine_is_looked_at(self):
        del self.evals.busy  # the real look at the processes
        self.assertIn(self.evals.busy(), (True, False))

    def test_nothing_is_computed_while_a_test_runs(self):
        self.evals.busy = lambda: True
        self.assertFalse(self.evals.one())
        self.assertEqual(self.evals.add("runs/change", 1, self.replay()), "waiting")

    def test_without_an_engine_there_are_no_win_rates(self):
        off = goeval.Evaluations("", 0.3, None, self.evals.go, threading.Lock())
        self.assertEqual(off.add("runs/change", 1, self.replay()), "off")
        self.assertFalse(off.one())


if __name__ == "__main__":
    unittest.main()
