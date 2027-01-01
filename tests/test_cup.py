"""Acceptance tests of knockout and Swiss tournaments, the settings per engine, openings from a Polyglot
book and the form "New tournament" (SPEC KO, SWISS, SET, OPEN, FORM and TOURN-8 to 10)."""

import json
import os
import struct
import sys
import threading
import unittest
import unittest.mock
import urllib.error
import urllib.request
from types import SimpleNamespace

from test_benchlab import PYTHON, ROOT, SPRT, Folder, benchlab_config, put

sys.path.insert(0, os.path.join(ROOT, "watch"))
sys.path.insert(0, os.path.join(ROOT, "sprt"))
import chessmini  # noqa: E402
import cup  # noqa: E402
import cupplan  # noqa: E402
import newrun  # noqa: E402
import polyglot  # noqa: E402
import queuerun  # noqa: E402
import server  # noqa: E402

# A stand-in for fastchess that plays one game: the engine with the earlier name in FAKE_ORDER wins,
# without FAKE_ORDER every game is a draw.
FASTCHESS = '''#!%s
import json, os, subprocess, sys
state = sys.argv[sys.argv.index("-config") + 1].split("=", 1)[1]
cfg = json.load(open(state))
white, black = (e["name"] for e in cfg["engines"])
def title(e):
    out = subprocess.run([e["cmd"]], input="uci\\nquit\\n", capture_output=True, text=True).stdout
    return out.split("id name ")[1].splitlines()[0]
names = [title(e) for e in cfg["engines"]]
order = os.environ.get("FAKE_ORDER", "").split(",")
result = "1/2-1/2"
if order[0]:
    result = "1-0" if order.index(names[0]) < order.index(names[1]) else "0-1"
opening = open(cfg["opening"]["file"]).read().strip()
print("Started game 1 of 1 (%%s vs %%s)" %% (white, black))
with open(cfg["pgn"]["file"], "a") as f:
    f.write('[Event "x"]\\n[Round "1"]\\n[White "%%s"]\\n[Black "%%s"]\\n[Result "%%s"]\\n[FEN "%%s"]\\n\\n1. e4 %%s\\n\\n'
            %% (white, black, result, opening, result))
print("Finished game 1 (%%s vs %%s): %%s {x}" %% (white, black, result))
''' % PYTHON

ENGINE = '''#!%s
print("id name %s\\noption name Hash type spin default 16 min 1 max 512\\n"
      "option name Threads type spin default 1 min 1 max 4\\n%s\\nuciok")
'''
BOOK_OPTIONS = "option name OwnBook type check default false\\noption name BookFile type string default x"


def plan(kind, players, games, rounds=0):
    return {"kind": kind, "seeds": ["p%d" % i for i in range(1, players + 1)], "games": games, "rounds": rounds}


def play(p, decide):
    """Plays a tournament out; decide(white, black) gives the result. Returns (state, results)."""
    results = {}
    while True:
        state = cupplan.progress(p, results)
        if state["done"] or not state["pending"]:
            return state, results
        for r, m, g, white, black, _ in state["pending"]:
            results[r, m, g] = (white, black, decide(white, black))


def best_wins(white, black):
    return "1-0" if int(white[1:]) < int(black[1:]) else "0-1"


def drawn(white, black):
    return "1/2-1/2"


def pairs(state, r):
    return [{m["a"], m["b"]} for m in state["rounds"][r - 1]["matches"] if m["b"]]


