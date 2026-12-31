"""Acceptance tests of docs/SPEC.md SPRT-18, SPRT-19 and WATCH-37."""

import json
import os
import sys
import unittest

from test_benchlab import PYTHON, ROOT, SPRT, Folder, put
from test_losses import game

sys.path[:0] = [os.path.join(ROOT, "watch"), os.path.join(ROOT, "sprt")]
import adjudication  # noqa: E402
import losses  # noqa: E402
import sources  # noqa: E402

LOSSES = os.path.join(ROOT, "watch", "losses.py")


class Clocks(Folder):
    def setUp(self):
        super().setUp()
        for name in ("new", "base", "fastchess"):
            os.chmod(put(self.dir, name, '#!%s\nprint("id name Stub 1\\nuciok")\n' % PYTHON), 0o755)

    def start(self, *extra):
        return self.run_tool(SPRT, "start", "--new", "new", "--base", "base", "--fastchess", "./fastchess",
                             "--dry-run", "--name", "t", "--no-scale", *extra)

    def config(self):
        (run,) = os.listdir(os.path.join(self.dir, "runs"))
        with open(os.path.join(self.dir, "runs", run, "state.json"), encoding="utf-8") as f:
            return json.load(f)

    def clocks(self):
        return [(e["limit"]["tc"]["time"], e["limit"]["tc"]["increment"], e["limit"]["tc"]["fixed_time"])
                for e in self.config()["engines"]]

    def test_sprt18_each_side_its_own_clock(self):
        done = self.start("--tc", "6+0.06", "--new-tc", "12+0.12")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.clocks(), [(12000, 120, 0), (6000, 60, 0)])

    def test_sprt18_fixed_time_per_move(self):
        done = self.start("--tc", "st=0.5", "--base-tc", "st=0.25")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.clocks(), [(0, 0, 500), (0, 0, 250)])

    def test_sprt18_refusals(self):
        for extra in (["--tc", "st=0"], ["--new-tc", "5"], ["--new-tc", "1+0", "--ltc", "10+0.1"]):
            with self.subTest(extra=extra):
                self.assertEqual(self.start(*extra).returncode, 2)

    def test_sprt19_rules_go_to_fastchess(self):
        done = self.start("--resign", "4,500", "--draw", "off")
        self.assertEqual(done.returncode, 0, done.stderr)
        cfg = self.config()
        self.assertEqual((cfg["resign"]["enabled"], cfg["resign"]["move_count"], cfg["resign"]["score"]),
                         (True, 4, 500))
        self.assertFalse(cfg["draw"]["enabled"])

    def test_sprt19_refusals(self):
        for extra in (["--resign", "3"], ["--draw", "1,2"], ["--no-adjudication", "--resign", "3,600"]):
            with self.subTest(extra=extra):
                self.assertEqual(self.start(*extra).returncode, 2)


