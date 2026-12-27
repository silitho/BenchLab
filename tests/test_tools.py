"""Acceptance tests of the tools and dashboard views of FR-20 to FR-39 (SPEC TOOL and DASH)."""

import json
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request
from types import SimpleNamespace

from test_benchlab import PYTHON, ROOT, SPRT, Folder, put

sys.path.insert(0, os.path.join(ROOT, "check"))

import analysis  # noqa: E402
import bayesview  # noqa: E402
import benchlab_config  # noqa: E402
import chessmini  # noqa: E402
import load  # noqa: E402
import probe  # noqa: E402
import ratings  # noqa: E402
import server  # noqa: E402
import tuning  # noqa: E402

FAKE = os.path.join(ROOT, "tests", "fake_engine.py")


def tool(*path):
    return os.path.join(ROOT, *path)


def game(white, black, result, moves, round_="1", fen=None):
    tags = {"Event": "x", "Round": round_, "White": white, "Black": black, "Result": result}
    if fen:
        tags["FEN"] = fen
    return "".join('[%s "%s"]\n' % kv for kv in tags.items()) + "\n%s %s\n\n" % (moves, result)


class Stubs(Folder):
    """Engines and a fastchess that only say their name: enough to prepare a run."""

    def setUp(self):
        super().setUp()
        body = '#!%s\nprint("id name Stub 1\\nuciok")\n' % PYTHON
        for name in ("new", "base", "sf", "fastchess"):
            os.chmod(put(self.dir, name, body), 0o755)

    def start(self, *extra):
        return self.run_tool(SPRT, "start", "--fastchess", "./fastchess", "--dry-run", "--name", "t", *extra)

    def folder(self):
        (run,) = os.listdir(os.path.join(self.dir, "runs"))
        return os.path.join(self.dir, "runs", run)

    def read(self, name):
        with open(os.path.join(self.folder(), name), encoding="utf-8") as f:
            return json.load(f)


class Calibration(Stubs):
    def finished(self, results):
        self.assertEqual(self.start("--new", "new", "--calibrate", "--games", "4").returncode, 0)
        put(self.folder(), "output.txt", "".join(
            "Finished game %d (%s): %s {x}\n" % (i, "new vs base" if i % 2 else "base vs new", r)
            for i, r in enumerate(results, 1)))
        return self.run_tool(SPRT, "status")

    def test_tool1_same_program_twice(self):
        out = self.finished(["1-0", "1-0", "1/2-1/2", "1/2-1/2"])
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertIn("CALIBRATION OK", out.stdout)
        self.assertTrue(self.read("run.json")["calibrate"])

    def test_tool1_off_zero(self):
        out = self.finished(["1-0", "0-1", "1-0", "0-1"])
        self.assertEqual(out.returncode, 1, out.stdout)

    def test_tool2_levels(self):
        self.assertEqual(self.start("--new", "new", "--opponent", "sf", "--levels", "1500,2000",
                                    "--games", "8").returncode, 0)
        engines = self.read("state.json")["engines"]
        self.assertEqual([dict(e["options"]).get("UCI_Elo") for e in engines], [None, "1500", "2000"])
        put(self.folder(), "output.txt",
            "Finished game 1 (new vs opp1): 1-0 {x}\nFinished game 2 (new vs opp2): 0-1 {x}\n")
        out = self.run_tool(SPRT, "status", "--json")
        data = json.loads(out.stdout)
        self.assertEqual((data["rating"], data["exit"]), (1750, 3))
        self.assertEqual(self.start("--new", "new", "--base", "base", "--levels", "1500").returncode, 2)


