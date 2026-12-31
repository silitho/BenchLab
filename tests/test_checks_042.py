"""Acceptance tests of BenchLab 0.42.0 (SPEC CHECK-5 to CHECK-7, EPD-4, DEPTH-1 and DEPTH-2)."""

import json
import os
import sys
import unittest

from test_benchlab import PYTHON, ROOT, Folder, put

sys.path.insert(0, os.path.join(ROOT, "check"))
sys.path.insert(0, os.path.join(ROOT, "watch"))

import chessmini  # noqa: E402
import probe  # noqa: E402

CHECK = os.path.join(ROOT, "check", "check.py")
EPD = os.path.join(ROOT, "epd", "epd.py")
DEPTH = os.path.join(ROOT, "bench", "depth.py")
MATE = '6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - '

# A stub engine: ANSWER(words, fen) gives the lines for a command, the last legal move is played.
STUB = """#!%s
import sys
sys.path.insert(0, %r)
import chessmini
fen = chessmini.Board().fen()
for line in sys.stdin:
    w = line.split()
    if w[:1] == ["uci"]:
        print("id name Stub\\nuciok")
    elif w[:1] == ["isready"]:
        print("readyok")
    elif w[:2] == ["position", "fen"]:
        fen = " ".join(w[2:])
    elif w[:1] == ["quit"]:
        QUIT
        break
    else:
        ANSWER
    sys.stdout.flush()
"""


class Stubbed(Folder):
    def stub(self, name, answer="pass", quit_="pass"):
        text = (STUB % (PYTHON, os.path.join(ROOT, "watch"))).replace("ANSWER", answer).replace("QUIT", quit_)
        path = put(self.dir, name, text)
        os.chmod(path, 0o755)
        return path


def material(extra=0):
    """An 'eval' that counts the material for the side to move; extra is added for White only."""
    return ("""if w[:1] == ["eval"]:
            b = chessmini.Board(fen)
            v = sum({"p": 1, "n": 3, "b": 3, "r": 5, "q": 9}.get(x.lower(), 0) * (1 if x.isupper() else -1)
                    for x in b.b if x.isalpha()) + %d
            print("Eval (side to move): %%d" %% (v if b.white else -v))""" % extra)


