"""Acceptance tests for docs/SPEC.md. Run: python3 -m unittest discover -s tests"""

import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import unittest.mock
import urllib.request
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "watch"), os.path.dirname(os.path.abspath(__file__))]

import private_ps  # noqa: E402,F401  (hides other programs of this computer from the tests)

import queueplan  # noqa: E402
import server  # noqa: E402
import benchlab_config  # noqa: E402

PYTHON = sys.executable
SPRT = os.path.join(ROOT, "sprt", "sprt.py")
QUIET = os.path.join(ROOT, "bench", "quiet.py")


def put(folder, name, text):
    path = os.path.join(folder, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


class Folder(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp())  # macOS: the temporary folder is a link
        self.addCleanup(shutil.rmtree, self.dir)

    def run_tool(self, *args, env=None):
        env = {k: v for k, v in (env or os.environ).items() if k != "BENCHLAB_CONFIG"}
        return subprocess.run([PYTHON, *args], cwd=self.dir, capture_output=True, text=True, env=env, timeout=60)


class Configuration(Folder):
    def test_cfg1_defaults_without_file(self):
        self.assertEqual(benchlab_config.load(folder=self.dir).get("project", "name"), "Engine")

    def test_cfg2_mistakes_are_errors(self):
        for text in ("[nothing]\n", "[project]\nnmae = x\n", "[engine]\nprocess_pattern = (\n"):
            put(self.dir, "benchlab.ini", text)
            with self.subTest(text=text), self.assertRaises(ValueError):
                benchlab_config.load(folder=self.dir)
        with self.assertRaises(ValueError):
            benchlab_config.load(os.path.join(self.dir, "missing.ini"))

    def test_cfg3_relative_paths(self):
        put(self.dir, "benchlab.ini", "[paths]\nruns = out\n")
        self.assertEqual(benchlab_config.load(folder=self.dir).get("paths", "runs"), os.path.join(self.dir, "out"))


class Sprt(Folder):
    def setUp(self):
        super().setUp()
        # An engine that only answers to "--quiet", so SPRT-3 is visible.
        body = ('#!%s\nimport sys\nif sys.argv[1:] == ["--quiet"]:\n    print("id name Stub 1\\nuciok")\n' % PYTHON)
        for name in ("new", "base", "fastchess"):
            os.chmod(put(self.dir, name, body), 0o755)
        put(self.dir, "benchlab.ini", "[engine]\nargs = --quiet\n")

    def start(self, *extra):
        return self.run_tool(SPRT, "start", "--new", "new", "--base", "base", "--fastchess", "./fastchess",
                             "--dry-run", "--name", "t", *extra)

    def folder(self):
        (run,) = os.listdir(os.path.join(self.dir, "runs"))
        return os.path.join(self.dir, "runs", run)

    def test_sprt1_and_3_run_folder(self):
        done = self.start()
        self.assertEqual(done.returncode, 0, done.stderr)
        for name in ("engine-new", "engine-base", "run.json", "state.json"):
            self.assertTrue(os.path.isfile(os.path.join(self.folder(), name)), name)
        with open(os.path.join(self.folder(), "state.json"), encoding="utf-8") as f:
            self.assertEqual([e["args"] for e in json.load(f)["engines"]], ["--quiet", "--quiet"])

    def test_sprt2_refusals(self):
        for extra in (["--tc", "10"], ["--elo0", "5", "--elo1", "0"], ["--openings", "missing.epd"]):
            with self.subTest(extra=extra):
                self.assertEqual(self.start(*extra).returncode, 2)

    def test_sprt6_both_colours_and_adjudication_off(self):
        self.assertEqual(self.start("--no-adjudication").returncode, 0)
        with open(os.path.join(self.folder(), "state.json"), encoding="utf-8") as f:
            cfg = json.load(f)
        self.assertEqual((cfg["games"], cfg["noswap"]), (2, False))
        self.assertEqual((cfg["draw"]["enabled"], cfg["resign"]["enabled"]), (False, False))

    def test_sprt13_latency_and_smallest_time_left(self):
        self.start()
        put(self.folder(), "games.pgn", '[Event "x"]\n[White "new"]\n[Black "base"]\n[Result "1-0"]\n\n'
            '1. e4 {+0.20/10 0.100s, tl=0.030s, latency=0.004s} e5 {+0.10/10 0.100s, tl=5.000s, latency=0.002s} 1-0\n')
        put(self.folder(), "output.txt", "")
        out = self.run_tool(SPRT, "status").stdout
        self.assertIn("new: latency 4 ms on average, 4 ms at most, smallest time left 0.03 s", out)
        self.assertIn("WARNING: new nearly ran out of time", out)

    def test_sprt7_bench_numbers(self):
        body = ('#!%s\nimport sys\nif sys.argv[-1] == "bench":\n    print("Nodes searched  : 123", file=sys.stderr)\n'
                'else:\n    print("id name Stub 1\\nuciok")\n' % PYTHON)
        for name in ("new", "base"):
            put(self.dir, name, body)
        for extra in (["--new-bench", "124"], ["--base-bench", "1"], ["--no-bench", "--new-bench", "123"]):
            with self.subTest(extra=extra):
                self.assertEqual(self.start(*extra).returncode, 2)
                self.assertFalse(os.path.exists(os.path.join(self.dir, "runs")))
        done = self.start("--new-bench", "123")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("same bench number", done.stdout)
        with open(os.path.join(self.folder(), "run.json"), encoding="utf-8") as f:
            info = json.load(f)
        self.assertEqual((info["new_bench"], info["base_bench"]), (123, 123))

    def state(self):
        with open(os.path.join(self.folder(), "state.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_sprt8_fixed_number_of_games(self):
        self.assertEqual(self.start("--games", "4").returncode, 0)
        self.assertFalse(self.state()["sprt"]["enabled"])
        games = "".join("Finished game %d (%s): %s {x}\n" % (i, players, result) for i, (players, result) in enumerate(
            [("new vs base", "1-0"), ("base vs new", "0-1"), ("new vs base", "1/2-1/2"), ("base vs new", "1-0")], 1))
        put(self.folder(), "output.txt", games)
        done = self.run_tool(SPRT, "status")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("+2 =1 -1", done.stdout)
        put(self.folder(), "output.txt", games.split("\n")[0] + "\n")
        self.assertEqual(self.run_tool(SPRT, "status").returncode, 3)

    def test_watch9_rating_list_names_the_opponents_of_a_gauntlet(self):
        sys.path.insert(0, os.path.join(ROOT, "watch"))
        import ratings
        put(self.dir, "run.json", json.dumps({"new": "Mine", "new_sha256": "a" * 64,
                                              "opponents": {"opp1": "Other 1.0", "opp2": "Stockfish @ 1800"}}))
        self.assertEqual(ratings.names(self.dir),
                         {"new": "Mine (aaaaaaa)", "opp1": "Other 1.0", "opp2": "Stockfish @ 1800"})

    def test_sprt9_gauntlet(self):
        other = put(self.dir, "other", '#!%s\nprint("id name Other\\nuciok")\n' % PYTHON)
        os.chmod(other, 0o755)
        args = [SPRT, "start", "--new", "new", "--opponent", other, "--opponent", other, "--fastchess",
                "./fastchess", "--dry-run", "--name", "t"]
        self.assertEqual(self.run_tool(*args).returncode, 2)  # --games is missing
        done = self.run_tool(*args, "--games", "8")
        self.assertEqual(done.returncode, 0, done.stderr)
        state = self.state()
        self.assertEqual((state["type"], state["rounds"]), (1, 2))
        self.assertEqual([(e["name"], e["args"]) for e in state["engines"]],
                         [("new", "--quiet"), ("opp1", ""), ("opp2", "")])
        self.assertEqual(state["engines"][1]["cmd"], os.path.abspath(other))

    def test_sprt10_fixed_nodes_pgn_openings_tablebases(self):
        put(self.dir, "book.pgn", '[Event "a"]\n\n1. e4 e5 *\n')
        done = self.start("--nodes", "5000", "--openings", "book.pgn", "--plies", "4", "--tb", ".")
        self.assertEqual(done.returncode, 0, done.stderr)
        state = self.state()
        limit = state["engines"][0]["limit"]
        self.assertEqual((limit["nodes"], limit["tc"]["time"]), (5000, 0))
        self.assertEqual((state["opening"]["format"], state["opening"]["plies"]), (1, 4))
        self.assertTrue(state["tb_adjudication"]["enabled"])

    def test_sprt11_confirmation_at_long_time_control(self):
        self.assertEqual(self.start("--ltc", "60+0.6").returncode, 0)
        short = self.folder()
        put(short, "output.txt", "LLR: 2.95 (100.3%) (-2.94, 2.94) [0.00, 10.00]\n"
            "SPRT ([0.00, 10.00]) completed - H1 was accepted\n")
        link = os.path.join(self.dir, "link")  # the runs reached through a link
        os.symlink(os.path.dirname(short), link)
        done = self.run_tool(SPRT, "confirm", os.path.join(link, os.path.basename(short)))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        (long,) = [d for d in os.listdir(os.path.join(self.dir, "runs")) if "-ltc_" in d]
        with open(os.path.join(self.dir, "runs", long, "state.json"), encoding="utf-8") as f:
            state = json.load(f)
        self.assertEqual(state["engines"][0]["limit"]["tc"]["time"], 60000)
        self.assertEqual(os.path.basename(state["engines"][0]["dir"]), long)

    def test_sprt12_preview(self):
        done = self.run_tool(SPRT, "preview", "--test", "gain", "--nelo", "5", "--nelo", "10")
        self.assertEqual(done.returncode, 0, done.stderr)
        rows = [line.split() for line in done.stdout.splitlines()]
        self.assertIn(["5", "50%"], [r[:2] for r in rows])
        self.assertIn(["10", "95%"], [r[:2] for r in rows])

    def status(self, output):
        self.start()
        put(self.folder(), "output.txt", output)
        return self.run_tool(SPRT, "status").returncode

    def test_sprt4_exit_codes(self):
        done = "SPRT ([0.00, 10.00]) completed - H1 was accepted\n"
        cases = {0: "LLR: 2.95 (100.3%) (-2.94, 2.94) [0.00, 10.00]\n" + done,
                 1: "LLR: -2.95 (-100.3%) (-2.94, 2.94) [0.00, 10.00]\n" + done,
                 2: "Finished game 1 (new vs base): 0-1 {White disconnects}\n",
                 3: "LLR: 0.50 (17.0%) (-2.94, 2.94) [0.00, 10.00]\n"}
        for code, output in cases.items():
            with self.subTest(code=code):
                shutil.rmtree(os.path.join(self.dir, "runs"), ignore_errors=True)
                self.assertEqual(self.status(output), code)


PGN = ('[White "new"]\n[Black "base"]\n[Result "1-0"]\n\n1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7# 1-0\n\n')


class Watch(Folder):
    def serve(self):
        args = SimpleNamespace(root=self.dir, cache=None, ordo=None, bot_log=None, bot_pgn=None, queue=None)
        httpd = server.Server(("127.0.0.1", 0), server.Handler)
        httpd.watch = server.Watch(args, benchlab_config.load(folder=self.dir))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        url = "http://127.0.0.1:%d" % httpd.server_address[1]
        return lambda path: opener.open(url + path, timeout=20).read().decode()

    def test_page1_and_4_runs(self):
        put(self.dir, "runs/a/games.pgn", PGN)
        put(self.dir, "runs/a/output.txt", "")
        state = json.loads(self.serve()("/api/state"))
        self.assertEqual([(r["id"], r["stats"]["games"]) for r in state["runs"]], [("runs/a", 1)])
        self.assertFalse(state["has_bot"])

    def test_dash1_page_is_served(self):
        get = self.serve()
        for path, part in (("/dashboard", "dashboard.js"), ("/dashboard.js", "api/state"), ("/dashboard.css", ".card"), ("/header.css", "header.top"),
                           ("/logo.svg", "<svg")):
            self.assertIn(part, get(path))
        self.assertIn('href="dashboard"', get("/"))

    def test_dash4_and_5_health_and_opponents(self):
        def game(white, black, result):
            return '[White "%s"]\n[Black "%s"]\n[Result "%s"]\n\n1. e4 e5 %s\n\n' % (white, black, result, result)

        put(self.dir, "runs/g/run.json", json.dumps({"new": "Mine 2", "opponents": {"opp1": "Other 1"}}))
        put(self.dir, "runs/g/games.pgn", game("new", "opp1", "1-0") + game("opp1", "new", "1/2-1/2"))
        put(self.dir, "runs/g/output.txt",
            "Started game 1 of 2 (new vs opp1)\nFinished game 1 (new vs opp1): 0-1 {White loses on time}\n")
        put(self.dir, "runs/nolog/games.pgn", PGN)
        put(self.dir, "runs/nolog/output.txt", "")
        get = self.serve()
        state = json.loads(get("/api/state"))
        health = {row["id"]: row for row in state["health"]}
        self.assertEqual(health["runs/g"]["time"], 1)
        self.assertEqual(health["runs/g"]["crash"], 0)
        self.assertIsNone(health["runs/nolog"]["time"])
        [row] = state["opponents"]
        self.assertEqual((row["opponent"], row["wins"], row["draws"], row["losses"], row["score"], row["elo"]),
                         ("Other 1", 1, 1, 0, 75.0, 190.8))

    def test_dash2_and_3_verdict_and_parameter_course(self):
        put(self.dir, "runs/t/run.json", json.dumps({"new": "Mine", "base": "base"}))
        put(self.dir, "runs/t/state.json",
            json.dumps({"sprt": {"enabled": True, "elo0": 0, "elo1": 5, "alpha": 0.05, "beta": 0.05}}))
        put(self.dir, "runs/t/games.pgn", (PGN * 2) + PGN.replace('"1-0"', '"1/2-1/2"') * 2)
        put(self.dir, "runs/t/output.txt", "Games: 4, Wins: 2, Losses: 0, Draws: 2\nLLR: 3.00 (102%) (-2.94, 2.94)\n")
        put(self.dir, "spsa.log", "".join("iteration %d/9: score +1 Margin=%d\n" % (i, 40 + i) for i in (1, 2, 3)))
        state = json.loads(self.serve()("/api/state"))
        self.assertEqual([r["verdict"] for r in state["progress"]], ["angenommen"])
        self.assertEqual(state["runs"][0]["history"]["llr"], [[4, 3.0]])
        [param] = state["tuning"][0]["params"]
        self.assertEqual((param["name"], param["start"], param["now"], len(param["points"])), ("Margin", 41, 43, 3))

    def test_page2_name_is_escaped(self):
        put(self.dir, "benchlab.ini", "[project]\nname = <b>X\n")
        page = self.serve()("/")
        self.assertIn("&lt;b&gt;X", page)
        self.assertNotIn("<b>X", page)

    def test_page3_private_networks_only(self):
        self.assertTrue(server.local("192.168.0.5"))
        self.assertFalse(server.local("8.8.8.8"))

    def test_page5_queue_by_ticket(self):
        run = {"id": "runs/abc-12_x", "running": True, "changed": 0, "stats": {"games": 2}}
        entries = queueplan.automatic([{"title": "ABC-12: test"}], {run["id"]: run}, [])
        self.assertEqual([e.get("folder") for e in entries], ["runs/abc-12_x"])


class Quiet(Folder):
    def config(self, idle="true", quiet="echo quiet >> log", restore="echo restore >> log"):
        put(self.dir, "benchlab.ini", "[bot]\nidle_command = %s\nquiet_command = %s\nrestore_command = %s\n"
            % (idle, quiet, restore))

    def measure(self, code=0, *options):
        script = "open('log','a').write('measure\\n'); raise SystemExit(%d)" % code
        return self.run_tool(QUIET, *options, "--", PYTHON, "-c", script).returncode

    def log(self):
        try:
            with open(os.path.join(self.dir, "log"), encoding="utf-8") as f:
                return f.read().split()
        except OSError:
            return []

    def test_quiet1_waits_for_idle(self):
        self.config(idle="false")
        self.assertEqual(self.measure(0, "--max-wait", "0"), 2)
        self.assertEqual(self.log(), [])

    def test_quiet2_and_5_restores_after_failure(self):
        self.config()
        self.assertEqual(self.measure(7), 7)
        self.assertEqual(self.log(), ["quiet", "measure", "restore"])

    def test_quiet3_no_measurement_without_quiet(self):
        self.config(quiet="false")
        self.assertEqual(self.measure(), 2)
        self.assertEqual(self.log(), ["restore"])

    def test_quiet6_failing_restore_is_reported(self):
        self.config(restore="false")
        script = "raise SystemExit(0)"
        done = self.run_tool(QUIET, "--", PYTHON, "-c", script)
        self.assertEqual(done.returncode, 2)
        self.assertIn("restore_command failed", done.stdout + done.stderr)

    def test_quiet4_both_or_none(self):
        self.config(restore="")
        self.assertEqual(self.measure(), 2)
        self.assertEqual(self.log(), [])


try:
    import chess  # noqa: F401
except ImportError:
    chess = None


@unittest.skipUnless(chess, "python-chess is not installed")
class Spsa(Folder):
    def test_spsa1_and_2(self):
        engine = os.path.join(ROOT, "tests", "fake_engine.py")
        spsa = os.path.join(ROOT, "spsa", "spsa.py")
        put(self.dir, "p.txt", "Margin, int, 40, 0, 100, 5, 0.002\n")
        args = [spsa, "--engine", engine, "--pairs", "1", "--tc", "10+0.1", "--state", "s.json"]
        first = self.run_tool(*args, "--params-file", "p.txt", "--iterations", "1")
        self.assertEqual(first.returncode, 0, first.stderr)
        second = self.run_tool(*args, "--iterations", "2")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertNotIn("iteration 1/2", second.stdout)
        self.assertIn("iteration 2/2", second.stdout)
        self.assertIn("Games lost on time: 0, by a crash: 0, by an illegal move: 0", second.stdout)

    def test_spsa3_time_losses_are_counted(self):
        engine = os.path.join(ROOT, "tests", "fake_engine.py")
        put(self.dir, "p.txt", "Margin, int, 40, 0, 100, 5, 0.002\n")
        run = self.run_tool(os.path.join(ROOT, "spsa", "spsa.py"), "--engine", engine, "--pairs", "1",
                            "--tc", "0.1+0", "--state", "s.json", "--params-file", "p.txt", "--iterations", "1",
                            env=dict(os.environ, FAKE_DELAY="0.4"))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("games lost on time: 2", run.stdout)


class Check(Folder):
    """check/check.py with stubs in place of fastchess and qapla-engine-tester."""

    def check(self, fastchess, *extra):
        for name, text in (("engine", ""), ("fc", fastchess)):
            os.chmod(put(self.dir, name, "#!%s\n%s" % (PYTHON, text)), 0o755)
        return self.run_tool(os.path.join(ROOT, "check", "check.py"), "--engine", "engine", "--fastchess", "./fc",
                             "--qapla", "", "--perft-depth", "0", "--no-stress", *extra)

    def test_check1_passed_and_failed(self):
        ok = self.check('print("Step 1: Start...\\r Passed Step 1: Start the engine")\n')
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertIn("1 steps passed", ok.stdout)
        bad = self.check('import sys\nprint("Step 3: Check...\\r\\x1b[1;31m Failed\\x1b[0m Step 3: Check id name")\n'
                         'sys.exit(1)\n', "--name", "bad")
        self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
        self.assertIn("Step 3: Check id name", bad.stdout)

    def counting_engine(self, name, offset=0):
        """Answers 'perft N' with the published counts (plus offset at depth 3)."""
        sys.path.insert(0, os.path.join(ROOT, "check"))
        import probe
        counts = {fen: {d: n + (offset if d == 3 else 0) for d, n in c.items()} for _, fen, c in probe.PERFT}
        code = """#!%s
import sys
counts = %r
fen = None
for line in sys.stdin:
    w = line.split()
    if not w:
        continue
    if w[0] == "uci":
        print("id name Counter\\nuciok")
    elif w[0] == "isready":
        print("readyok")
    elif w[:2] == ["position", "fen"]:
        fen = " ".join(w[2:])
    elif w[0] == "perft":
        print("Nodes: %%d" %% counts[fen][int(w[1])])
    elif w[0] == "go":
        print("bestmove e2e4")
    elif w[0] == "quit":
        break
    sys.stdout.flush()
""" % (PYTHON, counts)
        path = put(self.dir, name, code)
        os.chmod(path, 0o755)
        return probe, path

    def test_check2_perft_against_known_counts(self):
        probe, right = self.counting_engine("right")
        state, notes = probe.perft(right, [], depth=3)
        self.assertEqual(state, "passed", notes)
        state, notes = probe.perft(self.counting_engine("wrong", offset=1)[1], [], depth=3)
        self.assertEqual(state, "failed")
        self.assertIn("start position, depth 3: 8903 nodes, expected 8902", notes)
        state, notes = probe.perft(os.path.join(ROOT, "tests", "fake_engine.py"), [], depth=3)
        self.assertEqual(state, "skipped", notes)

    def test_check3_stress(self):
        sys.path.insert(0, os.path.join(ROOT, "check"))
        import probe
        state, notes = probe.stress(os.path.join(ROOT, "tests", "fake_engine.py"), [], search_ms=100)
        self.assertEqual(state, "passed", notes)
        crashing = put(self.dir, "crashing", """#!%s
import sys
for line in sys.stdin:
    w = line.split()
    if w[:1] == ["uci"]:
        print("id name Crash\\nuciok")
    elif w[:1] == ["isready"]:
        print("readyok")
    elif w[:1] == ["xyzzy"]:
        sys.exit(3)
    sys.stdout.flush()
""" % PYTHON)
        os.chmod(crashing, 0o755)
        state, notes = probe.stress(crashing, [])
        self.assertEqual(state, "failed", notes)
        self.assertIn("broken commands", notes[0])


class Epd(Folder):
    SUITE = ('6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - bm Rd8+; id "mate";\n'
             '6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - am Rd8+; id "avoid";\n')

    def engine(self, move):
        path = put(self.dir, "engine-" + move, """#!%s
import sys
for line in sys.stdin:
    w = line.split()
    if w[:1] == ["uci"]:
        print("id name Always %s\\nuciok")
    elif w[:1] == ["isready"]:
        print("readyok")
    elif w[:1] == ["go"]:
        print("bestmove %s")
    elif w[:1] == ["quit"]:
        break
    sys.stdout.flush()
""" % (PYTHON, move, move))
        os.chmod(path, 0o755)
        return path

    def test_epd1_and_2_run_and_history(self):
        put(self.dir, "suite.epd", self.SUITE)
        tool = os.path.join(ROOT, "epd", "epd.py")
        first = self.run_tool(tool, "run", "--engine", self.engine("d1d7"), "--suite", "suite.epd", "--label", "v1")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertIn("1 of 2 solved", first.stdout)
        second = self.run_tool(tool, "run", "--engine", self.engine("d1d8"), "--suite", "suite.epd", "--label", "v2")
        self.assertIn("Newly solved: mate", second.stdout)
        self.assertIn("No longer solved: avoid", second.stdout)
        shown = self.run_tool(tool, "history")
        self.assertIn("v1", shown.stdout)
        self.assertIn("v2", shown.stdout)
        import sources
        self.assertEqual([e["label"] for e in sources.epd_history(self.dir)], ["v1", "v2"])

    def test_epd3_unreadable_suite(self):
        put(self.dir, "bad.epd", "6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - bm Qh8;\n")
        p = self.run_tool(os.path.join(ROOT, "epd", "epd.py"), "run", "--engine", self.engine("d1d8"),
                          "--suite", "bad.epd")
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "epd_history.json")))