class TimeScale(Stubs):
    def test_tool11_time_control_follows_the_speed(self):
        out = self.run_tool(SPRT, "nps", "--engine", FAKE, "--concurrency", "2", "--nodes", "1", "--json")
        self.assertGreater(json.loads(out.stdout)["nps"], 0, out.stderr)
        put(self.dir, "benchlab.ini", "[engine]\nreference_nps = 1000000000\n")
        out = self.start("--new", FAKE, "--base", FAKE, "--tc", "10+0.1", "--ltc", "60+0.6", "--speed-nodes", "1",
                         "--no-load-check", "--concurrency", "2")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        info = self.read("run.json")
        self.assertAlmostEqual(info["scale"], 1000000000 / info["measured_nps"])
        limit = self.read("state.json")["engines"][0]["limit"]["tc"]
        self.assertEqual((limit["time"], limit["increment"]),
                         (round(10000 * info["scale"]), round(100 * info["scale"])))
        self.assertIn("Time control scaled by", self.run_tool(SPRT, "status").stdout)

    def test_tool11_off_without_a_reference(self):
        self.assertEqual(self.start("--new", FAKE, "--base", FAKE).returncode, 0)
        self.assertIsNone(self.read("run.json")["scale"])
        self.assertEqual(self.read("state.json")["engines"][0]["limit"]["tc"]["time"], 6000)


class Chess960(Stubs):
    def test_tool12_start_positions(self):
        with open(os.path.join(ROOT, "sprt", "chess960.epd")) as f:
            rows = [line.split()[0].split("/") for line in f]
        self.assertEqual(len({r[7] for r in rows}), 960)
        for r in rows:
            back = r[7]
            self.assertEqual((back.lower(), r[0]), (r[0], back.lower()))
            self.assertLess(back.index("R"), back.index("K"))
            self.assertGreater(back.rindex("R"), back.index("K"))
            self.assertNotEqual(back.index("B") % 2, back.rindex("B") % 2)

    def test_tool12_castling(self):
        board = chessmini.Board("1k4r1/8/8/8/8/8/8/1KR5 w Cg - 0 1")
        move = board.from_uci("b1c1")  # the king takes its rook: long castling, the king stays on the c-file
        self.assertEqual(board.san(move), "O-O-O" if move[1] < move[0] else "O-O")
        self.assertEqual(board.after(move).fen().split()[0], "1k4r1/8/8/8/8/8/8/5RK1")
        self.assertEqual(board.from_san("O-O"), move)

    def test_tool12_perft_of_the_reference_board(self):
        for name, fen, counts in probe.PERFT960:
            self.assertEqual(probe.count(chessmini.Board(fen), 2), counts[2], name)

    def test_tool12_match(self):
        out = self.start("--new", FAKE, "--base", FAKE, "--chess960", "--no-load-check")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        state = self.read("state.json")
        self.assertEqual([state["variant"]] + [e["variant"] for e in state["engines"]], [1, 1, 1])
        self.assertTrue(state["opening"]["file"].endswith("chess960.epd"))
        self.assertIn("Chess960", self.run_tool(SPRT, "status").stdout)

    def test_tool12_engine_without_chess960(self):
        out = self.start("--new", "new", "--base", "base", "--chess960")
        self.assertEqual(out.returncode, 2)
        self.assertIn("UCI_Chess960", out.stderr)


class Load(unittest.TestCase):
    def test_tool3_only_foreign_processes_count(self):
        before = {1: (0, 0.0, "init"), 10: (1, 0.0, "fastchess"), 11: (10, 0.0, "engine"), 20: (1, 0.0, "video")}
        after = {1: (0, 0.0, "init"), 10: (1, 9.0, "fastchess"), 11: (10, 9.0, "engine"), 20: (1, 8.0, "video")}
        self.assertEqual(load.foreign(before, after, 10, [10]), (80, [(80, "video")]))


class Speed(Folder):
    def test_tool4_speed_of_two_builds(self):
        out = self.run_tool(tool("bench", "speed.py"), "--new", FAKE, "--base", FAKE, "--runs", "2",
                            "--nodes", "1", "--json")
        data = json.loads(out.stdout)
        self.assertEqual(data["exit"], 0, out.stderr)
        self.assertIn("difference_percent", data)


BUGGY = """#!%s
import sys
sys.path[:0] = [%r, %r, %r]
import chessmini, probe
board, fen = chessmini.Board(), None

def legal(b):
    # the fault: no castling to the queen's side
    return [m for m in b.pseudo() if b.legal(m) and not (b.b[m[0]].lower() == "k" and m[0] - m[1] == 2)]

def count(b, d):
    return 1 if d == 0 else sum(count(b.after(m), d - 1) for m in legal(b))

for line in sys.stdin:
    w = line.split()
    if not w: continue
    if w[0] == "uci": print("uciok")
    elif w[0] == "isready": print("readyok")
    elif w[0] == "position": board = chessmini.Board(" ".join(w[2:]))
    elif w[:2] == ["go", "perft"]:
        rows = {probe.uci(m): count(board.after(m), int(w[2]) - 1) for m in legal(board)}
        for kv in rows.items(): print("%%s: %%d" %% kv)
        print("Nodes searched: %%d" %% sum(rows.values()))
    elif w[0] == "quit": break
    sys.stdout.flush()
"""