class Knockout(unittest.TestCase):
    def test_ko2_usual_draw_and_byes(self):
        state = cupplan.progress(plan("knockout", 5, 4), {})
        first = state["rounds"][0]["matches"]
        self.assertEqual([m["winner"] for m in first if m["by"] == "bye"], ["p1", "p2", "p3"])
        self.assertEqual(pairs(state, 1), [{"p4", "p5"}])
        state, _ = play(plan("knockout", 8, 2), best_wins)
        self.assertEqual(pairs(state, 1), [{"p1", "p8"}, {"p4", "p5"}, {"p2", "p7"}, {"p3", "p6"}])
        self.assertEqual(pairs(state, 3), [{"p1", "p2"}])  # they can only meet in the final

    def test_ko3_all_games_both_colours_and_the_higher_seed_after_three_tie_breaks(self):
        state, results = play(plan("knockout", 2, 4), best_wins)
        games = state["rounds"][0]["matches"][0]["games"]
        self.assertEqual(len(games), 4)  # all of them, although decided after three
        self.assertEqual([g["white"] for g in games], ["p1", "p2", "p1", "p2"])
        state, results = play(plan("knockout", 2, 4), drawn)
        match = state["rounds"][0]["matches"][0]
        self.assertEqual((len(match["games"]), match["winner"], match["by"]), (10, "p1", "seed"))
        # two games on each opening, a new opening for each pair
        openings = [g["opening"] for g in match["games"]]
        self.assertEqual([openings.count(o) for o in sorted(set(openings))], [2] * 5)

    def test_ko3_tie_break_decides(self):
        p = plan("knockout", 2, 2)
        results = {(1, 1, 1): ("p1", "p2", "1/2-1/2"), (1, 1, 2): ("p2", "p1", "1/2-1/2"),
                   (1, 1, 3): ("p1", "p2", "0-1"), (1, 1, 4): ("p2", "p1", "1/2-1/2")}
        match = cupplan.progress(p, results)["rounds"][0]["matches"][0]
        self.assertEqual((match["winner"], match["by"]), ("p2", "tiebreak"))

    def test_ko4_next_round_after_the_round_before(self):
        p = plan("knockout", 4, 2)
        state = cupplan.progress(p, {})
        self.assertEqual({r for r, *_ in state["pending"]}, {1})
        state, _ = play(p, best_wins)
        self.assertEqual((state["winner"], state["done"], len(state["rounds"])), ("p1", True, 2))


class Swiss(unittest.TestCase):
    def test_swiss2_first_round_and_no_rematch(self):
        state, _ = play(plan("swiss", 8, 2, 5), best_wins)
        self.assertEqual(pairs(state, 1), [{"p1", "p5"}, {"p2", "p6"}, {"p3", "p7"}, {"p4", "p8"}])
        # second round: the winners among themselves
        self.assertEqual(pairs(state, 2)[:2], [{"p1", "p3"}, {"p2", "p4"}])
        seen = [pair for r in range(1, 6) for pair in pairs(state, r)]
        self.assertEqual(len(seen), 20)
        self.assertEqual(len({frozenset(p) for p in seen}), 20)

    def test_swiss2_ends_early_without_a_possible_round(self):
        points = {p: 0 for p in "abcd"}
        met = {"a": {"b"}, "b": {"a"}, "c": {"d"}, "d": {"c"}}
        self.assertIsNotNone(cupplan.pairings(list("abcd"), points, met, {}, False))
        met = {"a": {"b", "c", "d"}, "b": {"a"}, "c": {"a"}, "d": {"a"}}
        self.assertIsNone(cupplan.pairings(list("abcd"), points, met, {}, False))

    def test_swiss3_colours(self):
        state, _ = play(plan("swiss", 4, 2, 3), best_wins)
        for r in state["rounds"]:
            for m in r["matches"]:
                self.assertEqual([g["white"] for g in m["games"]], [m["a"], m["b"]])
        for players in (4, 6, 8, 12):
            state, _ = play(plan("swiss", players, 1, players - 1), best_wins)
            for p in ("p%d" % i for i in range(1, players + 1)):
                had = "".join("w" if m["a"] == p else "b" for r in state["rounds"] for m in r["matches"]
                              if p in (m["a"], m["b"]))
                self.assertNotIn("www", had)
                self.assertNotIn("bbb", had)

    def test_swiss4_the_lowest_without_a_bye_sits_out_with_the_points_of_a_won_pairing(self):
        state, _ = play(plan("swiss", 5, 2, 3), best_wins)
        byes = [r["bye"] for r in state["rounds"]]
        self.assertEqual(byes[0], "p5")
        self.assertEqual(len(set(byes)), 3)
        rows = {r["id"]: r for r in state["table"]}
        self.assertEqual(rows["p5"]["points"] - rows["p5"]["wins"] - rows["p5"]["draws"] / 2, 2)

    def test_swiss5_order_and_the_same_draw_from_the_same_results(self):
        p = plan("swiss", 6, 2, 3)
        state, results = play(p, best_wins)
        self.assertEqual(state, cupplan.progress(p, dict(reversed(list(results.items())))))
        keys = [(-r["points"], -r["buchholz"], -r["sb"], -r["wins"], r["id"]) for r in state["table"]]
        self.assertEqual(keys, sorted(keys))
        top = state["table"][0]
        opponents = [(m["a"], m["b"]) for r in state["rounds"] for m in r["matches"] if top["id"] in (m["a"], m["b"])]
        points = {r["id"]: r["points"] for r in state["table"]}
        self.assertEqual(top["buchholz"], sum(points[b if a == top["id"] else a] for a, b in opponents))


