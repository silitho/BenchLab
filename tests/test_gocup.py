"""Acceptance tests of the Go tournaments and of the form's Go side (SPEC GOCUP, FORM-7, FORM-8)."""

import glob
import json
import os
import subprocess
import sys
import time
import unittest

from test_benchlab import PYTHON, ROOT, Folder, put

sys.path.insert(0, os.path.join(ROOT, "watch"))
sys.path.insert(0, os.path.join(ROOT, "sprt"))
import gocup  # noqa: E402
import newrun  # noqa: E402
import server  # noqa: E402

GOMATCH = os.path.join(ROOT, "sprt", "gomatch.py")
# Stands in for sigo-match: plays a pair of games, the engine with the earlier name wins (with
# FAKE_JIGO every game is a jigo, with FAKE_FAIL it ends without a result, with FAKE_ONE after one game).
SIGO_MATCH = '''#!%s
import json, os, sys, time
a = sys.argv
if os.environ.get("FAKE_FAIL"):
    sys.exit("no such engine")
names = [w[5:] for w in a if w.startswith("name=")]
get = lambda n: a[a.index(n) + 1]
events = open(get("--events"), "a")
def say(**e):
    events.write(json.dumps(e, separators=(",", ":")) + "\\n")
    events.flush()
say(type="start", engines=names)
os.makedirs(get("--sgf"), exist_ok=True)
for number, (black, white) in enumerate((names, names[::-1]), 1):
    if number == 2 and os.environ.get("FAKE_ONE"):
        time.sleep(60)
    say(type="game_start", game=number, black=black, white=white, opening=["E5"])
    say(type="move", game=number, ply=2, color="w", move="C3", seconds=0.1)
    winner, result = ("b", "B+1.5") if black < white else ("w", "W+R")
    if os.environ.get("FAKE_JIGO"):
        winner, result = None, "0"
    say(type="game_end", game=number, black=black, white=white, result=result, winner=winner, moves=2)
    with open(os.path.join(get("--sgf"), "%%06d.sgf" %% number), "w") as f:
        f.write("(;PB[%%s]PW[%%s]RE[%%s];B[ee])\\n" %% (black, white, result))
''' % PYTHON


def program(folder, name, text):
    path = os.path.join(folder, name)
    put(folder, name, text)
    os.chmod(path, 0o755)
    return path