class Perft(Folder):
    def test_tool5_names_the_missing_move(self):
        engine = put(self.dir, "buggy", BUGGY % (PYTHON, ROOT, os.path.join(ROOT, "watch"), os.path.join(ROOT, "check")))
        os.chmod(engine, 0o755)
        kept = probe.PERFT
        self.addCleanup(setattr, probe, "PERFT", kept)
        probe.PERFT = [kept[0], kept[1]]  # start position and Kiwipete, which can castle both ways
        state, notes = probe.perft(engine, [], 2)
        self.assertEqual(state, "failed")
        self.assertIn("the engine misses e1c1", " ".join(notes))


class Openings(Folder):
    def test_tool6_findings(self):
        put(self.dir, "o.epd", "\n".join([
            "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -",
            "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - ;id 2",
            "rnb1kbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -",
            "rnbqkbnr/ppp1pppp/8/3P4/8/8/PPPP1PPP/RNBQKBNR b KQkq -",
            "nonsense"]) + "\n")
        out = self.run_tool(tool("sprt", "openings.py"), "o.epd", "--out", "clean.epd", "--json")
        data = json.loads(out.stdout)
        # line 4: the pawn can be taken back, so it is no finding
        self.assertEqual((data["exit"], [f["line"] for f in data["findings"]]), (1, [2, 3, 5]))
        with open(os.path.join(self.dir, "clean.epd"), encoding="utf-8") as f:
            self.assertEqual(len(f.read().splitlines()), 2)


class Diverge(Folder):
    def test_tool7_first_different_move(self):
        put(self.dir, "a.pgn", game("new", "base", "1/2-1/2", "1. e4 e5 2. Nf3 Nc6")
            + game("base", "new", "1-0", "1. e4 e5 2. Bc4 Nc6"))
        data = json.loads(self.run_tool(tool("history", "diverge.py"), "a.pgn", "--json").stdout)
        [d] = data["differences"]
        self.assertEqual((d["ply"], d["new"], d["old"], d["change"]), (3, "Nf3", "Bc4", -0.5))
        self.assertEqual(self.run_tool(tool("history", "diverge.py"), "a.pgn", "--engine", "x").returncode, 0)


class Datagen(Folder):
    def test_tool8_positions_and_resume(self):
        args = (tool("tune", "datagen.py"), "--engine", FAKE, "--out", "d.epd", "--nodes", "1", "--concurrency", "1")
        first = self.run_tool(*args, "--games", "1")
        self.assertEqual(first.returncode, 0, first.stderr)
        with open(os.path.join(self.dir, "d.epd"), encoding="utf-8") as f:
            before = f.read()
        self.assertRegex(before.splitlines()[0], r'^\S+ [wb] \S+ \S+ c9 "(1-0|0-1|1/2-1/2)"; ce -?\d+;$')
        with open(os.path.join(self.dir, "d.epd"), "a", encoding="utf-8") as f:
            f.write("half a li")
        second = json.loads(self.run_tool(*args, "--games", "2", "--json").stdout)
        self.assertEqual(second["games"], 2)
        with open(os.path.join(self.dir, "d.epd"), encoding="utf-8") as f:
            text = f.read()
        self.assertTrue(text.startswith(before) and "half" not in text)
        self.assertEqual(self.run_tool(*args[:5], "--nodes", "2").returncode, 2)