class CheckRun(Stubbed):
    def check(self, engine, *extra):
        os.chmod(put(self.dir, "fc", "#!%s\nprint('Passed Step 1: Start')\n" % PYTHON), 0o755)
        out = self.run_tool(CHECK, "--engine", engine, "--fastchess", "./fc", "--qapla", "", "--perft-depth", "0",
                            "--no-stress", "--json", *extra)
        data = json.loads(out.stdout)
        data["states"] = {c["name"]: c for c in data["checks"]}
        return data

    def test_check5_a_report_fails_even_if_the_engine_goes_on(self):
        for i, report in enumerate(("search.cpp:12:7: runtime error: signed integer overflow",
                                    "==1==ERROR: AddressSanitizer: heap-use-after-free",
                                    "WARNING: ThreadSanitizer: data race (pid=1)",
                                    "==1==WARNING: MemorySanitizer: use-of-uninitialized-value",
                                    "==1==ERROR: LeakSanitizer: detected memory leaks")):
            engine = self.stub("bad%d" % i, "if w[:1] == ['eval']:\n            print(%r, file=sys.stderr, flush=True)"
                               "\n            print('Eval (side to move): 0')" % report)
            data = self.check(engine)
            self.assertEqual(data["exit"], 1, data)
            self.assertIn(report, " ".join(data["states"]["sanitizer reports"]["notes"]))

    def test_check5_a_report_after_quit_counts(self):
        report = "==1==ERROR: LeakSanitizer: detected memory leaks"
        engine = self.stub("leak", material(), "print(%r, file=sys.stderr, flush=True)" % report)
        data = self.check(engine)
        self.assertEqual(data["exit"], 1, data)

    def test_check5_ordinary_output_is_no_report(self):
        engine = self.stub("ok", material() + "\n        print('info string runtime error: none')")
        data = self.check(engine)
        self.assertEqual(data["exit"], 0, data)
        self.assertEqual(data["states"]["sanitizer reports"]["state"], "passed")

    def test_check6_perft_and_stress_keep_their_exchange(self):
        out = self.run_tool(CHECK, "--engine", os.path.join(ROOT, "tests", "fake_engine.py"), "--fastchess", "",
                            "--qapla", "", "--json")
        folder = os.path.join(self.dir, json.loads(out.stdout)["folder"])
        for name, sent, got in (("perft.log", "> go perft 2", "< readyok"), ("stress.log", "> xyzzy", "< bestmove")):
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                text = f.read()
            self.assertIn(sent, text, name)
            self.assertIn(got, text, name)

    def test_check3_a_count_printed_after_readyok(self):
        late = self.stub("late", """if w[:2] == ["go", "perft"]:
            import threading, time, probe
            n = {f: c for _, f, c in probe.PERFT}[fen][int(w[2])]
            threading.Thread(target=lambda: (time.sleep(0.2), print("Nodes searched: %d" % n, flush=True))).start()
        elif w[:1] == ["perft"]:
            print("Unknown command")""")
        with open(late, encoding="utf-8") as f:
            text = f.read().replace("import chessmini", "sys.path.insert(0, %r)\nimport chessmini" %
                                    os.path.join(ROOT, "check"))
        put(self.dir, "late", text)
        self.assertEqual(probe.perft(late, [], 2), ("passed", ["6 positions up to depth 2 with 'go perft'"]))

    def test_check7_mirrored_positions(self):
        even = self.check(self.stub("even", material()))
        self.assertEqual((even["exit"], even["states"]["eval symmetry"]["state"]), (0, "passed"), even)
        lop = self.check(self.stub("lop", material(1)))
        self.assertEqual((lop["exit"], lop["states"]["eval symmetry"]["state"]), (1, "failed"), lop)
        notes = " ".join(lop["states"]["eval symmetry"]["notes"])
        self.assertIn("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w", notes)
        self.assertIn("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR b", notes)
        self.assertTrue(os.path.isfile(os.path.join(self.dir, lop["folder"], "eval.log")))

    def test_check7_stockfish_form_and_skipping(self):
        white = material().replace('print("Eval (side to move): %d" % (v if b.white else -v))',
                                   'print("Final evaluation       %+.2f (white side) [scaled]" % v)')
        data = self.check(self.stub("sf", white))
        self.assertEqual(data["states"]["eval symmetry"]["state"], "passed", data)
        none = self.check(self.stub("none"))
        self.assertEqual((none["exit"], none["states"]["eval symmetry"]["state"]), (0, "skipped"), none)
        off = self.check(self.stub("off", material(1)), "--no-eval")
        self.assertEqual(off["exit"], 0, off)
        self.assertNotIn("eval symmetry", off["states"])

    def test_check7_mirror(self):
        self.assertEqual(probe.mirror("r3k2r/8/8/3pP3/8/8/8/4K2R w Kkq d6 0 1"),
                         "4k2r/8/8/8/3Pp3/8/8/R3K2R b KQk d3 0 1")