def finished(result, scores, termination="normal"):
    """A game in fastchess's PGN with one score per half move, each from the mover's view."""
    sans = ("e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "d3", "d6")
    moves = " ".join("%s {%+.2f/10 0.1s}" % (san, v) for san, v in zip(sans, scores))
    return ('[White "new"]\n[Black "base"]\n[Result "%s"]\n[Termination "%s"]\n\n%s %s\n\n'
            % (result, termination, moves, result))


class Trial(Folder):
    def replay(self, *games, resign=(2, 500), draw=None):
        path = put(self.dir, "games.pgn", "".join(games))
        source = sources.PgnFile(path)
        source.update()
        return adjudication.replay(source.games, resign, draw)

    def test_sprt19_trial_counts_wrong_endings(self):
        winning = [6, -6, 6, -6, 6, -6]
        found = self.replay(finished("1-0", winning), finished("0-1", winning))
        self.assertEqual((found["games"], found["ended"], found["wrong"], found["saved"]), (2, 2, 1, 4))

    def test_sprt19_trial_needs_both_engines(self):
        self.assertEqual(self.replay(finished("1-0", [6, 0, 6, 0, 6, 0]))["ended"], 0)

    def test_sprt19_trial_leaves_out_games_ended_early(self):
        found = self.replay(finished("1-0", [6, -6], "adjudication"))
        self.assertEqual((found["games"], found["skipped"]), (0, 1))

    def test_sprt19_command(self):
        put(self.dir, "games.pgn", finished("0-1", [6, -6, 6, -6, 6, -6]))
        done = self.run_tool(SPRT, "adjudication", "games.pgn", "--resign", "2,500", "--draw", "off")
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn("Another result than the game really had: 1", done.stdout)


class AgainQapla(Folder):
    """WATCH-37 with --qapla, a stub in place of qapla-engine-tester: it sees the bot (White) fine until move 2."""

    def setUp(self):
        super().setUp()
        stub = ('#!%s\nimport sys\n'
                'source = next(a[4:] for a in sys.argv if a.startswith("pgn="))\n'
                'target = next(a[5:] for a in sys.argv if a.startswith("file="))\n'
                'key = [l for l in open(source) if l.startswith("[BenchLabKey")][0]\n'
                'open(target, "w").write(\'[Result "0-1"]\\n\' + key + "\\n"\n'
                '    "1. e4 {+0.20/9 0.1s (e2e4)} e5 {+0.10/9 0.1s} 2. Nf3 {-0.30/9 0.1s (d2d4)} Nc6 {+3.00/9 0.1s}\\n"\n'
                '    "3. Bc4 {-3.10/9 0.1s} Bc5 {+3.20/9 0.1s} 0-1\\n")\n'
                'open(%r, "a").write("x")\n') % (PYTHON, os.path.join(self.dir, "calls"))
        for name, text in (("qapla", stub), ("engine", "")):
            os.chmod(put(self.dir, name, text), 0o755)
        self.pgn = put(self.dir, "games.pgn", game("Bot", "A", "0-1", [0.2, -2.0, -5.0, -5.0]))

    def analyse(self):
        return self.run_tool(LOSSES, "games.pgn", "--account", "Bot", "--analyse", "engine", "--qapla", "./qapla")

    def test_watch37_turning_move_of_the_analysis(self):
        done = self.analyse()
        self.assertEqual(done.returncode, 0, done.stderr)
        source = sources.PgnFile(self.pgn)
        source.update()
        data = losses.report(source.games, "Bot", losses.load_analysis(losses.analysis_file(self.pgn)))
        deep = data["rows"][0]["deep"]
        self.assertEqual((deep["move"], deep["san"], deep["best"]), (2, "Nf3", "d4"))
        self.assertEqual(data["analysed"], 1)

    def test_watch37_only_missing_games_are_computed(self):
        self.analyse()
        self.analyse()
        with open(os.path.join(self.dir, "calls")) as f:
            self.assertEqual(f.read(), "x")

    def test_watch37_missing_tool(self):
        os.remove(os.path.join(self.dir, "qapla"))
        self.assertEqual(self.analyse().returncode, 2)


class Again(Folder):
    """WATCH-37 without qapla: a stub engine that sees the bot (White) fine until its second move and
    writes down what it was asked."""

    def setUp(self):
        super().setUp()
        stub = ('#!%s\nimport sys\n'
                'log = open(%r, "a")\n'
                'ply = 0\n'
                'for line in sys.stdin:\n'
                '    log.write(line)\n'
                '    words = line.split()\n'
                '    if words[0] == "uci":\n'
                '        print("id name Stub\\noption name Hash type spin default 16 min 1 max 512\\n"\n'
                '              "option name OwnBook type check default true\\nuciok")\n'
                '    elif words[0] == "isready":\n'
                '        print("readyok")\n'
                '    elif words[0] == "position":\n'
                '        ply = len(words) - words.index("moves") - 1 if "moves" in words else 0\n'
                '    elif words[0] == "go":\n'
                '        print("info depth 9 score cp %%d pv a2a3" %% (20, 10, -30, 300, -310, 320, -330, 340)[ply])\n'
                '        print("info depth 10 score cp 0 upperbound")\n'
                '        print("bestmove " + ("d2d4" if ply == 2 else "a2a3"))\n'
                '    elif words[0] == "quit":\n'
                '        break\n'
                '    sys.stdout.flush()\n') % (PYTHON, os.path.join(self.dir, "asked"))
        os.chmod(put(self.dir, "engine", stub), 0o755)
        self.pgn = put(self.dir, "games.pgn", game("Bot", "A", "0-1", [0.2, -2.0, -5.0, -5.0]))

    def analyse(self):
        return self.run_tool(LOSSES, "games.pgn", "--account", "Bot", "--analyse", "engine", "--movetime", "10")

    def asked(self):
        with open(os.path.join(self.dir, "asked")) as f:
            return f.read().splitlines()

    def test_watch37_from_the_last_move_back_with_one_hash(self):
        done = self.analyse()
        self.assertEqual(done.returncode, 0, done.stderr)
        asked = self.asked()
        plies = [len(x.split(" moves ")[1].split()) if " moves " in x else 0
                 for x in asked if x.startswith("position")]
        self.assertGreater(len(plies), 2)
        self.assertEqual(plies, sorted(plies, reverse=True))
        self.assertEqual(plies[-1], 0)
        self.assertEqual(sum(x == "ucinewgame" for x in asked), 1)
        self.assertIn("setoption name OwnBook value false", asked)

    def test_watch37_turning_move_without_qapla(self):
        done = self.analyse()
        self.assertEqual(done.returncode, 0, done.stderr)
        source = sources.PgnFile(self.pgn)
        source.update()
        data = losses.report(source.games, "Bot", losses.load_analysis(losses.analysis_file(self.pgn)))
        deep = data["rows"][0]["deep"]
        self.assertEqual((deep["move"], deep["san"], deep["best"]), (2, "Nf3", "d4"))

    def test_watch37_a_second_call_computes_nothing(self):
        self.analyse()
        first = self.asked()
        self.assertEqual(self.analyse().returncode, 0)
        self.assertEqual(self.asked(), first)

    def test_watch37_engine_that_ends(self):
        put(self.dir, "engine", "#!/bin/sh\nexit 1\n")
        done = self.analyse()
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertIn("ERROR", done.stderr)


if __name__ == "__main__":
    unittest.main()
