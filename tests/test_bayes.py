"""Acceptance tests of the Bayesian optimization (BAYES in docs/SPEC.md)."""

import json
import os
import random
import shutil
import subprocess
import sys
import unittest

from test_benchlab import ROOT, Folder, put

sys.path.insert(0, os.path.join(ROOT, "spsa"))
sys.path.insert(0, os.path.join(ROOT, "watch"))
import bayes  # noqa: E402
import bayesview  # noqa: E402

try:
    import chess  # noqa: F401
except ImportError:
    chess = None


def search(params, score, rounds=25, seed=3):
    """Best values after some iterations against a made-up strength curve."""
    rng, seen = random.Random(seed), []
    for _ in range(rounds):
        v = bayes.next_point(params, seen, rng)
        seen.append((bayes.unit(params, v), score(v), 400))
    return bayes.best_point(params, seen, rng)[0]


class Pairs(unittest.TestCase):
    def uncertainty(self, observation):
        return bayes.model([observation])([0.5])[1]

    def test_bayes2_pairs_that_cancel_out_leave_less_doubt(self):
        drawn = self.uncertainty(([0.5], 0.5, 40, [0, 0, 20, 0, 0]))
        split = self.uncertainty(([0.5], 0.5, 40, [10, 0, 0, 0, 10]))
        self.assertLess(drawn, split)

    def test_bayes2_pairs_are_the_games_of_one_opening(self):
        self.assertEqual(bayes.pair_counts([(1, 0), (1, 1), (0, 0), (0.5, 1)]), [1, 0, 1, 1, 1])

    def test_bayes2_old_state_files(self):
        with Temporary() as folder:
            data = {"params": [{"name": "A", "min": 0, "max": 10, "start": 5}],
                    "observations": [[[2], 0.4, 32], [[8], 0.6, 32, [1, 2, 6, 5, 2]]]}
            params, observations = bayesview.read(put(folder, "bayes_old.json", json.dumps(data)))
        self.assertEqual(len(bayesview.view(params, observations)["course"]), 2)


class Temporary:
    def __enter__(self):
        import tempfile
        self.folder = tempfile.TemporaryDirectory()
        return self.folder.name

    def __exit__(self, *error):
        self.folder.cleanup()


class Kinds(unittest.TestCase):
    def test_bayes3_logarithmic_range(self):
        p = bayes.parse_param("Cache,16,4096,64,log", {"Cache": 16})
        self.assertAlmostEqual(bayes.place(p, 64) - bayes.place(p, 16), bayes.place(p, 256) - bayes.place(p, 64))
        best = search([p], lambda v: 0.6 - (bayes.place(p, v[0]) - bayes.place(p, 128)) ** 2)
        self.assertTrue(64 <= best[0] <= 256, best)
        for wrong in ("Cache,0,64,16,log", "Cache,16,4096,8,log"):
            with self.assertRaises(ValueError):
                bayes.parse_param(wrong, {"Cache": 16})

    def test_bayes4_choices(self):
        defaults, allowed = {"Style": "solid", "Ponder": False}, {"Style": ["solid", "wild", "calm"],
                                                                  "Ponder": ["false", "true"]}
        params = [bayes.parse_param("Style,solid|wild|calm", defaults, allowed),
                  bayes.parse_param("Ponder,false|true", defaults, allowed)]
        self.assertEqual([p["start"] for p in params], ["solid", "false"])
        best = search(params, lambda v: 0.5 + 0.1 * (v[0] == "wild") + 0.05 * (v[1] == "true"))
        self.assertEqual(best, ["wild", "true"])
        for wrong in ("Style,solid|mad", "Style,solid", "Style,0,1", "Style,solid|wild,calm"):
            with self.assertRaises(ValueError, msg=wrong):
                bayes.parse_param(wrong, defaults, allowed)

    def test_bayes4_choices_in_the_view(self):
        with Temporary() as folder:
            data = {"params": [{"name": "Style", "choices": ["solid", "wild"], "start": "solid"}],
                    "observations": [[["solid"], 0.4, 40], [["wild"], 0.7, 40]]}
            cut = bayesview.view(*bayesview.read(put(folder, "bayes_c.json", json.dumps(data))))["params"][0]
        self.assertEqual((cut["best"], cut["choices"], [row[0] for row in cut["line"]]),
                         ("wild", ["solid", "wild"], [0, 1]))

    def test_bayes5_five_settings(self):
        params = [bayes.parse_param("P%d,0,100,50" % i, {"P%d" % i: 50}) for i in range(5)]
        best = search(params, lambda v: 0.7 - sum(((x - 70) / 100) ** 2 for x in v) / 3, rounds=60)
        self.assertLess(sum(abs(x - 70) for x in best) / 5, 20, best)


@unittest.skipUnless(chess, "python-chess is not installed")
class Run(Folder):
    def test_bayes2_4_5_a_run_with_an_engine(self):
        engine = os.path.join(ROOT, "tests", "fake_engine.py")
        done = subprocess.run(
            [sys.executable, os.path.join(ROOT, "spsa", "bayes.py"), "--engine", engine, "--iterations", "2",
             "--pairs", "2", "--tc", "5+0.05", "--param", "Margin,1,100,50,log", "--param", "Careful,false|true"],
            capture_output=True, text=True, cwd=self.dir, timeout=600)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("setoption name Careful value ", done.stdout)
        with open(os.path.join(self.dir, "bayes_state.json")) as f:
            state = json.load(f)
        self.assertEqual([sum(o[3]) for o in state["observations"]], [2, 2])
        refused = subprocess.run(
            [sys.executable, os.path.join(ROOT, "spsa", "bayes.py"), "--engine", engine]
            + ["--param", "Margin,0,100"] * 9, capture_output=True, text=True, cwd=self.dir, timeout=60)
        self.assertEqual(refused.returncode, 2)
        self.assertIn("at most 8", refused.stderr)


class Help(unittest.TestCase):
    STATE = {"params": [{"name": "A", "min": 0, "max": 10, "start": 5}, {"name": "B", "min": 0, "max": 10, "start": 5}],
             "observations": [[[2, 3], 0.4, 32], [[8, 7], 0.6, 32]]}

    def view(self, texts):
        with Temporary() as folder:
            put(folder, "bayes_x.json", json.dumps(self.STATE))
            if texts is not None:
                put(folder, "bayes_x.help.json", texts)
            found = bayesview.Views(folder).state(100.0)
        self.assertEqual(len(found), 1)
        return found[0]

    def test_bayes6_texts_of_the_help_file(self):
        shown = self.view(json.dumps({"A": {"de": "Wert A", "en": "Value A"}, "": {"de": "Zum Lauf"}}))
        self.assertEqual(shown["help"], {"de": "Zum Lauf"})
        self.assertEqual(shown["params"][0]["help"], {"de": "Wert A", "en": "Value A"})
        self.assertNotIn("help", shown["params"][1])

    def test_bayes6_no_or_unreadable_help_file(self):
        for texts in (None, "{", "[1]", json.dumps({"A": "no languages", "B": {"de": 3}})):
            shown = self.view(texts)
            self.assertNotIn("help", shown)
            self.assertEqual([c for c in shown["params"] if "help" in c], [], texts)


class MethodHelp(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node") and subprocess.run(
        ["node", "-e", "require('playwright')"], capture_output=True).returncode == 0, "Node with Playwright is not installed")
    def test_page8_help_of_sprt_and_spsa(self):
        here = os.path.dirname(os.path.abspath(__file__))
        done = subprocess.run(["node", os.path.join(here, "methodhelp_browser.js")], capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()
