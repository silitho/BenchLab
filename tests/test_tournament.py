"""Acceptance tests of the round robin and the tournament page (SPEC SPRT-16 and TOURN)."""

import json
import os
import shutil
import subprocess
import sys
import unittest

from test_benchlab import PYTHON, ROOT, SPRT, Folder, put

sys.path.insert(0, os.path.join(ROOT, "watch"))
import analysis  # noqa: E402
import server  # noqa: E402
import tournament  # noqa: E402

# A beats B twice, draws with C twice; B beats C once and draws once.
GAMES = [("A", "B", "1-0"), ("B", "A", "0-1"), ("A", "C", "1/2-1/2"), ("C", "A", "1/2-1/2"),
         ("B", "C", "1-0"), ("C", "B", "1/2-1/2")]


class Table(unittest.TestCase):
    def test_tourn2_standings_of_a_round_robin(self):
        out = tournament.table(GAMES, ["C", "B", "A", "D"])
        self.assertEqual([(p["id"], p["points"], p["wins"], p["draws"], p["losses"]) for p in out["players"]],
                         [("A", 3, 2, 2, 0), ("C", 1.5, 0, 3, 1), ("B", 1.5, 1, 1, 2), ("D", 0, 0, 0, 0)])
        a, c, b, d = out["players"]
        self.assertEqual((a["games"], a["score"], d["score"]), (4, 75.0, None))
        # Sonneborn-Berger: C drew twice with A (1 x 3) and took 0.5 of 2 from B (0.5 x 1.5).
        self.assertEqual((c["sb"], b["sb"]), (3.75, 2.25))

    def test_tourn2_gauntlet_puts_the_engine_under_test_first(self):
        games = [("new", "x", "0-1"), ("new", "y", "1-0"), ("y", "new", "0-1")]
        out = tournament.table(games, ["new", "x", "y"], seed="new")
        self.assertEqual([p["id"] for p in out["players"]], ["new", "x", "y"])

    def test_tourn3_crosstable(self):
        out = tournament.table(GAMES, ["A", "B", "C"])
        order = [p["id"] for p in out["players"]]
        cell = out["cells"][order.index("A")][order.index("B")]
        self.assertEqual(cell, {"points": 2, "games": [[1, "w"], [1, "b"]]})
        self.assertIsNone(out["cells"][0][0])

    def test_tourn6_figures_of_the_engine_under_test(self):
        tally = analysis.Tally("A")
        for n, (white, black, result) in enumerate(GAMES):
            tally.add({"tags": {"White": white, "Black": black, "Result": result, "Round": str(n // 2)},
                       "text": result, "plies": 40})
        stats = tally.statistics()
        self.assertEqual((stats["games"], stats["wins"], stats["draws"], stats["losses"]), (4, 2, 2, 0))
        self.assertEqual((tally.played, stats["pairs"]), (6, 2))


class RoundRobin(Folder):
    def setUp(self):
        super().setUp()
        for name, engine in (("new", "Mine"), ("a", "Alpha"), ("b", "Beta")):
            os.chmod(put(self.dir, name, '#!%s\nprint("id name %s\\nuciok")\n' % (PYTHON, engine)), 0o755)
        os.chmod(put(self.dir, "fastchess", "#!%s\n" % PYTHON), 0o755)

    def start(self, *extra):
        return self.run_tool(SPRT, "start", "--new", "new", "--opponent", "a", "--fastchess", "./fastchess",
                             "--dry-run", "--name", "t", "--round-robin", *extra)

    def folder(self):
        (run,) = os.listdir(os.path.join(self.dir, "runs"))
        return os.path.join(self.dir, "runs", run)

    def play(self, pairs):
        """pairs of finished games as fastchess reports them and stores them."""
        output, pgn = "", ""
        for n, (white, black, result) in enumerate(pairs, 1):
            output += "Finished game %d (%s vs %s): %s {x}\n" % (n, white, black, result)
            pgn += '[White "%s"]\n[Black "%s"]\n[Result "%s"]\n\n1. e4 e5 %s\n\n' % (white, black, result, result)
        put(self.folder(), "output.txt", output)
        put(self.folder(), "games.pgn", pgn)

    GAMES = [("new", "opp1", "1-0"), ("opp1", "new", "0-1"), ("new", "opp2", "1/2-1/2"),
             ("opp2", "new", "1/2-1/2"), ("opp1", "opp2", "1-0"), ("opp2", "opp1", "1/2-1/2")]

    def test_sprt16_round_robin(self):
        self.assertEqual(self.start("--games", "12").returncode, 2)  # one opponent only
        self.assertEqual(self.start("--opponent", "b").returncode, 2)  # no --games
        self.assertEqual(self.start("--opponent", "b", "--games", "4").returncode, 2)  # too few for 3 pairings
        done = self.start("--opponent", "b", "--games", "6")
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(os.path.join(self.folder(), "state.json"), encoding="utf-8") as f:
            cfg = json.load(f)
        self.assertEqual((cfg["type"], cfg["rounds"], cfg["games"]), (0, 1, 2))
        self.play(self.GAMES[:4])
        self.assertEqual(self.run_tool(SPRT, "status").returncode, 3)  # new is through, the others not
        self.play(self.GAMES)
        done = self.run_tool(SPRT, "status")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("match of 6 games", done.stdout)
        self.assertIn("1. Mine: 3 points from 4 games, +2 =2 -0, 75.0 %", done.stdout)

    def state(self):
        with open(os.path.join(self.folder(), "state.json"), encoding="utf-8") as f:
            return json.load(f)

    def tournament(self, *args):
        return self.run_tool(SPRT, "tournament", *args, "--fastchess", "./fastchess", "--dry-run")

    def test_sprt17_tournament_with_the_engines_only(self):
        self.assertEqual(self.tournament("new", "a").returncode, 2)  # a match of two is no tournament
        done = self.tournament("new", "a", "b")
        self.assertEqual(done.returncode, 0, done.stderr)
        cfg = self.state()
        self.assertEqual((cfg["type"], cfg["rounds"], cfg["games"], cfg["sprt"]["enabled"]), (0, 50, 2, False))
        self.assertEqual([e["name"] for e in cfg["engines"]], ["new", "opp1", "opp2"])
        self.assertTrue(os.path.basename(self.folder()).startswith("tournament_"))

    def test_sprt17_gauntlet_games_and_options(self):
        done = self.tournament("new", "a", "b", "--gauntlet", "--games", "8", "--tc", "10+0.1", "--name", "cup")
        self.assertEqual(done.returncode, 0, done.stderr)
        cfg = self.state()
        self.assertEqual((cfg["type"], cfg["rounds"]), (1, 2))
        self.assertEqual(cfg["engines"][0]["limit"]["tc"]["time"], 10000)
        self.assertTrue(os.path.basename(self.folder()).startswith("cup_"))

    def test_sprt17_gauntlet_default_and_programs_on_the_path(self):
        os.mkdir(os.path.join(self.dir, "bin"))
        for name in ("x", "y", "z"):
            shutil.copy2(os.path.join(self.dir, "a"), os.path.join(self.dir, "bin", "engine-" + name))
        env = dict(os.environ, PATH=os.path.join(self.dir, "bin") + os.pathsep + os.environ["PATH"])
        done = self.run_tool(SPRT, "tournament", "engine-x", "engine-y", "engine-z", "--gauntlet", "--dry-run",
                             "--fastchess", "./fastchess", env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.state()["rounds"], 50)  # 100 games against each of the two

    def watch(self):
        class Arguments:
            root = self.dir
            cache = queue = bot_log = bot_pgn = ordo = events = config = None
        return server.Watch(Arguments, server.benchlab_config.load(None, self.dir))

    def test_tourn1_and_4_page_data(self):
        self.assertEqual(json.loads(self.watch().tournaments()), {"list": [], "tournament": None})
        self.assertEqual(self.start("--opponent", "b", "--games", "12", "--title", "Cup").returncode, 0)
        self.play(self.GAMES)
        data = json.loads(self.watch().tournaments("", "en"))
        self.assertEqual([r["title"] for r in data["list"]], ["Cup"])
        t = data["tournament"]
        self.assertEqual((t["kind"], t["played"], t["total"], t["running"], t["now"]),
                         ("roundrobin", 6, 12, False, []))
        self.assertEqual([p["name"] for p in t["players"]], ["Mine", "Beta", "Alpha"])
        self.assertEqual(t["cells"][0][1]["points"], 1)
        # WATCH-39: the finished games to replay, newest first
        self.assertEqual([g["n"] for g in t["games"]], [5, 4, 3, 2, 1, 0])
        # A match of two is not a tournament.
        shutil.rmtree(os.path.join(self.dir, "runs"))
        put(self.dir, "match.pgn", '[White "x"]\n[Black "y"]\n[Result "1-0"]\n\n1. e4 1-0\n\n')
        self.assertEqual(json.loads(self.watch().tournaments())["list"], [])

    @unittest.skipUnless(shutil.which("node") and subprocess.run(
        ["node", "-e", "require('playwright')"], capture_output=True).returncode == 0, "Node with Playwright is not installed")
    def test_tourn11_help_behind_sb(self):
        here = os.path.dirname(os.path.abspath(__file__))
        done = subprocess.run(["node", os.path.join(here, "sbhelp_browser.js")], capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()