class Mates(Stubbed):
    def run_suite(self, lines, answer, *extra):
        put(self.dir, "m.epd", "".join(MATE + x + "\n" for x in lines))
        engine = self.stub("engine", answer)
        out = self.run_tool(EPD, "run", "--engine", engine, "--suite", "m.epd", "--json", *extra)
        return json.loads(out.stdout)

    @staticmethod
    def says(score, move="d1d8"):
        return ("if w[:1] == ['go']:\n            print('info depth 3 %s pv %s')\n            print('bestmove %s')"
                % (score, move, move))

    def test_epd4_found_longer_shorter_missed(self):
        lines = ['dm 2; id "a";']
        for score, key, solved in (("score mate 2", "found", 1), ("score mate 3", "longer", 0),
                                   ("score mate 1", "shorter", 0), ("score cp 500", "missed", 0),
                                   ("score mate -2", "missed", 0)):
            data = self.run_suite(lines, self.says(score))
            self.assertEqual(data["result"]["solved"], solved, score)
            self.assertEqual(data["result"]["mates"][key], 1, score)

    def test_epd4_the_last_exact_score_counts(self):
        answer = ("if w[:1] == ['go']:\n            print('info depth 1 score mate 2')\n"
                  "            print('info depth 2 score cp 30')\n"
                  "            print('info depth 3 score mate 2 lowerbound')\n            print('bestmove d1d8')")
        self.assertEqual(self.run_suite(["dm 2;"], answer)["result"]["solved"], 0)

    def test_epd4_the_move_must_agree(self):
        data = self.run_suite(['dm 1; bm Rd8+;'], self.says("score mate 1", "d1d7"))
        self.assertEqual((data["result"]["solved"], data["result"]["mates"]["found"]), (0, 1))

    def test_epd4_go_mate(self):
        answer = ("if w[:2] == ['go', 'mate']:\n            print('info score mate ' + w[2])\n"
                  "            print('bestmove d1d8')\n        elif w[:1] == ['go']:\n            print('bestmove d1d8')")
        self.assertEqual(self.run_suite(["dm 3;", "bm Rd8+;"], answer, "--go-mate")["result"]["solved"], 2)
        self.assertEqual(self.run_suite(["dm 3;"], answer)["result"]["solved"], 0)

    def test_epd4_bad_dm_is_refused(self):
        for bad in ("dm 0;", "dm x;"):
            self.assertEqual(self.run_suite([bad], "pass")["exit"], 2, bad)
            self.assertFalse(os.path.exists(os.path.join(self.dir, "epd_history.json")))


class Depth(Stubbed):
    def engine(self, name, nodes, move):
        # 'move' is an index into the legal moves, so that two builds can differ
        return self.stub(name, """if w[:1] == ["go"]:
            b = chessmini.Board(fen)
            m = sorted(chessmini.name(x[0]) + chessmini.name(x[1]) for x in b.pseudo() if b.legal(x))[%d]
            assert w[1] == "depth"
            print("info depth %%s seldepth 9 nodes %d score cp 0 pv %%s" %% (w[2], m))
            print("bestmove " + m)""" % (move, nodes))

    def test_depth1_nodes_time_and_changed_moves(self):
        out = self.run_tool(DEPTH, "--new", self.engine("new", 50, 1), "--base", self.engine("base", 100, 0),
                            "--depth", "4", "--json")
        data = json.loads(out.stdout)
        self.assertEqual(data["exit"], 0, out.stderr)
        self.assertEqual(data["depth"], 4)
        n = len(data["positions"])
        self.assertEqual(n, len(probe.PERFT))
        self.assertEqual((data["new_nodes"], data["base_nodes"], data["node_ratio"], data["changed"]),
                         (50 * n, 100 * n, 0.5, n))
        first = data["positions"][0]
        self.assertEqual((first["new"]["nodes"], first["new"]["seldepth"], first["base"]["nodes"]), (50, 9, 100))
        self.assertIn("time", first["new"])
        self.assertIn("best", first["base"])

    def test_depth2_own_positions_and_errors(self):
        engine = self.engine("e", 10, 0)
        put(self.dir, "p.epd", "# two\n%s bm Rd8+;\nrnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1\n"
            % MATE.strip())
        out = self.run_tool(DEPTH, "--new", engine, "--base", engine, "--positions", "p.epd", "--json")
        data = json.loads(out.stdout)
        self.assertEqual((len(data["positions"]), data["changed"], data["node_ratio"]), (2, 0, 1.0), out.stderr)
        put(self.dir, "bad.epd", "nonsense\n")
        self.assertEqual(self.run_tool(DEPTH, "--new", engine, "--base", engine, "--positions", "bad.epd").returncode, 2)
        silent = self.stub("silent", "if w[:1] == ['go']:\n            print('bestmove e2e4')")
        self.assertEqual(self.run_tool(DEPTH, "--new", silent, "--base", engine).returncode, 2)


if __name__ == "__main__":
    unittest.main()