def raw(uci):
    square = lambda t: (int(t[1]) - 1) * 8 + ord(t[0]) - 97
    return square(uci[2:4]) | square(uci[:2]) << 6


def book(path, lines):
    """A Polyglot book from {"moves so far": [(move, weight)]}."""
    entries = []
    for moves, found in lines.items():
        board = chessmini.Board()
        for m in moves.split():
            board = board.after(board.from_uci(m))
        entries += [(polyglot.key(board), raw(m), weight, 0) for m, weight in found]
    with open(path, "wb") as f:
        f.write(b"".join(struct.pack(">QHHI", *e) for e in sorted(entries)))
    return path


BOOK = {"": [("e2e4", 10), ("d2d4", 5), ("a2a3", 0)], "e2e4": [("e7e5", 1), ("c7c5", 1)], "d2d4": [("d7d5", 1)]}


class Polyglot(Folder):
    def test_open_keys_of_the_format(self):
        board = chessmini.Board()
        self.assertEqual(polyglot.key(board), 0x463b96181691fc9c)
        for move in ("e2e4", "d7d5"):
            board = board.after(board.from_uci(move))
        self.assertEqual(polyglot.key(board), 0x0756b94461c50fb0)

    def test_open1_and_2_positions(self):
        path = book(os.path.join(self.dir, "b.bin"), BOOK)
        found = polyglot.positions(path, 3, 16, 1)
        self.assertEqual(len({f.split()[0] for f in found}), 3)  # e4 e5, e4 c5, d4 d5; never a3
        self.assertEqual(found, polyglot.positions(path, 3, 16, 1))
        self.assertEqual(len(polyglot.positions(path, 50, 16, 1)), 3)
        self.assertEqual(len(polyglot.positions(path, 50, 1, 1)), 2)
        with self.assertRaises(ValueError):
            polyglot.positions(put(self.dir, "x.bin", "not a book"), 1, 16, 1)
        with self.assertRaises(ValueError):
            polyglot.positions(book(os.path.join(self.dir, "c.bin"), {"e2e4": [("e7e5", 1)]}), 1, 16, 1)