class Parallel(Folder):
    def test_par1_recommendation(self):
        engine = put(self.dir, "engine", "#!%s\nprint('Nodes: 1000\\nNPS: 5000')\n" % PYTHON)
        os.chmod(engine, 0o755)
        tool = os.path.join(ROOT, "bench", "parallel.py")
        p = self.run_tool(tool, "--engine", engine, "--max", "3")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Use at most --concurrency 3", p.stdout)
        put(self.dir, "engine", "#!%s\n" % PYTHON)
        p = self.run_tool(tool, "--engine", engine, "--max", "2")
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)

def script(folder, name, body):
    path = put(folder, name, "#!%s\n%s" % (PYTHON, body))
    os.chmod(path, 0o755)
    return path


STUB = """import sys
for line in sys.stdin:
    if line.startswith("uci"):
        print("id name Stub\\nuciok")
        sys.stdout.flush()
    if line.startswith("quit"):
        break
"""


def git(folder, *args):
    subprocess.run(["git", "-C", folder, "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True,
                   capture_output=True)


class History(Folder):
    TOOL = os.path.join(ROOT, "history", "history.py")

    def repo(self, contents):
        repo = os.path.join(self.dir, "repo")
        os.makedirs(repo)
        git(repo, "init", "-q")
        for i, text in enumerate(contents, 1):
            script(repo, "engine", STUB + "# %s %d\n" % (text, i))
            git(repo, "add", "engine")
            git(repo, "commit", "-qm", "change %d" % i)
            git(repo, "tag", "r%d" % i)
        return repo

    def test_hist1_bisect_finds_the_first_bad_commit(self):
        repo = self.repo(["good"] * 4 + ["bad"] * 3)
        args = [self.TOOL, "bisect", "--repo", repo, "--build", "true", "--binary", "engine", "--good", "r1",
                "--bad", "r7", "--check", "grep -q good {engine}"]
        p = self.run_tool(*args)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("First bad commit: ", p.stdout)
        self.assertTrue(p.stdout.split("First bad commit: ")[1].splitlines()[0].endswith("change 5"), p.stdout)
        again = self.run_tool(*args)  # decided commits are remembered
        self.assertNotIn("testing", again.stdout)

    def test_dash19_the_page_gets_the_regression_search(self):
        import sources
        repo = self.repo(["good"] * 4 + ["bad"] * 3)
        args = [self.TOOL, "bisect", "--repo", repo, "--build", "true", "--binary", "engine", "--good", "r1",
                "--bad", "r7", "--check"]
        # a check that fails to build a decision at the second commit: the search stops half-way
        stop = "if [ -e once ]; then kill $PPID; fi; touch once; grep -q good {engine}"
        self.run_tool(*args, stop)
        search = sources.bisect_states(self.dir)[0]
        self.assertEqual((search["good"], search["bad"], search["running"], search["tested"]), ("r1", "r7", False, 1))
        self.assertEqual([c["subject"] for c in search["commits"]], ["change %d" % i for i in range(2, 8)])
        self.assertIn("open", [c["status"] for c in search["commits"]])
        p = self.run_tool(*args, "grep -q good {engine}")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        search = sources.bisect_states(self.dir)[0]
        self.assertEqual([c["status"] for c in search["commits"]], ["good"] * 3 + ["culprit"] + ["bad"] * 2)
        self.assertEqual(search["left"], 0)

    def test_dash18_releases_and_the_match_of_a_version(self):
        import sources
        rows = [{"label": "v1.2", "elo": 0, "error": 0, "total": 0, "games": 0, "commit": "a" * 40},
                {"label": "main", "elo": 5, "error": 9, "total": 5, "games": 40, "commit": "b" * 40,
                 "against": "a" * 40}]
        put(self.dir, "versions.json", json.dumps(rows))
        versions = sources.version_history(self.dir)
        sources.version_tests(versions, [{"id": "runs/version_1", "changed": 1,
                                          "code": {"new": "b" * 40, "base": "a" * 40}}])
        self.assertEqual([(v["release"], v["id"]) for v in versions], [("v1.2", None), (None, "runs/version_1")])

    def test_hist2_series(self):
        repo = self.repo(["a", "b"])
        fastchess = script(self.dir, "fc", '''print("Finished game 1 (new vs base): 1-0 {White mates}")
print("Finished game 2 (base vs new): 1/2-1/2 {Draw by 3-fold repetition}")
''')
        put(self.dir, "openings.epd", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1\n")
        p = self.run_tool(self.TOOL, "series", "--repo", repo, "--build", "true", "--binary", "engine", "--games", "2",
                          "--fastchess", fastchess, "--openings", "openings.epd", "r1", "r2")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        import sources
        rows = sources.version_history(self.dir)
        self.assertEqual([r["release"] for r in rows], [None, None])  # tags r1, r2 are no version numbers
        self.assertEqual([r["label"] for r in rows], ["r1", "r2"])
        self.assertEqual((rows[1]["elo"], rows[1]["total"], rows[1]["games"]), (191, 191, 2))


class Bayes(unittest.TestCase):
    def test_bayes1_finds_the_best_value(self):
        sys.path.insert(0, os.path.join(ROOT, "spsa"))
        import random
        import bayes
        params = [bayes.parse_param("Margin,0,100,20", {"Margin": 50})]
        rng, seen = random.Random(3), []
        for _ in range(15):
            v = bayes.next_point(params, seen, rng)
            score = 0.6 - ((v[0] - 70) / 100) ** 2  # strongest at 70
            seen.append((bayes.unit(params, v), score, 400))
        best, _ = bayes.best_point(params, seen, rng)
        self.assertLess(abs(best[0] - 70), 10, best)
        with self.assertRaises(ValueError):
            bayes.parse_param("Nothing,0,1", {"Margin": 50})


class Positions(Folder):
    def test_pos1_quiet_positions_with_results(self):
        game = ('[White "a"]\n[Black "b"]\n[Result "%s"]\n[Termination "%s"]\n\n'
                '1. e4 {+0.20/10 0.1s} e5 {-0.20/10 0.1s} 2. Nf3 {+0.20/10 0.1s} Nc6 {-0.10/10 0.1s} '
                '3. Bb5 {+0.30/10 0.1s} a6 {-0.20/10 0.1s} 4. Bxc6 {+0.30/10 0.1s} dxc6 {-0.20/10 0.1s} %s\n\n')
        put(self.dir, "games.pgn", game % ("1-0", "normal", "1-0") + game % ("0-1", "time forfeit", "0-1"))
        tool = os.path.join(ROOT, "tune", "positions.py")
        p = self.run_tool(tool, "games.pgn", "--out", "train.epd", "--skip", "2", "--per-game", "50")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("from 1 games", p.stdout)
        with open(os.path.join(self.dir, "train.epd"), encoding="utf-8") as f:
            lines = f.read().splitlines()
        # after plies 2 to 5: the next move is quiet; before the two captures nothing is taken
        self.assertEqual(len(lines), 4, lines)
        self.assertTrue(all(line.endswith('c9 "1-0";') for line in lines))


class Watching(Folder):
    """Messages, opening balance and names of start positions of the spectator page."""

    START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    AFTER_E4_E5 = "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2"

    def setUp(self):
        super().setUp()
        sys.path.insert(0, os.path.join(ROOT, "watch"))

    def test_watch16_message_when_a_test_ends(self):
        import events, sources, tuning
        put(self.dir, "runs/a/output.txt", "Finished game 1 (new vs base): 0-1 {White loses on time}\n")
        put(self.dir, "runs/a/games.pgn", '[White "new"]\n[Black "base"]\n[Result "0-1"]\n\n0-1\n\n')
        put(self.dir, "runs/a/run.json", json.dumps({"title": "My test"}))
        state = os.path.join(self.dir, "events.json")
        watch = events.Events(sources.Matches(self.dir), tuning.Tunings(self.dir), state)
        folder = os.path.join(os.path.abspath(self.dir), "runs", "a")
        with unittest.mock.patch.object(sources, "fastchess_processes", lambda found: [folder] if found else []):
            warning = watch.check("running")
            self.assertEqual(len(warning), 1)
            self.assertIn("My test", warning[0])
            self.assertEqual(watch.check("running"), [])  # told once
            self.assertEqual(watch.check(""), [])  # a resume takes a moment
            ended = watch.check("")
        self.assertEqual(len(ended), 1)
        self.assertIn("My test", ended[0])
        again = events.Events(sources.Matches(self.dir), tuning.Tunings(self.dir), state)
        self.assertIn("My test", again.messages()[0]["text"].english())

    def test_watch16_message_when_an_optimization_ends(self):
        import events, sources, tuning
        state = os.path.join(self.dir, "events.json")
        watch = events.Events(sources.Matches(self.dir), tuning.Tunings(self.dir), state)
        watch.names = lambda: {"opt": "My search", "cut": "Cut short"}
        running = []
        for folder, done in (("opt", 3), ("cut", 1)):
            path = os.path.join(self.dir, folder, "bayes_state.json")
            put(self.dir, folder + "/bayes_state.json", json.dumps(
                {"params": [{"name": "A", "min": 1, "max": 9, "start": 5}], "observations": [[[5], 0.5, 8]] * done}))
            running.append("01:00 python3 bayes.py --iterations 3 --pairs 4 --state " + path)
        self.assertEqual(watch.check("\n".join(running)), [])
        self.assertEqual(watch.check(""), [])  # once more in a minute
        ended = sorted(watch.check(""))
        self.assertEqual(ended, ["„Cut short“ läuft nicht mehr, nach 1 von 3 Iterationen (abgestürzt oder angehalten).",
                                 "„My search“ ist beendet: alle 3 Iterationen gerechnet."])
        self.assertEqual(sorted(t.english() for t in ended),
                         ['"Cut short" is no longer running, after 1 of 3 iterations (crashed or stopped).',
                          '"My search" has ended: all 3 iterations done.'])
        self.assertEqual(watch.check(""), [])

    def test_watch21_kept_messages_get_titles_and_a_decimal_comma(self):
        import events, sources, tuning
        state = put(self.dir, "events.json", json.dumps({"messages": [
            {"time": 1, "text": "„me-1/tool/sprt/run_1“ ist beendet: angenommen. 10 Partien, +1.5 ± 2.0 Elo.",
             "en": '"me-1/tool/sprt/run_1" has ended: accepted. 10 games, +1.5 ± 2.0 Elo.'}]}))
        watch = events.Events(sources.Matches(self.dir), tuning.Tunings(self.dir), state)
        watch.names = lambda: {"me-1": "My test"}
        text = watch.messages()[0]["text"]
        self.assertEqual(text, "„My test“ ist beendet: angenommen. 10 Partien, +1,5 ± 2,0 Elo.")
        self.assertEqual(text.english(), '"My test" has ended: accepted. 10 games, +1.5 ± 2.0 Elo.')

    def test_watch26_a_search_just_begun_keeps_the_last_figures(self):
        import livelog
        log = livelog.LiveLog(os.path.join(self.dir, "match.log"))
        game = log.games[1] = livelog.Game(1, "new", "base")
        game.clock, game.go = {"w": 1, "b": 1}, ("00:00:00", "new", 0)
        game.last["new"] = {"depth": 20, "score": 10}
        game.info["new"] = "info depth 1 score cp 99"
        self.assertEqual(log.state(1)["search"]["w"]["depth"], 20)
        game.info["new"] = "info depth 9 score cp 99"
        self.assertEqual(log.state(1)["search"]["w"]["depth"], 9)

    def test_watch17_opening_balance(self):
        import balance
        game = '[FEN "%s"]\n[Result "%s"]\n\n*\n\n'
        put(self.dir, "games.pgn", game % (self.START, "1/2-1/2") * 8 + game % (self.AFTER_E4_E5, "1-0") * 8)
        found = balance.summarize(balance.count(os.path.join(self.dir, "games.pgn")))
        self.assertEqual((found["games"], found["positions"]), (16, 2))
        self.assertEqual([r["fen"] for r in found["drawish"]], [self.START])
        self.assertEqual([r["fen"] for r in found["onesided"]], [self.AFTER_E4_E5])
        put(self.dir, "games.pgn", game % (self.START, "1/2-1/2") * 7)
        few = balance.summarize(balance.count(os.path.join(self.dir, "games.pgn")))
        self.assertEqual((few["drawish"], few["onesided"]), ([], []))

    def test_watch34_evaluation_of_start_positions(self):
        import balance
        import evals
        engine = put(self.dir, "engine.py", "#!%s\nimport sys\nfor line in sys.stdin:\n"
                     "    if line.startswith('uci'): print('id name Judge\\nuciok', flush=True)\n"
                     "    if line.startswith('isready'): print('readyok', flush=True)\n"
                     "    if line.startswith('go'): print('info depth 1 score cp 30 pv a2a3\\nbestmove a2a3', flush=True)\n"
                     % sys.executable)
        os.chmod(engine, 0o755)
        black = self.START.replace(" w ", " b ")
        store = os.path.join(self.dir, "evaluations.json")
        judge = evals.Evaluations(engine, store)
        self.assertEqual(judge.get([self.START, black]), {})
        judge.thread.join(30)
        self.assertEqual(judge.get([self.START, black]), {self.START: {"cp": 30}, black: {"cp": -30}})
        again = evals.Evaluations(engine, store)
        self.assertEqual((again.get([black]), again.thread, again.name), ({black: {"cp": -30}}, None, "Judge"))
        result = {"drawish": [{"fen": black}], "onesided": []}
        self.assertEqual(balance.judged(result, again, False)["drawish"][0]["eval"], {"cp": -30})
        self.assertEqual(balance.judged(result, evals.Evaluations(""), False), result)

    def test_watch18_names_of_start_positions(self):
        import openings
        self.addCleanup(openings.use, None)
        for line in ("C20\tKing's Pawn Game\t1. e4 e5\n", '    {"C20", "King\'s Pawn Game", "1. e4 e5"},\n'):
            openings.use(put(self.dir, "names", "eco\tname\tpgn\n" + line))
            self.assertEqual(openings.label(self.AFTER_E4_E5), "King's Pawn Game")
        openings.use(None)
        self.assertEqual(openings.label(self.AFTER_E4_E5).english(), "Open position (e4 e5)")


class Events(Folder):
    def test_events1_live_board(self):
        import livelog
        events = [
            {"event": "game_started", "game": 1, "white": "new", "black": "base", "wtime": 2000, "btime": 2000,
             "start_fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", "opening": []},
            {"event": "move", "game": 1, "ply": 1, "side": "white", "engine": "new", "move": "e2e4", "wtime": 1900,
             "btime": 2000, "score": {"cp": 30}, "depth": 12, "nodes": 1000, "nps": 5000, "pv": ["e2e4"]},
            {"event": "thinking", "game": 1, "ply": 2, "side": "black", "engine": "base", "score": {"cp": -20},
             "depth": 3, "nodes": 10, "nps": 100, "pv": ["e7e5"]}]  # scores from White's view
        path = put(self.dir, "events.ndjson", "".join(json.dumps(e) + "\n" for e in events))
        log = livelog.EventLog(path)
        log.update()
        state = log.state(1)
        self.assertEqual((state["san"], state["plies"], state["clock"]["turn"], state["clock"]["w"]), ("e4", 1, "b", 1.9))
        self.assertEqual(state["search"]["b"]["pv"], "1... e5")
        self.assertEqual(state["curve"], [{"ply": 1, "score": 0.3}])
        self.assertEqual(state["search"]["b"]["score"], 0.2)  # as the program with Black sees it
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"event": "move", "game": 1, "ply": 2, "side": "black", "engine": "base",
                                "move": "e7e5", "score": {"cp": -50}, "pv": ["e7e5", "g1f3"]}) + "\n")
        log.update()
        self.assertEqual(log.state(1)["curve"][-1], {"ply": 2, "score": -0.5})  # White's view
        # the variation of the last move stays while the game follows it (ME-1074)
        self.assertEqual(log.state(1)["search"]["b"]["pv"], "2. Nf3")
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"event": "game_finished", "game": 1}) + "\n")
        log.update()
        self.assertIsNone(log.state(1))

    def test_events2_used_when_fastchess_has_them(self):
        put(self.dir, "openings.epd", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1\n")
        engine = script(self.dir, "engine", STUB)
        for name, body, expected in (("old", "", False), ("new", "# tournament_started\n", True)):
            fastchess = script(self.dir, "fc-" + name, body)
            p = self.run_tool(SPRT, "start", "--new", engine, "--base", engine, "--name", name, "--no-bench",
                              "--fastchess", fastchess, "--openings", "openings.epd", "--dry-run")
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            runs = os.path.join(self.dir, "runs")
            out = os.path.join(runs, next(d for d in os.listdir(runs) if d.startswith(name)))
            with open(os.path.join(out, "run.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f)["events"], expected)
            with open(os.path.join(out, "state.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f)["log"]["engine_coms"], not expected)


class Mcp(Folder):
    SERVER = os.path.join(ROOT, "mcp", "benchlab_mcp.py")

    def setUp(self):
        super().setUp()
        body = '#!%s\nprint("id name Stub 1\\nuciok")\n' % PYTHON
        for name in ("new", "base", "fastchess"):
            os.chmod(put(self.dir, name, body), 0o755)
        put(self.dir, "benchlab.ini", "[paths]\nfastchess = fastchess\n")

    def talk(self, *messages, options=()):
        lines = "".join(m if isinstance(m, str) else json.dumps(m) + "\n" for m in messages)
        done = subprocess.run([PYTHON, self.SERVER, "--root", self.dir, *options], input=lines,
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return [json.loads(line) for line in done.stdout.splitlines()]

    def request(self, method, params=None, modern=True):
        params = dict(params or {})
        if modern:
            params["_meta"] = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                               "io.modelcontextprotocol/clientCapabilities": {}}
        return {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}

    def call(self, name, arguments, options=("--allow-control",)):
        [reply] = self.talk(self.request("tools/call", {"name": name, "arguments": arguments}), options=options)
        return reply["result"]["isError"], reply["result"]["content"][0]["text"]

    def test_mcp1_both_protocol_eras(self):
        replies = self.talk(
            self.request("initialize", {"protocolVersion": "2025-06-18"}, modern=False),
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            self.request("server/discover"), self.request("nothing"), "{broken\n",
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list",
             "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": "1900-01-01"}}})
        self.assertEqual(len(replies), 5)
        self.assertEqual(replies[0]["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(replies[1]["result"]["supportedVersions"], ["2026-07-28"])
        self.assertEqual(replies[1]["result"]["resultType"], "complete")
        self.assertEqual([r["error"]["code"] for r in replies[2:]], [-32601, -32700, -32022])

    def test_mcp2_and_3_reading_only_unless_allowed(self):
        def names(options):
            [reply] = self.talk(self.request("tools/list"), options=options)
            return [t["name"] for t in reply["result"]["tools"]]

        reading = ["current_tests", "list_runs", "run_status", "tuning_status", "queue", "games", "game", "lichess",
                   "machine_status", "run_log", "report", "tournament_options", "results", "preview_sprt"]
        control = ["start_test", "stop_test", "resume_test", "start_tuning", "stop_tuning", "start_tournament",
                   "start_go_match"]
        queue = ["queue_add", "queue_move", "queue_hold", "queue_pause", "queue_remove"]
        self.assertEqual(names(()), reading)
        self.assertEqual(names(("--queue", "q.json")), reading)
        self.assertEqual(names(("--allow-control",)), reading + control)
        self.assertEqual(names(("--allow-control", "--queue", "q.json")), reading + control + queue)
        [reply] = self.talk(self.request("tools/call", {"name": "start_test", "arguments": {"new": "new"}}))
        self.assertEqual(reply["error"]["code"], -32602)

    def test_mcp3_prepare_and_read(self):
        failed, out = self.call("start_test", {"new": "new", "base": "base", "name": "t", "title": "--depth",
                                               "prepare_only": True})
        self.assertFalse(failed, out)
        [run] = json.loads(self.call("list_runs", {})[1])
        self.assertEqual((run["title"], run["running"]), ("--depth", False))
        failed, out = self.call("run_status", {"run": run["run"]})
        self.assertFalse(failed, out)
        self.assertIn("no decision yet", out)
        self.assertEqual(self.call("results", {"part": "progress"}), (False, "[]"))
        failed, out = self.call("preview_sprt", {"test": "gain"})
        self.assertIn("nElo", out)

    def match(self, folder, **info):
        """A stored match of one game, as fastchess leaves it."""
        put(self.dir, folder + "/games.pgn", '[White "new"]\n[Black "base"]\n[Result "1-0"]\n\n1. e4 e5 1-0\n\n')
        if info:
            put(self.dir, folder + "/run.json", json.dumps(info))

    def bayes(self, folder, running=False):
        state = {"params": [{"name": "Margin", "min": 0, "max": 100, "start": 50}],
                 "observations": [[[60], 0.6, 32], [[40], 0.4, 32]]}
        path = put(self.dir, folder + "/bayes_state.json", json.dumps(state))
        if running:  # a process that looks like bayes.py on the command line
            script = put(self.dir, "fake/bayes.py", "import time\ntime.sleep(60)\n")
            process = subprocess.Popen([PYTHON, script, "--state", path, "--iterations", "40", "--pairs", "16"])
            self.addCleanup(process.wait)
            self.addCleanup(process.kill)

    def test_mcp5_current_tests(self):
        def current():
            failed, out = self.call("current_tests", {}, options=())
            self.assertFalse(failed, out)
            return json.loads(out)

        self.match("a/old", title="finished")
        self.assertEqual(current(), {"running": [], "speed_measurement": False})
        self.bayes("me-bayes", running=True)
        [test] = current()["running"]
        self.assertEqual((test["kind"], test["name"]), ("bayes", "me-bayes/bayes_state.json"))
        self.assertEqual((test["iteration"], test["of_iterations"], test["games"], test["of_games"]),
                         (2, 40, 64, 1280))

        self.match("me-455/sprt", title="playing")
        pgn = os.path.join(self.dir, "me-455/sprt/games.pgn")
        process = subprocess.Popen(["fastchess", "-c", "sleep 60; true", "-pgnout", "file=" + pgn],
                                   executable="/bin/sh")  # looks like fastchess to ps
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        tests = {x["kind"]: x for x in current()["running"]}
        self.assertEqual((tests["match"]["name"], tests["match"]["games"]), ("me-455/sprt", 1))
        self.assertIn("bayes", tests)

    def test_mcp6_matches_outside_the_runs_folder(self):
        self.match("runs/inside", new="n", base="b", title="in runs")
        self.match("me-455/sprt", new="n", base="b", title="elsewhere")
        self.match("a/b/plain")  # fastchess alone, without run.json
        names = [r["run"] for r in json.loads(self.call("list_runs", {})[1])]
        self.assertEqual(sorted(names), ["a/b/plain", "inside", "me-455/sprt"])
        failed, out = self.call("run_status", {"run": "a/b/plain"})
        self.assertFalse(failed, out)
        self.assertEqual(json.loads(out)["games"], 1)
        for name in ("..", "a/../..", "/etc", "a//b"):
            with self.subTest(name=name):
                self.assertTrue(self.call("run_status", {"run": name})[0])
        for name in ("stop_test", "resume_test"):
            with self.subTest(tool=name):
                self.assertIn("runs folder", self.call(name, {"run": "me-455/sprt"})[1])

    def test_mcp7_tuning_status(self):
        self.assertEqual(json.loads(self.call("tuning_status", {})[1]), [])
        self.bayes("me-bayes")
        [entry] = json.loads(self.call("tuning_status", {})[1])
        self.assertEqual((entry["name"], entry["kind"], entry["running"]),
                         ("me-bayes/bayes_state.json", "bayes", False))
        failed, out = self.call("tuning_status", {"name": entry["name"]})
        self.assertFalse(failed, out)
        out = json.loads(out)
        [param] = out["params"]
        self.assertEqual((param["name"], param["start"], out["iterations"], out["games"]), ("Margin", 50, 2, 64))
        self.assertGreater(param["best"], 50)  # 60 scored better than 40
        self.assertIn("SPRT", out["note"])
        self.assertTrue(self.call("tuning_status", {"name": "../x"})[0])

    def test_mcp8_queue(self):
        self.assertTrue(self.call("queue", {})[0])  # no --queue
        path = put(self.dir, "queue.json", json.dumps({"items": [
            {"title": "first", "plan": {"minutes": 30}}, {"title": "second", "plan": {"minutes": 60}}]}))
        with open(path, encoding="utf-8") as f:
            before = f.read()
        failed, out = self.call("queue", {}, options=("--queue", "queue.json"))
        self.assertFalse(failed, out)
        items = json.loads(out)["items"]
        self.assertEqual([(i["title"], i["state"], i["remaining_minutes"]) for i in items],
                         [("first", "planned", 30), ("second", "planned", 60)])
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), before)

    def test_mcp4_safeguards(self):
        for name, arguments in (("start_test", {"new": "/bin/sh", "base": "base"}),
                                ("start_test", {"new": "new", "base": "base", "name": "../x"}),
                                ("start_test", {"new": "new", "base": "base", "fastchess": "/bin/sh"}),
                                ("stop_test", {"run": "../.."}), ("run_status", {"run": 5})):
            with self.subTest(arguments=arguments):
                self.assertTrue(self.call(name, arguments)[0])
        self.assertFalse(os.path.exists(os.path.join(self.dir, "runs")))


class McpControl(Folder):
    """MCP-9 to MCP-14."""
    SERVER, talk, request = Mcp.SERVER, Mcp.talk, Mcp.request
    ALL = ("--allow-control", "--queue", "queue.json")

    def setUp(self):
        super().setUp()
        for name in ("new", "base", "fastchess"):
            os.chmod(put(self.dir, name, '#!%s\nprint("id name Stub 1\\nuciok")\n' % PYTHON), 0o755)
        put(self.dir, "benchlab.ini", "[paths]\nfastchess = fastchess\n")

    def call(self, name, arguments={}, options=ALL):
        [reply] = self.talk(self.request("tools/call", {"name": name, "arguments": arguments}), options=options)
        return reply["result"]["isError"], reply["result"]["content"][0]["text"]

    def ok(self, name, arguments={}):
        failed, out = self.call(name, arguments)
        self.assertFalse(failed, "%s: %s" % (name, out))
        return out

    def refused(self, name, arguments, reason):
        failed, out = self.call(name, arguments)
        self.assertTrue(failed, out)
        self.assertIn(reason, out)

    def keys(self, out):
        return [i["key"] for i in json.loads(out)["items"]]

    def test_mcp9_queue_control(self):
        self.ok("start_test", {"new": "new", "base": "base", "name": "t", "prepare_only": True})
        [prepared] = self.keys(self.ok("queue"))
        self.ok("queue_add", {"title": "later", "games": 100, "tc": "6+0.06"})
        self.assertEqual(self.keys(self.ok("queue_add", {"title": "urgent", "top": True}))[0], "urgent")
        self.refused("queue_add", {"title": "later"}, "already")
        self.assertEqual(self.keys(self.ok("queue_move", {"key": "later", "to": "top"}))[:2], ["later", "urgent"])
        self.refused("queue_move", {"key": "later", "to": "sideways"}, "one of")
        items = json.loads(self.ok("queue_hold", {"key": prepared, "hold": True}))["items"]
        self.assertEqual([i.get("held") for i in items if i["key"] == prepared], [True])
        self.refused("queue_remove", {"key": prepared}, "queue_hold")
        self.assertNotIn("later", self.keys(self.ok("queue_remove", {"key": "later"})))
        self.assertTrue(json.loads(self.ok("queue_pause", {"paused": True}))["paused"])
        self.assertTrue(os.path.isdir(os.path.join(self.dir, prepared)))
        self.refused("queue_hold", {"key": "nothing", "hold": True}, "no entry")

    def test_mcp10_games(self):
        put(self.dir, "m/games.pgn",
            '[White "new"]\n[Black "base"]\n[Result "0-1"]\n\n1. e4 {+3.50/10 0.1s} e5 {-3.40/10 0.1s} '
            '2. d4 {+3.60/10 0.1s} d5 {-3.40/10 0.1s} 0-1\n\n'
            '[White "base"]\n[Black "new"]\n[Result "0-1"]\n\n1. e4 {+0.10/10 0.1s} e5 {+0.00/10 0.1s} 0-1\n\n')
        out = json.loads(self.ok("games", {"run": "m", "engine": "new"}))
        self.assertEqual([g["game"] for g in out["games"]], [1, 0])
        [lost] = json.loads(self.ok("games", {"run": "m", "engine": "new", "result": "losses"}))["games"]
        self.assertEqual(lost["game"], 0)
        [odd] = json.loads(self.ok("games", {"run": "m", "conspicuous": True}))["games"]
        self.assertEqual((odd["game"], odd["ply"]), (0, 3))
        self.assertIn("did not win", odd["why"])
        page = json.loads(self.ok("games", {"run": "m", "limit": 1, "offset": 1}))
        self.assertEqual((page["matching"], [g["game"] for g in page["games"]]), (2, [0]))
        self.assertIn("+3.50/10", json.loads(self.ok("game", {"run": "m", "game": 0}))["moves"])
        self.refused("game", {"run": "m", "game": 2}, "from 0 to 1")
        self.refused("games", {"run": "m", "engine": "other"}, "no games of other")

    def test_mcp15_go(self):
        """MCP-15: Go matches, also one without run.json: list, status with table, games, one game, report."""
        def game(n, black, white, result, rate):
            winner = {"B": '"b"', "W": '"w"'}[result[0]]
            return ('{"type":"game_start","game":%d,"black":"%s","white":"%s","opening":["E5"]}\n'
                    '{"type":"move","game":%d,"ply":2,"color":"w","move":"C3","seconds":0.1,"visits":9,'
                    '"winrate":%s}\n{"type":"game_end","game":%d,"black":"%s","white":"%s","result":"%s",'
                    '"winner":%s,"moves":2}' % (n, black, white, n, rate, n, black, white, result, winner))
        put(self.dir, "plain/events.ndjson", "\n".join((
            '{"type":"start","engines":["A","B","C"],"size":9,"komi":7.5,"rules":"chinese"}',
            game(1, "A", "B", "B+3.5", 0.5), game(2, "B", "A", "B+R", 0.95), game(3, "A", "C", "W+T", 0.5))) + "\n")
        [row] = json.loads(self.ok("list_runs"))
        self.assertEqual((row["run"], row["game"], row["running"]), ("plain", "go", False))
        status = json.loads(self.ok("run_status", {"run": "plain"}))
        self.assertEqual([p["engine"] for p in status["table"]], ["C", "B", "A"])
        games = json.loads(self.ok("games", {"run": "plain", "engine": "A", "result": "losses"}))["games"]
        self.assertEqual([g["game"] for g in games], [3, 2])
        [timed] = json.loads(self.ok("games", {"run": "plain", "ending": "time"}))["games"]
        self.assertEqual(timed["game"], 3)
        odd = json.loads(self.ok("games", {"run": "plain", "conspicuous": True}))["games"]
        self.assertEqual([(g["game"], g["why"]) for g in odd],
                         [(3, "lost on time"), (2, "A saw 95 % to win and did not win")])
        one = json.loads(self.ok("game", {"run": "plain", "game": 2}))
        self.assertIn("2. W C3 0.1s B5%", one["moves"])
        self.assertEqual(len(one["final_board"]), 9)
        self.refused("game", {"run": "plain", "game": 9}, "no finished game")
        report = self.ok("report", {"run": "plain", "lang": "de"})
        self.assertIn("| 1 | C |", report)
        self.assertIn("A Zeit abgelaufen ×1", report)
        [figures_] = json.loads(self.ok("results", {"part": "progress", "game": "go"}))
        self.assertEqual((figures_["run"], figures_["played"]), ("plain", 3))
        self.assertTrue(json.loads(self.ok("results", {"part": "health", "game": "go"})))
        self.refused("results", {"part": "epd", "game": "go"}, "for Go there are")

    def test_mcp15_fastchess_events_are_chess(self):
        """MCP-15: fastchess writes an events.ndjson too; such a run stays a chess run."""
        put(self.dir, "m/games.pgn", '[White "new"]\n[Black "base"]\n[Result "1-0"]\n\n1. e4 e5 1-0\n\n')
        put(self.dir, "m/events.ndjson", '{"event":"tournament_started"}\n')
        put(self.dir, "other/events.ndjson", '{"event":"tournament_started"}\n')
        [row] = json.loads(self.ok("list_runs"))
        self.assertEqual((row["run"], row["game"]), ("m", "chess"))
        self.assertEqual(json.loads(self.ok("games", {"run": "m"}))["matching"], 1)
        self.assertNotIn('"kind": "go"', self.ok("run_status", {"run": "m"}))
        self.refused("run_status", {"run": "other"}, "no run")

    def test_mcp11_lichess(self):
        self.refused("lichess", {}, "no Lichess bot")
        put(self.dir, "lichess/games.pgn",
            '[White "Bot"]\n[Black "x"]\n[Result "1-0"]\n\n1. e4 { [%eval 0.5,10] } e5 1-0\n\n')
        put(self.dir, "benchlab.ini", "[bot]\naccount = Bot\n")
        out = json.loads(self.ok("lichess"))
        self.assertEqual(out["record"], {"wins": 1, "draws": 0, "losses": 0})
        self.assertEqual(out["recent"][0]["black"], "x")
        self.assertEqual(json.loads(self.ok("games", {"run": "lichess", "result": "losses"}))["matching"], 0)

    def test_mcp12_tournaments_and_go(self):
        for name in ("a", "b", "c"):
            path = put(self.dir, "engines/" + name, '#!%s\nprint("id name Stub %s\\nuciok")\n' % (PYTHON, name))
            os.chmod(path, 0o755)
        self.assertEqual(json.loads(self.ok("tournament_options"))["engines"], ["a", "b", "c"])
        out = json.loads(self.ok("start_tournament", {"kind": "roundrobin", "engines": ["a", "b", "c"],
                                                      "prepare_only": True}))
        self.assertTrue(os.path.isfile(os.path.join(self.dir, out["run"], "run.json")))
        self.refused("start_tournament", {"kind": "roundrobin", "engines": ["a", "b", "/bin/sh"]}, "from the list")
        self.refused("start_go_match", {"new": "new", "base": "base"}, "sigo-match not found")
        import test_go
        test_go.GoMatch.fake_match(self)
        put(self.dir, "benchlab.ini", "[paths]\nsigo_match = sigo-match\n")
        self.refused("start_go_match", {"new": "/bin/sh", "base": "base"}, "outside")
        run = json.loads(self.ok("start_go_match", {"new": "new", "base": "base", "games": 10}))["run"]
        self.addCleanup(self.call, "stop_test", {"run": run})
        self.assertTrue(json.loads(self.ok("run_status", {"run": run}))["running"])
        self.assertIn("Games: 1/10", self.ok("report", {"run": run}))
        self.assertIn("stopped", self.ok("stop_test", {"run": run}))
        self.assertFalse(json.loads(self.ok("run_status", {"run": run}))["running"])
        # a prepared Go match goes into the queue like a chess test
        waiting = json.loads(self.ok("start_go_match", {"new": "new", "base": "base", "games": 10, "name": "later",
                                                        "prepare_only": True}))["run"]
        self.ok("queue_add", {"run": waiting})
        items = json.loads(self.ok("queue"))["items"]
        self.assertEqual([i.get("game") for i in items if i["key"] == "runs/" + waiting], ["go"])

    def test_mcp13_tuning(self):
        put(self.dir, "engine.py", "#!%s\nimport time\ntime.sleep(60)\n" % PYTHON)
        os.chmod(os.path.join(self.dir, "engine.py"), 0o755)
        self.refused("start_tuning", {"method": "bayes", "engine": "engine.py", "name": "x"}, "params")
        self.refused("start_tuning", {"method": "spsa", "engine": "engine.py", "name": "../x"}, "name may hold")
        self.refused("start_tuning", {"method": "spsa", "engine": "/bin/sh", "name": "x"}, "outside")
        self.refused("stop_tuning", {"name": "x"}, "no optimization")
        # a process this server did not start is not stopped, whatever the pid file says
        put(self.dir, "tuning/x/pid", str(os.getpid()))
        self.refused("stop_tuning", {"name": "x"}, "no optimization")

    def test_mcp14_machine_log_and_report(self):
        state = json.loads(self.ok("machine_status"))
        self.assertGreater(state["disk_bytes"]["free"], 0)
        self.assertIn("busy", state)
        put(self.dir, "m/games.pgn", '[White "new"]\n[Black "base"]\n[Result "0-1"]\n\n1. e4 e5 0-1\n\n')
        put(self.dir, "m/output.txt", "Started game 1 of 2 (new vs base)\n"
            "Finished game 1 (new vs base): 0-1 {White loses on time}\nWarning; something\nfine\n")
        log = json.loads(self.ok("run_log", {"run": "m"}))
        self.assertEqual((log["failures"], log["findings"]), ({"new: time": 1}, 2))
        self.assertEqual(log["last_lines"][-1], "fine")
        report = self.ok("report", {"run": "m", "lang": "de"})
        self.assertIn("Siege / Remis / Niederlagen: 0 / 0 / 1", report)
        self.assertIn("new time ×1", report)
        self.refused("run_log", {"run": "../x"}, "name may hold")


class Documentation(unittest.TestCase):
    def read(self, name):
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            return f.read()

    def test_doc1_both_languages(self):
        for name in ("README", "INSTALL", "help"):
            for file in (name + ".md", name + "_de.md"):
                self.assertTrue(self.read(file).startswith("#"), file)

    def test_doc2_help_names_every_option_and_key(self):
        words = {"--" + o for tool in glob.glob(os.path.join(ROOT, "*", "*.py"))
                 if os.path.basename(os.path.dirname(tool)) not in ("tests", "tools")
                 for o in re.findall(r'add_argument\(\s*"--([a-z0-9-]+)"', self.read(tool))}
        words |= {key for keys in benchlab_config.DEFAULTS.values() for key in keys}
        for file in ("help.md", "help_de.md"):
            text = self.read(file)
            missing = sorted(w for w in words if not re.search(re.escape(w) + r"(?![a-z0-9-])", text))
            self.assertEqual(missing, [], file)


if __name__ == "__main__":
    unittest.main()