class GoCup(Folder):
    def setUp(self):
        super().setUp()
        self.match = program(self.dir, "sigo-match", SIGO_MATCH)
        put(self.dir, "benchlab.ini", "[paths]\nsigo_match = %s\n" % self.match)
        for name in ("a", "b", "c", "d"):
            os.makedirs(os.path.join(self.dir, "engines", "go"), exist_ok=True)
            program(os.path.join(self.dir, "engines", "go"), name, "#!/bin/sh\n")

    def tournament(self, *args, names="abcd", env=None):
        engines = [os.path.join("engines", "go", n) for n in names]
        return subprocess.run([sys.executable, GOMATCH, "tournament"] + engines + list(args), cwd=self.dir,
                              capture_output=True, text=True, env=dict(os.environ, **(env or {})))

    def run_folder(self):
        return glob.glob(os.path.join(self.dir, "runs", "*"))[0]

    def wait(self, condition, seconds=30):
        end = time.time() + seconds
        while not condition():
            self.assertLess(time.time(), end)
            time.sleep(0.1)

    def finished(self):
        path = os.path.join(self.run_folder(), "events.ndjson")
        self.wait(lambda: os.path.isfile(path) and '"finished"' in open(path).read())

    def watch(self):
        class Arguments:
            root = self.dir
            cache = queue = bot_log = bot_pgn = ordo = events = config = None
        return server.Watch(Arguments, server.benchlab_config.load(None, self.dir))

    def page(self):
        watch = self.watch()
        return watch, json.loads(watch.tournaments(lang="en", game="go"))["tournament"]

    def test_gocup6_rules_set_komi_and_are_told_to_the_engines(self):
        seen = os.path.join(self.dir, "rules.txt")
        text = SIGO_MATCH.replace("names = [", 'open(%r, "a").write(os.environ.get("BENCHLAB_GO_RULES", "-") + "\\n")\nnames = [' % seen, 1)
        program(self.dir, "sigo-match", text)
        for rules, komi, extra in (("japanese", "6.5", []), ("new-zealand", "7", []), ("korean", "0.5", ["--komi", "0.5"]),
                                   ("chinese", "7.5", None)):
            p = self.tournament("--dry-run", "--name", rules, *([] if extra is None else ["--rules", rules] + extra))
            self.assertEqual(p.returncode, 0, p.stderr)
            command = json.load(open(glob.glob(os.path.join(self.dir, "runs", rules + "_*", "run.json"))[0]))["sigo"]
            self.assertEqual((command[command.index("--rules") + 1], command[command.index("--komi") + 1]), (rules, komi))
        self.assertNotEqual(self.tournament("--dry-run", "--rules", "ing").returncode, 0)
        p = self.tournament("--knockout", "--rules", "japanese", "--name", "cup")
        self.assertEqual(p.returncode, 0, p.stderr)
        path = os.path.join(glob.glob(os.path.join(self.dir, "runs", "cup_*"))[0], "events.ndjson")
        self.wait(lambda: os.path.isfile(path) and '"finished"' in open(path).read())
        self.assertEqual(set(open(seen).read().split()), {"japanese"})

    def test_gocup1_round_robin_and_gauntlet_are_one_sigo_match(self):
        for flag, kind in ((None, "roundrobin"), ("--gauntlet", "gauntlet")):
            p = self.tournament("--dry-run", "--games", "4", "--name", kind, *([flag] if flag else []))
            self.assertEqual(p.returncode, 0, p.stderr)
            info = json.load(open(glob.glob(os.path.join(self.dir, "runs", kind + "_*", "run.json"))[0]))
            command = info["sigo"]
            self.assertEqual(command[command.index("--tournament") + 1], kind)
            self.assertEqual(command[command.index("--rounds") + 1], "2")
            self.assertNotIn("cup", info)
            self.assertFalse(glob.glob(os.path.join(self.dir, "runs", kind + "_*", "output.txt")))

    def test_gocup1_games_are_even(self):
        for args in (("--games", "3"), ("--knockout", "--games", "1"), ("--swiss", "2", "--games", "1")):
            p = self.tournament("--dry-run", *args)
            self.assertEqual(p.returncode, 2)
            self.assertIn("even", p.stderr)

    def test_gocup2_knockout(self):
        p = self.tournament("--knockout", "--games", "2")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.finished()
        watch, t = self.page()
        self.assertEqual((t["game"], t["kind"], t["winner"], t["done"]), ("go", "knockout", "a", True))
        self.assertEqual(t["played"], 6)  # three matches of two games
        self.assertEqual([len(r["matches"]) for r in t["rounds"]], [2, 1])
        self.assertTrue(t["sgf"])
        self.assertIn("B+1.5", [g["result"] for g in t["games"]])
        # GOCUP-4: both colours, every game can be replayed and downloaded
        final = t["rounds"][1]["matches"][0]["games"]
        self.assertEqual({(g["white"], g["black"]) for g in final}, {("a", "b"), ("b", "a")})
        replay = json.loads(watch.game(t["id"], t["games"][0]["n"], "en"))
        self.assertTrue(replay["go"])
        self.assertEqual(watch.sgf(t["id"])[1].count(b"(;"), 6)
        self.assertEqual(watch.sgf(t["id"], t["games"][0]["n"])[1].count(b"(;"), 1)

    def test_gocup2_swiss_and_jigo(self):
        p = self.tournament("--swiss", "3", env={"FAKE_JIGO": "1"})
        self.assertEqual(p.returncode, 0, p.stderr)
        self.finished()
        _, t = self.page()
        self.assertEqual((t["kind"], t["done"], t["played"]), ("swiss", True, 12))
        self.assertEqual({row["draws"] for row in t["table"]}, {6})

    def test_gocup2_openings_differ(self):
        p = self.tournament("--swiss", "3", "--dry-run")
        self.assertEqual(p.returncode, 0, p.stderr)
        info = json.load(open(os.path.join(self.run_folder(), "run.json")))
        state = gocup.progress(info["cup"], {})
        self.assertEqual(len({x[5] for x in state["pending"]}), len(state["pending"]) // 2)

    def test_gocup3_stop_and_continue_play_no_finished_game_again(self):
        names = "abc"
        p = self.tournament("--swiss", "1", "--concurrency", "1", names=names, env={"FAKE_ONE": "1"})
        self.assertEqual(p.returncode, 0, p.stderr)
        folder = self.run_folder()
        results = os.path.join(folder, "results.ndjson")
        self.wait(lambda: os.path.isfile(results))
        for action in ("stop", "resume"):
            q = subprocess.run([sys.executable, GOMATCH, action, folder], cwd=self.dir, capture_output=True, text=True)
            self.assertEqual(q.returncode, 0, q.stderr)
        self.finished()
        games = [json.loads(line) for line in open(results)]
        self.assertEqual(sorted((g["r"], g["m"], g["g"]) for g in games), [(1, 1, 1), (1, 1, 2)])
        self.assertEqual(len({g["n"] for g in games}), 2)
        ended = [line for line in open(os.path.join(folder, "events.ndjson")) if '"game_end"' in line]
        self.assertEqual(len(ended), 2)

    def test_gocup3_no_result_is_an_error(self):
        p = self.tournament("--knockout", env={"FAKE_FAIL": "1"})
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn("no result", p.stderr)

    def test_gocup5_games_count_for_the_ratings(self):
        self.assertEqual(self.tournament("--knockout", "--games", "2").returncode, 0)
        self.finished()
        watch = self.watch()
        run = watch.go.get(next(iter(watch.go.find())))
        self.assertEqual(sum(run.rated().values()), 6)

    def form(self, **values):
        data = {"game": "go", "kind": "knockout", "name": "cup", "games": "2", "tc": "st=1", "concurrency": "2",
                "engines": [{"name": n} for n in "abc"], "size": "13", "komi": "6,5"}
        data.update(values)
        config = server.benchlab_config.load(None, self.dir)
        return newrun.create(self.dir, config, os.path.join(self.dir, "benchlab.ini"), data, False)

    def test_form7_separate_engine_folders(self):
        program(os.path.join(self.dir, "engines"), "loose", "#!/bin/sh\n")
        os.makedirs(os.path.join(self.dir, "engines", "chess"))
        program(os.path.join(self.dir, "engines", "chess"), "stock", "#!/bin/sh\n")
        config = server.benchlab_config.load(None, self.dir)
        offered = newrun.options(self.dir, config)
        self.assertEqual(offered["engines"], ["loose", "stock"])
        self.assertEqual(offered["go"]["engines"], ["a", "b", "c", "d"])
        program(os.path.join(self.dir, "engines", "chess"), "loose", "#!/bin/sh\n")
        self.assertEqual(newrun.engine_files(self.dir, config)["loose"],
                         os.path.join(self.dir, "engines", "chess", "loose"))
        out = self.form(engines=[{"name": n} for n in ("a", "b", "stock")])
        self.assertFalse(out["done"])

    def test_form8_go_tournament_from_the_form(self):
        out = self.form(engines=[{"name": "a", "tc": "st=5"}, {"name": "b"}, {"name": "c"}])
        self.assertTrue(out["done"], out)
        info = json.load(open(os.path.join(self.dir, out["run"], "run.json")))
        command = " ".join(info["sigo"])
        for wanted in ("--size 13", "--komi 6.5", "--rules chinese", "--time 0,1,1", "tc=0,5,1"):
            self.assertIn(wanted, command)
        self.assertEqual(info["cup"]["kind"], "knockout")

    def test_form8_wrong_values_are_named(self):
        for values in ({"games": "3"}, {"size": "11"}, {"komi": "x"}, {"tc": "10+0.1"}, {"openings": "../x.sgf"},
                       {"engines": [{"name": "a"}, {"name": "b"}]}, {"kind": "swiss", "rounds": "3"}):
            out = self.form(**values)
            self.assertFalse(out["done"], values)
            self.assertTrue(out["message"]["de"] and out["message"]["en"])


if __name__ == "__main__":
    unittest.main()