class Tournament(Folder):
    ORDER = "Alpha,Beta,Gamma,Delta"

    def setUp(self):
        super().setUp()
        for name, title, options in (("new", "Gamma", BOOK_OPTIONS), ("a", "Alpha", ""), ("b", "Beta", ""),
                                     ("c", "Delta", BOOK_OPTIONS)):
            os.chmod(put(self.dir, "engines/" + name, ENGINE % (PYTHON, title, options)), 0o755)
        os.chmod(put(self.dir, "fastchess", FASTCHESS), 0o755)
        put(self.dir, "openings.epd", "".join("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 %d\n" % i
                                              for i in range(1, 60)))
        put(self.dir, "benchlab.ini", "[paths]\nfastchess = ./fastchess\nopenings = openings.epd\n")

    def env(self, **more):
        return dict(os.environ, FAKE_ORDER=self.ORDER, **more)

    def tournament(self, *args, engines=("new", "a", "b", "c"), env=None):
        return self.run_tool(SPRT, "tournament", *["engines/" + e for e in engines], "--name", "t", *args,
                             env=env or self.env())

    def folder(self):
        (run,) = os.listdir(os.path.join(self.dir, "runs"))
        return os.path.join(self.dir, "runs", run)

    def read(self, name):
        with open(os.path.join(self.folder(), name), encoding="utf-8") as f:
            return json.load(f) if name.endswith(".json") else f.read()

    def test_ko1_engines_games_and_exclusive_kinds(self):
        for args, engines in ((("--knockout",), ("new", "a")), (("--knockout", "--games", "3"), ("new", "a", "b")),
                              (("--knockout", "--swiss", "1"), ("new", "a", "b")),
                              (("--knockout", "--gauntlet"), ("new", "a", "b")),
                              (("--swiss", "0"), ("new", "a", "b")), (("--swiss", "3"), ("new", "a", "b"))):
            done = self.tournament(*args, "--dry-run", engines=engines)
            self.assertEqual(done.returncode, 2, (args, engines, done.stdout))
        self.assertFalse(os.path.exists(os.path.join(self.dir, "runs")))
        done = self.tournament("--knockout", "--dry-run")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.read("state.json")["cup"]["games"], 4)

    def test_ko2_seeds_from_reference(self):
        with open(os.path.join(self.dir, "benchlab.ini"), "a") as f:
            f.write("[reference]\ndelta = 3000\nbeta = 3100\n")
        self.assertEqual(self.tournament("--knockout", "--dry-run").returncode, 0)
        self.assertEqual(self.read("state.json")["cup"]["seeds"], ["opp2", "opp3", "new", "opp1"])

    def test_ko5_one_run_status_stop_and_resume(self):
        done = self.tournament("--knockout", "--games", "2", "--wait", "--concurrency", "3")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("FINISHED: winner Alpha", done.stdout)
        pgn = self.read("games.pgn")
        results = cup.read_results(os.path.join(self.folder(), "games.pgn"))
        self.assertEqual(sorted(results), [(1, 1, 1), (1, 1, 2), (1, 2, 1), (1, 2, 2), (2, 1, 1), (2, 1, 2)])
        self.assertTrue(os.path.isfile(os.path.join(self.folder(), "engine-new")))
        self.assertEqual(self.run_tool(SPRT, "status").returncode, 0)
        # as if stopped after the first round: only the final is played again
        games = [g for g in cup.games_of(pgn) if '[Round "1.' in g]
        put(self.folder(), "games.pgn", "".join(games))
        put(self.folder(), "output.txt", "")
        self.assertEqual(self.run_tool(SPRT, "status").returncode, 3)
        done = self.run_tool(SPRT, "resume", "--wait", env=self.env())
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.read("output.txt").count("Started game"), 2)
        self.assertEqual(len(cup.games_of(self.read("games.pgn"))), 6)
        self.assertEqual(self.run_tool(SPRT, "resume", "--max-games", "20").returncode, 2)

    def test_ko6_prepared_run_waits_with_the_games_without_tie_breaks(self):
        self.assertEqual(self.tournament("--knockout", "--dry-run").returncode, 0)
        self.assertTrue(queuerun.startable(self.dir, os.path.relpath(self.folder(), self.dir)))
        self.assertEqual(server.queueplan.prepared(self.dir, os.path.relpath(self.folder(), self.dir))["games"], 12)

    def test_swiss1_games_and_rounds(self):
        done = self.tournament("--swiss", "3", "--wait")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(len(cup.games_of(self.read("games.pgn"))), 12)
        self.assertIn("1. Alpha: 6 points", done.stdout)

    def test_set1_and_4_own_settings(self):
        done = self.tournament("--dry-run", "--knockout", "--tc", "10+0.1", "--set", "engines/a:threads=2,hash=128",
                               "--set", "Beta:tc=5+0.05,depth=9")
        self.assertEqual(done.returncode, 0, done.stderr)
        engines = {e["name"]: e for e in self.read("state.json")["engines"]}
        self.assertEqual(dict(engines["opp1"]["options"]), {"Hash": "128", "Threads": "2"})
        self.assertEqual(dict(engines["new"]["options"]), {"Hash": "16", "Threads": "1"})
        self.assertEqual((engines["opp2"]["limit"]["tc"]["time"], engines["opp2"]["limit"]["plies"]), (5000, 9))
        self.assertEqual(engines["opp3"]["limit"]["tc"]["time"], 10000)
        info = self.read("run.json")
        self.assertEqual(info["opponents"]["opp1"], "Alpha [threads=2, hash=128]")
        self.assertEqual(info["opponents"]["opp3"], "Delta")
        self.assertFalse(info["handicap"])

    def test_set4_handicap_of_the_engine_under_test(self):
        self.assertEqual(self.tournament("--dry-run", "--set", "new:depth=3").returncode, 0)
        self.assertTrue(self.read("run.json")["handicap"])

    def test_set2_book_of_an_engine(self):
        book(os.path.join(self.dir, "b.bin"), BOOK)
        self.assertEqual(self.tournament("--dry-run", "--set", "Alpha:book=b.bin").returncode, 2)
        done = self.tournament("--dry-run", "--set", "Delta:book=b.bin")
        self.assertEqual(done.returncode, 0, done.stderr)
        options = dict(self.read("state.json")["engines"][3]["options"])
        self.assertEqual((options["OwnBook"], options["BookFile"]), ("true", os.path.join(self.dir, "b.bin")))

    def test_set3_mistakes_before_a_run_folder(self):
        for wrong in ("Nobody:hash=8", "Alpha:speed=1", "Alpha:threads=9", "Alpha:hash=0", "Alpha:tc=fast",
                      "Alpha", "Delta:book=missing.bin"):
            done = self.tournament("--dry-run", "--set", wrong)
            self.assertEqual(done.returncode, 2, (wrong, done.stdout))
        self.assertFalse(os.path.exists(os.path.join(self.dir, "runs")))
        done = self.tournament("--dry-run", "--concurrency", "999")
        self.assertEqual(done.returncode, 0)
        done = self.run_tool(SPRT, "tournament", "engines/new", "engines/a", "engines/b", "--dry-run", "--concurrency",
                             "999", "--set", "Alpha:threads=2")
        self.assertIn("more than", done.stdout)

    def test_open1_tournament_from_a_book(self):
        book(os.path.join(self.dir, "b.bin"), BOOK)
        for kind in (("--knockout", "--games", "2"), ("--games", "12")):
            done = self.tournament(*kind, "--openings", "b.bin", "--seed", "5", "--dry-run")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn("will repeat", done.stdout)
            with open(os.path.join(self.folder(), "openings.epd")) as f:
                first = f.read()
            self.assertEqual(self.read("run.json")["seed"], 5)
            self.assertEqual(self.read("state.json")["opening"]["format"], 0)
            os.rename(os.path.join(self.dir, "runs"), os.path.join(self.dir, "before%d" % len(kind)))
            self.assertEqual(len(first.splitlines()), 3)
        put(self.dir, "x.bin", "nothing")
        self.assertEqual(self.tournament("--openings", "x.bin", "--dry-run").returncode, 2)

    def serve(self, control=True):
        args = SimpleNamespace(root=self.dir, cache=None, ordo=None, bot_log=None, bot_pgn=None, queue=None,
                               events=None, config=None, allow_control=control, token=None)
        httpd = server.Server(("127.0.0.1", 0), server.Handler)
        httpd.watch = server.Watch(args, benchlab_config.load(folder=self.dir))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def ask(path, data=None, token=None):
            headers = {"Content-Type": "application/json"}
            if token:
                headers["X-BenchLab-Token"] = token
            request = urllib.request.Request("http://127.0.0.1:%d%s" % (httpd.server_address[1], path),
                                             None if data is None else json.dumps(data).encode(), headers)
            try:
                with opener.open(request, timeout=60) as r:
                    return r.status, r.read().decode()
            except urllib.error.HTTPError as e:
                return e.code, ""
        return httpd.watch, ask

    def form(self, **more):
        return dict({"kind": "knockout", "name": "page", "engines": [{"name": n} for n in ("new", "a", "b", "c")],
                     "games": 2, "tc": "10+0.1", "concurrency": 1, "threads": 1, "hash": 16,
                     "resign": [3, 600], "draw": None, "start": False}, **more)

    def test_form1_and_2_only_with_control_token_and_listed_engines(self):
        _, ask = self.serve(control=False)
        self.assertEqual(ask("/api/newtournament")[0], 403)
        self.assertEqual(ask("/api/newtournament", self.form())[0], 403)
        watch, ask = self.serve()
        self.assertEqual(ask("/api/newtournament", self.form(), "wrong")[0], 401)
        self.assertEqual(ask("/api/newtournament", self.form())[0], 401)  # no token, not our own page
        os.chmod(put(self.dir, "engines/notes.txt", "x"), 0o644)
        offered = json.loads(ask("/api/newtournament", None, watch.control.token)[1])
        self.assertEqual(offered["engines"], ["a", "b", "c", "new"])
        for name in ("../fastchess", "/bin/sh", "notes.txt"):
            out = json.loads(ask("/api/newtournament", self.form(engines=[{"name": name}] * 3),
                                 watch.control.token)[1])
            self.assertFalse(out["done"], name)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "runs")))

    def test_form2_engines_of_the_test_folder_also_with_a_configuration_elsewhere(self):
        put(self.dir, "data/benchlab.ini", "[project]\nname = X\n")
        config = benchlab_config.load(os.path.join(self.dir, "data", "benchlab.ini"))
        self.assertEqual(newrun.engines(self.dir, config), ["a", "b", "c", "new"])
        put(self.dir, "data/benchlab.ini", "[paths]\nengines = engines\n")
        os.chmod(put(self.dir, "data/engines/z", "x"), 0o755)
        config = benchlab_config.load(os.path.join(self.dir, "data", "benchlab.ini"))
        self.assertEqual(newrun.engines(self.dir, config), ["z"])

    def test_form3_every_value_is_checked(self):
        watch, ask = self.serve()
        for wrong in ({"kind": "ladder"}, {"name": "a b; rm"}, {"games": 3, "kind": "roundrobin"}, {"tc": "fast"},
                      {"concurrency": 0}, {"hash": "1; ls"}, {"rounds": 9, "kind": "swiss"}, {"openings": "../x.bin"},
                      {"resign": [0, 600]}, {"tb": True}, {"engines": [{"name": "a"}, {"name": "b"}]},
                      {"engines": [{"name": "a", "threads": "x"}, {"name": "b"}, {"name": "c"}]}):
            out = json.loads(ask("/api/newtournament", self.form(**wrong), watch.control.token)[1])
            self.assertFalse(out["done"], wrong)
            self.assertTrue(out["message"]["de"] and out["message"]["en"], wrong)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "runs")))

    def test_form4_to_6_queue_and_start(self):
        watch, ask = self.serve()
        with unittest.mock.patch.object(queuerun, "busy", lambda root: "a match is running"):
            out = json.loads(ask("/api/newtournament", self.form(start=True), watch.control.token)[1])
            self.assertFalse(out["done"])
            self.assertFalse(os.path.exists(os.path.join(self.dir, "runs")))
            engines = [{"name": "new"}, {"name": "a", "hash": "64"}, {"name": "b"}]
            out = json.loads(ask("/api/newtournament", self.form(engines=engines, kind="gauntlet"),
                                 watch.control.token)[1])
        self.assertTrue(out["done"], out)
        cfg = self.read("state.json")
        self.assertEqual((cfg["type"], cfg["rounds"], cfg["resign"]["enabled"], cfg["draw"]["enabled"]),
                         (1, 1, True, False))
        self.assertFalse(os.path.exists(os.path.join(self.folder(), "output.txt")))
        self.assertEqual(self.read("run.json")["opponents"]["opp1"], "Alpha [hash=64]")

    def test_form6_tablebases_only_with_a_folder(self):
        watch, ask = self.serve()
        self.assertFalse(json.loads(ask("/api/newtournament", None, watch.control.token)[1])["tablebases"])
        os.mkdir(os.path.join(self.dir, "syzygy"))
        with open(os.path.join(self.dir, "benchlab.ini"), "a") as f:
            f.write("tablebases = syzygy\n")
        watch, ask = self.serve()
        self.assertTrue(json.loads(ask("/api/newtournament", None, watch.control.token)[1])["tablebases"])
        out = json.loads(ask("/api/newtournament", self.form(tb=True), watch.control.token)[1])
        self.assertTrue(out["done"], out)
        self.assertEqual(self.read("state.json")["tb_adjudication"]["syzygy_dirs"], os.path.join(self.dir, "syzygy"))

    def page(self):
        watch, ask = self.serve()
        return json.loads(ask("/api/tournament?lang=en")[1])["tournament"], ask

    def test_tourn8_and_10_knockout_page(self):
        self.assertEqual(self.tournament("--knockout", "--games", "2", "--wait").returncode, 0)
        t, ask = self.page()
        self.assertEqual((t["kind"], t["played"], t["total"], t["winner"]), ("knockout", 6, 6, "Alpha"))
        self.assertEqual([len(r["matches"]) for r in t["rounds"]], [2, 1])
        final = t["rounds"][1]["matches"][0]
        self.assertEqual((final["winner"], [g["result"] is not None for g in final["games"]]), ("Alpha", [True, True]))
        self.assertEqual(sorted((g["n"], g["round"]) for g in t["games"])[-1], (5, 2))
        pgn = ask("/api/pgn?run=runs/" + os.path.basename(self.folder()))[1]
        self.assertIn('[White "Alpha"]', pgn)

    def test_tourn9_swiss_page(self):
        self.assertEqual(self.tournament("--swiss", "2", "--wait").returncode, 0)
        t, _ = self.page()
        self.assertEqual((t["kind"], t["planned"], len(t["rounds"])), ("swiss", 2, 2))
        self.assertEqual(t["table"][0]["name"], "Alpha")
        self.assertEqual(set(t["table"][0]), {"id", "name", "points", "games", "wins", "draws", "losses",
                                              "buchholz", "sb"})


class CurrentElo(Tournament):
    """KO-7 and SET-4: what counts for the current rating of the engine under test."""

    def rating(self, *extra):
        with open(os.path.join(self.dir, "benchlab.ini"), "a") as f:
            f.write("[reference]\nalpha = 3200\nbeta = 3000\ndelta = 2800\n")
        done = self.tournament("--knockout", "--games", "2", "--wait", *extra)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        watch, _ = self.serve()
        run = "runs/" + os.path.basename(self.folder())
        history = [{"id": run, "new": "Gamma", "changed": 1, "versus": [["Delta", 20, 0, 20]]}]
        return watch.strength(history, [])

    def test_ko7_counts(self):
        self.assertEqual(self.rating()["elo"], 2800)

    def test_set4_not_with_a_handicap(self):
        self.assertIsNone(self.rating("--set", "new:depth=2"))


for name in [n for n in dir(Tournament) if n.startswith("test_")]:
    setattr(CurrentElo, name, None)  # only the two tests of its own


if __name__ == "__main__":
    unittest.main()