class Figures(Folder):
    def test_dash6_to_9_tally(self):
        tally = analysis.Tally("new")
        for white, black, result in (("new", "a", "1-0"), ("a", "new", "1-0"), ("new", "b", "1/2-1/2")):
            text = "1. e4 {+0.20/10 0.100s n=1} e5 {+0.10/8 0.200s} " + result
            for _ in range(3):
                tally.add({"tags": {"White": white, "Black": black, "Result": result}, "text": text, "plies": 2})
        cross = tally.crosstable()
        self.assertEqual(cross["engines"], ["new", "a", "b"])
        self.assertEqual(cross["cells"][0][1:], [[3, 0, 3], [0, 3, 0]])
        self.assertEqual(cross["cells"][1][0], [3, 0, 3])
        self.assertEqual(cross["course"]["a"][-1], [6, 50.0])
        self.assertEqual(tally.per_move()["new"][0][:3], [1, 0.133, 9.3])

    def test_dash10_step_sizes_of_spsa(self):
        put(self.dir, "s.json", json.dumps({"params": {"Margin": {"c_end": 5}}}))
        self.assertEqual(tuning.steps(self.dir, {"Margin"}), {"Margin": 5.0})
        self.assertEqual(tuning.steps(self.dir, {"Other"}), {})

    def test_dash11_bayes(self):
        path = put(self.dir, "bayes_state.json", json.dumps({
            "params": [{"name": "A", "min": 0, "max": 100, "start": 50}],
            "observations": [[[10], 0.3, 40], [[80], 0.7, 40]]}))
        view = bayesview.view(*bayesview.read(path))
        self.assertGreater(view["params"][0]["best"], 50)
        self.assertEqual((view["params"][0]["share"], view["course"][-1]), (100, [2, 70.0, 70.0]))
        self.assertIsNone(bayesview.read(put(self.dir, "x.json", '{"params": 1}')))

    def test_dash12_rating_figures(self):
        players = [{"name": "a", "rating": 50.0, "error": 20.0}, {"name": "b", "rating": 0.0, "error": None}]
        white, draws = ratings.figures(players, {("a", "b", "1-0"): 1, ("b", "a", "1/2-1/2"): 1}, {"a", "b"})
        self.assertEqual((white, draws, players[0]["cfs"]), (75.0, 50.0, 100))


class Control(Stubs):
    def serve(self, **extra):
        args = SimpleNamespace(root=self.dir, config=None, cache=None, ordo=None, bot_log=None, bot_pgn=None,
                               queue=None, **extra)
        httpd = server.Server(("127.0.0.1", 0), server.Handler)
        httpd.watch = server.Watch(args, benchlab_config.load(folder=self.dir))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self.url = "http://127.0.0.1:%d" % httpd.server_address[1]
        return httpd.watch

    def post(self, body, token=None):
        request = urllib.request.Request(self.url + "/api/control", json.dumps(body).encode(),
                                         {"X-BenchLab-Token": token} if token else {})
        try:
            with self.opener.open(request, timeout=60) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            e.close()
            return e.code, None

    def test_dash13_off_by_default(self):
        self.serve()
        self.assertEqual(self.post({"action": "list"}, "x")[0], 403)

    def test_dash14_token_and_only_existing_runs(self):
        self.assertEqual(self.start("--new", "new", "--base", "base").returncode, 0)
        token = self.serve(allow_control=True).control.token
        self.assertEqual(self.post({"action": "list"})[0], 401)
        self.assertEqual(self.post({"action": "list"}, "wrong")[0], 401)
        _, data = self.post({"action": "list"}, token)
        self.assertEqual([r["state"] for r in data["runs"]], ["prepared"])
        for action, run in (("resume", ".."), ("resume", "/tmp"), ("start", data["runs"][0]["id"])):
            self.assertFalse(self.post({"action": action, "run": run}, token)[1]["done"], (action, run))
        _, out = self.post({"action": "stop", "run": data["runs"][0]["id"]}, token)
        self.assertEqual((out["done"], "not running" in out["message"]), (False, True))

    def test_dash15_game_list(self):
        put(self.dir, "runs/g/games.pgn", game("new", "base", "1-0", "1. e4 {x, White mates} e5"))
        put(self.dir, "runs/g/output.txt", "")
        self.serve()
        with self.opener.open(self.url + "/api/games?id=runs/g&lang=en", timeout=20) as r:
            [row] = json.loads(r.read())["games"]
        self.assertEqual((row["white"], row["result"], row["moves"]), ("new", "1-0", 1))


if __name__ == "__main__":
    unittest.main()
