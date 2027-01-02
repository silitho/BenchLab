"""Acceptance tests of the Go matches (SPEC GO). The event lines are those sigo-match 0.6.0 writes."""

import json
import os
import subprocess
import sys
import time
import unittest

from test_benchlab import ROOT, Folder, put

sys.path.insert(0, os.path.join(ROOT, "watch"))
import gorun  # noqa: E402
import queuerun  # noqa: E402
import server  # noqa: E402


def start(engines, resumed=0):
    return ('{"type":"start","engines":%s,"size":9,"komi":7.5,"rules":"chinese","resumed_pairs":%d}'
            % (json.dumps(engines), resumed))


def game(n, black, white, result, moves=80):
    winner = {"B": '"b"', "W": '"w"'}.get(result[0], "null")
    return ('{"type":"game_start","game":%d,"black":"%s","white":"%s","opening":["E5","C3"]}\n'
            '{"type":"move","game":%d,"ply":%d,"color":"b","move":"G7","seconds":0.100}\n'
            '{"type":"game_end","game":%d,"black":"%s","white":"%s","result":"%s","winner":%s,"moves":%d}'
            % (n, black, white, n, moves, n, black, white, result, winner, moves))


STATS = ('{"type":"stats","first":"new","second":"old","games":2,"wins":2,"losses":0,"draws":0,'
         '"pairs":[0, 0, 0, 0, 1],"elo":1199.83,"margin":400.00,"los":0.9990,"llr":0.4700}')
RUNNING = ('{"type":"game_start","game":3,"black":"new","white":"old","opening":["E5"]}\n'
           '{"type":"move","game":3,"ply":12,"color":"w","move":"C3","seconds":0.200}')


GOTUNE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "spsa", "gotune.py")
# Stands in for sigo-match: the side whose c_puct is nearer 0.8 wins more often.
FAKE_MATCH = '''#!/usr/bin/env python3
import json, random, re, sys
a = sys.argv
if "--fail" in a:
    sys.exit("no such engine")
get = lambda n: a[a.index(n) + 1]
rng = random.Random(int(get("--seed")))
def strength(command):
    return -abs(float(re.search(r"c_puct=([0-9.]+)", command).group(1)) - 0.8)
p = 0.5 + 0.6 * (strength(get("--new")) - strength(get("--base")))
with open(get("--events"), "w") as f:
    for g in range(1, int(get("--games")) + 1):
        black, white = ("neu", "alt") if g % 2 else ("alt", "neu")
        won = "neu" if rng.random() < p else "alt"
        f.write(json.dumps({"type": "game_end", "game": g, "black": black, "white": white,
                            "result": "B+R" if won == black else "W+R", "winner": "b" if won == black else "w"},
                           separators=(",", ":")) + "\\n")
'''


class GoMatch(Folder):
    def events(self, *lines, folder="change", mode="w"):
        os.makedirs(os.path.join(self.dir, "runs", folder), exist_ok=True)
        path = os.path.join(self.dir, "runs", folder, "events.ndjson")
        with open(path, mode, encoding="utf-8") as f:
            f.write("".join(line + "\n" for line in lines))
        return path

    def watch(self):
        class Arguments:
            root = self.dir
            cache = queue = bot_log = bot_pgn = ordo = events = config = None
        return server.Watch(Arguments, server.benchlab_config.load(None, self.dir))

    def test_go1_only_files_of_sigo_match(self):
        self.events(start(["new", "old"]))
        self.events('{"event":"tournament_started"}', folder="chess")
        put(os.path.join(self.dir, "runs", "change"), "run.json", '{"title": "Change"}')
        go = gorun.GoMatches(self.dir)
        self.assertEqual(list(go.find()), ["runs/change"])
        watch = self.watch()
        state = json.loads(watch.state("en"))
        self.assertEqual([r["title"] for r in state["go"]], ["Change"])
        self.assertEqual((state["runs"], watch.matches.waiting), ([], []))

    def test_go2_running_needs_a_process_and_no_finish(self):
        path = self.events(start(["new", "old"]))
        go = gorun.GoMatches(self.dir)
        line = "01:00 /x/sigo-match --new a --base b --events %s\n"
        self.assertEqual(go.running(""), set())
        self.assertEqual(go.running(line % path), {"runs/change"})
        self.assertEqual(go.running(line % "runs/change/events.ndjson"), {"runs/change"})
        self.assertEqual(go.running(line % "runs/other/events.ndjson"), set())
        self.assertEqual(go.running("01:00 tail -f %s\n" % path), set())
        self.events('{"type":"finished","verdict":"H1"}', mode="a")
        self.assertEqual(go.running(line % path), set())

    def test_go3_figures_of_a_match_of_two(self):
        self.events(start(["new", "old"]), game(1, "new", "old", "B+3.5"), game(2, "old", "new", "W+R"),
                    STATS, RUNNING)
        go = gorun.GoMatches(self.dir)
        run = go.get("runs/change")
        data = run.summary(True)
        self.assertEqual((data["size"], data["komi"], data["rules"], data["played"]), (9, 7.5, "chinese", 2))
        self.assertEqual([data["duel"][k] for k in ("wins", "losses", "draws", "elo", "margin", "llr")],
                         [2, 0, 0, 1199.83, 400.0, 0.47])
        live, = data["live"]
        self.assertEqual({k: live[k] for k in ("number", "black", "white", "moves")},
                         {"number": 3, "black": "new", "white": "old", "moves": 12})
        self.assertEqual(data["curve"], [[2, 0.47]])
        self.assertIsNone(data["verdict"])
        self.events('{"type":"finished","verdict":"H0"}', mode="a")
        run.update()
        self.assertEqual((run.summary(False)["verdict"], run.summary(False)["live"]), ("H0", []))

    def test_go4_resumed_and_restarted(self):
        self.events(start(["new", "old"]), game(1, "new", "old", "B+1.5"))
        go = gorun.GoMatches(self.dir)
        run = go.get("runs/change")
        # The first pair was cut off: its game is played again.
        self.events(start(["new", "old"], 1), game(1, "new", "old", "W+2.5"), mode="a")
        run.update()
        self.assertEqual((len(run.games), run.games[1]["result"]), (1, "W+2.5"))
        self.events(start(["new", "old"]), mode="a")
        run.update()
        self.assertEqual(run.games, {})

    def test_go5_tournament_page(self):
        self.events(start(["A", "B", "C"]), game(1, "A", "B", "B+10.5"), game(2, "B", "A", "W+4.5"),
                    game(3, "A", "C", "B+R"), game(4, "C", "A", "0"), game(5, "B", "C", "B+2.5"),
                    game(6, "C", "B", "W+T"), folder="cup")
        data = json.loads(self.watch().tournaments("", "en"))
        self.assertEqual([r["id"] for r in data["list"]], ["runs/cup"])
        t = data["tournament"]
        self.assertEqual((t["game"], t["played"], t["total"], t["size"]), ("go", 6, None, 9))
        a, b, c = t["players"]
        self.assertEqual([p["name"] for p in t["players"]], ["A", "B", "C"])
        self.assertEqual((a["points"], a["wins"], a["draws"], a["losses"]), (3.5, 3, 1, 0))
        self.assertEqual((a["first"], a["second"]), ([2, 2], [1.5, 2]))
        # A: +10.5 as Black, +4.5 as White, a jigo; the resigned game has no lead in points.
        self.assertEqual((a["margin"], b["margin"], c["margin"]), (5.0, -4.2, -1.2))
        self.assertEqual(t["cells"][0][1]["margin"], 7.5)

    def test_go6_what_the_start_event_says(self):
        start_061 = ('{"type":"start","engines":["A","B","C"],"size":9,"komi":7.5,"rules":"chinese",'
                     '"resumed_pairs":0,"tournament":"gauntlet","seeds":1,"rounds":2,"games":8,'
                     '"time":[{"main":0,"period":1,"stones":1},null,null],"sprt":null}')
        self.events(start_061, game(1, "A", "B", "W+1.5"), folder="cup")
        data = json.loads(self.watch().tournaments("", "en"))["tournament"]
        self.assertEqual((data["kind"], data["total"], data["time"][0]["period"]), ("gauntlet", 8, 1))
        self.assertEqual([p["name"] for p in data["players"]], ["A", "B", "C"])  # the seed first, also behind
        self.events('{"type":"start","engines":["new","old"],"size":9,"komi":7.5,"rules":"chinese",'
                    '"resumed_pairs":0,"tournament":"duel","seeds":null,"rounds":null,"games":100,'
                    '"time":[null,null],"sprt":{"elo0":0,"elo1":10,"alpha":0.05,"beta":0.05,'
                    '"lower":-2.9444,"upper":2.9444}}')
        go = gorun.GoMatches(self.dir)
        run = go.get("runs/change").summary(False)
        self.assertEqual((run["total"], run["sprt"]["upper"], run["no_sprt"]), (100, 2.9444, False))
        self.events(start(["new", "old"]), folder="old")
        run = gorun.GoMatches(self.dir).get("runs/old").summary(False)
        self.assertEqual((run["total"], run["sprt"], run["no_sprt"], run["time"]), (None, None, False, None))

    def test_go7_board_of_a_game_being_played(self):
        moves = "".join('\n{"type":"move","game":1,"ply":%d,"color":"%s","move":"%s","seconds":0.1}' % m
                        for m in ((3, "w", "B1"), (4, "b", "pass"), (5, "w", "J9")))
        self.events(start(["new", "old"]),
                    '{"type":"game_start","game":1,"black":"new","white":"old","opening":["E5","A1"]}' + moves)
        go = gorun.GoMatches(self.dir)
        run = go.get("runs/change")
        live, = run.summary(True)["live"]
        self.assertEqual(live["board"][8], "ww.......")  # row 1 is at the bottom
        self.assertEqual((live["board"][4], live["board"][0]), ("....b....", "........w"))  # J is the ninth column
        self.assertEqual(live["last"], {"color": "w", "move": "J9", "point": (8, 0)})
        self.events('{"type":"move","game":1,"ply":6,"color":"b","move":"pass","seconds":0.1}', mode="a")
        run.update()
        live, = run.summary(True)["live"]
        self.assertEqual((live["moves"], live["last"]["move"], live["last"]["point"]), (6, "pass", None))

    def test_go7_captured_stones_are_taken_off(self):
        # A group of two in the corner loses its last liberty.
        rows, captured = gorun.position(5, [("w", "A1"), ("b", "A2"), ("w", "B1"), ("b", "B2"), ("b", "C1")])
        self.assertEqual((rows[4], rows[3], captured), ("..b..", "bb...", {"b": 2, "w": 0}))
        # A stone that takes is not without liberties itself (ko shape).
        rows, captured = gorun.position(5, [("b", "B1"), ("w", "C1"), ("b", "A2"), ("w", "B2"), ("w", "A1")])
        self.assertEqual((rows[4], rows[3], captured), ("w.w..", "bw...", {"b": 0, "w": 1}))
        # Suicide, where the rules allow it: the own stones come off and count for the other side.
        rows, captured = gorun.position(5, [("w", "A2"), ("w", "B1"), ("b", "A1")])
        self.assertEqual((rows[4], captured), (".w...", {"b": 0, "w": 1}))

    def test_go8_a_folder_with_go_matches_only(self):
        self.assertFalse(json.loads(self.watch().state("en"))["go_only"])  # an empty folder stays as it was
        self.events(start(["new", "old"]), game(1, "new", "old", "B+1.5"), '{"type":"finished","verdict":"H1"}')
        state = json.loads(self.watch().state("en"))
        self.assertEqual((state["go_only"], state["go_week"]), (True, ["H1"]))
        put(os.path.join(self.dir, "lichess"), "games.pgn", '[White "a"]\n[Black "b"]\n[Result "1-0"]\n\n1. e4 1-0\n')
        self.assertFalse(json.loads(self.watch().state("en"))["go_only"])  # chess games beside it

    def test_go9_replay_of_a_finished_game(self):
        self.events(start(["new", "old"]), game(1, "new", "old", "B+3.5", moves=3))
        watch = self.watch()
        self.assertEqual(json.loads(watch.game_rows("runs/change"))["games"],
                         [{"n": 1, "white": "old", "black": "new", "result": "B+3.5"}])
        data = json.loads(watch.game("runs/change", 1))
        # Empty board, the two moves of the opening (E5, C3), then G7.
        self.assertEqual((data["size"], data["tags"]["Result"], len(data["plies"])), (9, "B+3.5", 4))
        self.assertEqual(data["plies"][0]["board"], ["." * 9] * 9)
        self.assertEqual([p["last"]["move"] for p in data["plies"][1:]], ["E5", "C3", "G7"])
        self.assertEqual(data["plies"][3]["board"][2], "......b..")
        self.assertIsNone(watch.game("runs/change", 2))

    def fake_match(self, seconds=60):
        """A stand-in for sigo-match: writes the start event and a state file, then waits."""
        path = os.path.join(self.dir, "sigo-match")
        with open(path, "w", encoding="utf-8") as f:
            f.write("#!%s\n" % sys.executable + """import sys, time
args = sys.argv[1:]
value = lambda name: args[args.index(name) + 1]
if "--broken" in args:
    sys.exit("no such engine")
open(value("--state"), "a").write("settings\\n")
open(value("--events"), "a").write('{"type":"start","engines":["new","old"],"size":9,"komi":7.5,'
                                  '"rules":"chinese","resumed_pairs":0,"games":10}\\n'
                                  '{"type":"game_end","game":1,"black":"new","white":"old","result":"B+1.5",'
                                  '"winner":"b","moves":1}\\n')
time.sleep(%d)
""" % seconds)
        os.chmod(path, 0o755)
        return path

    def prepare(self, *args):
        done = self.run_tool(os.path.join(ROOT, "sprt", "gomatch.py"), "prepare", "--name", "change", "--",
                             self.fake_match(), *args)
        self.assertEqual(done.returncode, 0, done.stderr)
        return "runs/" + os.listdir(os.path.join(self.dir, "runs"))[0]

    def test_go10_a_prepared_match_waits_in_the_queue_and_is_started(self):
        folder = self.prepare()
        state = json.loads(self.watch().state("en"))
        item, = state["queue"]["items"]
        self.assertEqual((item["folder"], item["state"], item["title"]), (folder, "geplant", "change"))
        self.assertEqual((state["go_only"], state["sources"], state["go"]), (True, [], []))
        queue = put(self.dir, "queue.json", '{"items": []}')
        done = self.run_tool(os.path.join(ROOT, "watch", "queuerun.py"), "--root", self.dir, "--queue", queue,
                             "--once")
        path = os.path.join(self.dir, folder)
        self.addCleanup(self.run_tool, os.path.join(ROOT, "sprt", "gomatch.py"), "stop", path)
        self.assertEqual(done.stdout.splitlines()[-1:], ["started " + folder], done.stderr)  # "nice" adds a warning
        watch = self.watch()
        item, = json.loads(watch.state("en"))["queue"]["items"]
        self.assertEqual((item["state"], item["total_games"]), ("läuft", 10))
        runs = watch.control = server.control.Control(self.dir)
        self.assertEqual([r["state"] for r in runs.runs()], ["running"])
        # While it runs, nothing else is started; it can be stopped and continued.
        self.assertIn("running", server.queuerun.busy(self.dir))
        self.assertTrue(runs.act("stop", folder)[0])
        self.assertEqual([r["state"] for r in runs.runs()], ["stopped"])
        item, = json.loads(self.watch().state("en"))["queue"]["items"]
        self.assertEqual(item["state"], "angehalten")
        self.assertTrue(runs.act("resume", folder)[0])
        self.assertEqual([r["state"] for r in runs.runs()], ["running"])

    def test_go10_a_match_that_cannot_start_and_wrong_commands(self):
        folder = self.prepare("--broken")
        done = self.run_tool(os.path.join(ROOT, "sprt", "gomatch.py"), "resume", folder)
        self.assertEqual(done.returncode, 2)
        self.assertIn("no such engine", done.stderr)
        for args in (["--", "sigo-match-is-missing"], ["--", self.fake_match(), "--events", "x"], []):
            done = self.run_tool(os.path.join(ROOT, "sprt", "gomatch.py"), "prepare", *args)
            self.assertEqual(done.returncode, 2, args)

    def state(self):
        return json.loads(self.watch().state("en"))

    def test_go11_figures_for_the_dashboard(self):
        stats = ('{"type":"stats","first":"a","second":"b","games":4,"wins":2,"losses":1,"draws":1,'
                 '"pairs":[0, 0, 1, 1, 0],"elo":95.4,"margin":210.00,"los":0.8,"llr":0.1}')
        self.events(start(["a", "b"]), game(1, "a", "b", "W+T"), game(2, "b", "a", "B+F"),
                    game(3, "a", "b", "B+2.5"), game(4, "b", "a", "0"), stats)
        board = self.state()["go_board"]
        rows = {r["engine"]: r for r in board["engines"]}
        # "a" lost the first game on time and the second by failure; "b" lost neither way.
        self.assertEqual((rows["a"]["games"], rows["a"]["time"], rows["a"]["failure"]), (4, 1, 1))
        self.assertEqual((rows["b"]["time"], rows["b"]["failure"]), (0, 0))
        self.assertEqual((rows["a"]["seconds"], rows["a"]["longest"]), (0.1, 0.1))
        (row,) = board["opponents"]
        self.assertEqual((row["engine"], row["opponent"], row["games"], row["score"], row["elo"]),
                         ("a", "b", 4, 62.5, 95.4))

    def test_go11_new_against_old_is_a_test_and_no_opponent(self):
        self.events(start(["neu", "alt"]), game(1, "neu", "alt", "B+1.5"),
                    STATS.replace('"new","second":"old"', '"neu","second":"alt"'))
        data = self.state()
        self.assertEqual(data["go_board"]["opponents"], [])
        self.assertIsNone(data["go_board"]["ratings"])
        self.assertEqual([r["engine"] for r in data["go_board"]["engines"]], ["neu", "alt"])
        self.assertEqual(data["go"][0]["duel"]["pairs"], [0, 0, 0, 0, 1])

    def test_go3_a_game_without_its_pair_counts(self):
        self.events(start(["new", "old"]), game(1, "new", "old", "B+3.5"), game(2, "old", "new", "W+R"), STATS,
                    game(3, "new", "old", "W+R"))
        duel = self.state()["go"][0]["duel"]
        self.assertEqual([duel[k] for k in ("games", "wins", "losses", "draws")], [3, 2, 1, 0])

    def test_go11_go_is_not_added_to_chess(self):
        self.events(start(["a", "b"]), game(1, "a", "b", "W+T"))
        put(os.path.join(self.dir, "chess"), "games.pgn",
            '[White "new"]\n[Black "base"]\n[Result "1-0"]\n\n1. e4 e5 1-0\n\n')
        data = self.state()
        self.assertFalse(data["go_only"])
        self.assertEqual([r["id"] for r in data["health"]], ["chess"])  # the chess figures are only chess
        self.assertEqual(data["health"][0]["games"], 1)
        self.assertEqual(len(data["go_board"]["engines"]), 2)

    def tune(self, *words):
        fake = put(self.dir, "fake/sigo-match", FAKE_MATCH)
        os.chmod(fake, 0o755)
        os.makedirs(os.path.join(self.dir, "go"), exist_ok=True)
        return subprocess.run([sys.executable, GOTUNE, *words[:1], "--match", fake, "--engine", "sigo", *words[1:]],
                              capture_output=True, text=True, cwd=os.path.join(self.dir, "go"))

    def test_go12_spsa_moves_towards_the_better_setting(self):
        words = ("spsa", "--param", "c_puct,0.3,0.05,1.5,0.2,0.05", "--pairs", "8")
        first = self.tune(*words, "--iterations", "10")
        self.assertEqual(first.returncode, 0, first.stderr)
        more = self.tune(*words, "--iterations", "30")  # goes on from its state file
        self.assertIn("iteration 11/30: ", more.stdout)
        self.assertNotIn("iteration 1/30: ", more.stdout)
        value = float(more.stdout.split("--set c_puct=")[1])
        self.assertGreater(value, 0.35)  # the stand-in plays better near 0.8
        put(os.path.join(self.dir, "go"), "spsa.log", first.stdout + more.stdout)
        data = self.state()
        (tuning,) = data["tuning"]
        self.assertTrue(tuning["go"])
        self.assertEqual(tuning["params"][0]["name"], "c_puct")
        self.assertTrue(data["go_only"])

    def test_go12_bayes_with_fractions(self):
        done = self.tune("bayes", "--param", "c_puct,0.05,1.5,0.3", "--iterations", "12")
        self.assertEqual(done.returncode, 0, done.stderr)
        best = float(done.stdout.split("--set c_puct=")[1])
        self.assertTrue(0.55 < best < 1.05, best)
        data = self.state()
        (view,) = data["bayes"]
        self.assertTrue(view["go"])
        self.assertEqual(view["params"][0]["start"], 0.3)
        self.assertEqual(view["params"][0]["line"][-1][0], 1.5)
        self.assertTrue(data["go_only"])

    def test_go12_wrong_settings_and_a_match_that_fails(self):
        for words, said in ((("spsa", "--param", "c_puct,2,0,1,0.1"), "min <= value <= max"),
                            (("bayes", "--param", "c_puct,0,1"), "name,min,max,start")):
            done = self.tune(*words)
            self.assertEqual(done.returncode, 2)
            self.assertIn(said, done.stderr)
        done = self.tune("spsa", "--param", "c_puct,0.3,0,1,0.1", "--iterations", "1", "--", "--fail")
        self.assertEqual(done.returncode, 2)
        self.assertIn("sigo-match failed: no such engine", done.stderr)

    def queued(self, *options):
        fake = put(self.dir, "fake/sigo-match", "#!/bin/sh\n")
        os.chmod(fake, 0o755)
        subprocess.run([sys.executable, os.path.join(ROOT, "sprt", "gomatch.py"), "prepare", "--runs",
                        os.path.join(self.dir, "queued"), "--", fake, "--new", "a", "--base", "b", *options],
                       check=True, capture_output=True)
        queue = self.state()["queue"]
        (item,) = [i for i in queue["items"] if i["folder"].startswith("queued")]
        return item

    def test_go13_a_waiting_match_has_a_duration_from_measured_moves(self):
        # an earlier match: 0.100 s for each move, 80 moves a game
        self.events(start(["new", "old"]), game(1, "new", "old", "B+1.5"), '{"type":"finished","verdict":"none"}')
        item = self.queued("--games", "1000", "--concurrency", "4")
        self.assertEqual(item["total_games"], 1000)
        self.assertEqual(item["total_minutes"], round(1000 * 80 * 0.1 / 4 / 60))
        self.assertTrue(item["at_latest"])  # it may decide before the last game
        self.assertIsNotNone(item["end"])

    def test_go13_without_measurements_from_the_time_control_or_open(self):
        item = self.queued("--games", "100", "--concurrency", "2", "--time", "60,0,0", "--no-sprt")
        self.assertEqual((item["total_minutes"], item["at_latest"]), (100, False))  # 100 games of 2 min, 2 at once

    def test_go13_tournament_games_and_no_basis(self):
        item = self.queued("--rounds", "5", "--engine", "x", "--engine", "y", "--engine", "z")
        self.assertEqual((item["total_games"], item["total_minutes"]), (30, None))

    def test_go14_the_server_starts_a_queued_match_by_itself(self):
        fake = put(self.dir, "fake/sigo-match", "#!/bin/sh\ntouch \"$(dirname \"$0\")/ran\"\n")
        os.chmod(fake, 0o755)
        subprocess.run([sys.executable, os.path.join(ROOT, "sprt", "gomatch.py"), "prepare", "--runs",
                        os.path.join(self.dir, "queued"), "--", fake, "--new", "a", "--base", "b"],
                       check=True, capture_output=True)
        script = os.path.join(ROOT, "watch", "server.py")
        refused = subprocess.run([sys.executable, script, "--root", self.dir, "--autostart"],
                                 capture_output=True, text=True, timeout=30)
        self.assertEqual(refused.returncode, 2)
        self.assertIn("--autostart needs --queue", refused.stderr)
        queue = os.path.join(self.dir, "queue.json")
        server_process = subprocess.Popen([sys.executable, script, "--root", self.dir, "--queue", queue, "--port",
                                           "0", "--autostart", "--autostart-interval", "0.2"],
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            ran = os.path.join(self.dir, "fake", "ran")
            end = time.time() + 30
            while not os.path.exists(ran) and time.time() < end:
                time.sleep(0.2)
            self.assertTrue(os.path.exists(ran))
        finally:
            server_process.terminate()
            server_process.wait(30)
        self.assertFalse(queuerun.running(queue))  # ended with the server

    def test_go16_figures_that_both_games_have(self):
        self.events(start(["a", "b"]), game(1, "a", "b", "B+R"), game(2, "b", "a", "W+2.5"),
                    game(3, "a", "b", "0"), game(4, "b", "a", "B+R"))
        put(os.path.join(self.dir, "chess"), "games.pgn",
            '[White "new"]\n[Black "base"]\n[Result "1-0"]\n\n'
            '1. e4 {+0.20/10 1.000s} e5 {-0.20/10 3.000s} 2. d4 {+0.30/10 2.000s, White wins by adjudication} 1-0\n\n'
            '[White "base"]\n[Black "new"]\n[Result "1/2-1/2"]\n\n1. e4 e5 {Draw by repetition} 1/2-1/2\n\n')
        data = self.state()
        (go,) = data["go_board"]["matches"]
        self.assertEqual((go["games"], go["length"], go["seconds"]), (4, 80, 0.1))
        self.assertEqual((go["black"], go["draws"], go["resigned"]), (50, 25, 50))
        (chess,) = data["health"]
        self.assertEqual((chess["length"], chess["white"], chess["draws"], chess["adjudicated"]), (1.5, 50, 50, 50))
        self.assertEqual(chess["seconds"], 1.5)  # the moves of the version under test: 1 s and 2 s

    def test_go18_engine_health_per_match(self):
        self.events('{"type":"start","engines":["neu","alt"],"size":13,"komi":7.5,"rules":"chinese",'
                    '"time":[{"main":60,"period":0,"stones":0},null]}',
                    game(1, "neu", "alt", "B+R", moves=100), game(2, "alt", "neu", "B+T", moves=50))
        rows = {r["engine"]: r for r in self.state()["go_board"]["engines"]}
        new, old = rows["neu"], rows["alt"]
        self.assertEqual((new["first"], old["first"]), (True, False))
        self.assertEqual((new["length"], new["time"], new["failure"]), (75, 1, 0))
        self.assertEqual(new["cond"], {"size": 13, "time": {"main": 60, "period": 0, "stones": 0}})
        self.assertEqual(old["cond"], {"size": 13, "time": None})
        self.assertEqual((new["visits"], new["per_second"]), (None, None))  # GO-19: an older sigo-match

    def test_go19_search_of_a_newer_sigo_match(self):
        def move(ply, colour, vertex, seconds, search=""):
            return ('{"type":"move","game":1,"ply":%d,"color":"%s","move":"%s","seconds":%s%s}'
                    % (ply, colour, vertex, seconds, search))

        self.events(start(["neu", "alt"]), '{"type":"game_start","game":1,"black":"neu","white":"alt","opening":[]}',
                    move(1, "b", "E5", "0.500", ',"visits":1000,"winrate":0.6000'),
                    move(2, "w", "C3", "0.100", ',"visits":300,"winrate":0.7000'),
                    move(3, "b", "G7", "1.500", ',"visits":5000'),
                    move(4, "w", "C7", "0.100"),
                    '{"type":"game_end","game":1,"black":"neu","white":"alt","result":"B+R","winner":"b","moves":4}')
        watch = self.watch()
        rows = {r["engine"]: r for r in json.loads(watch.state("en"))["go_board"]["engines"]}
        self.assertEqual((rows["neu"]["visits"], rows["neu"]["per_second"]), (3000, 3000))  # 6000 in 2 s
        self.assertEqual((rows["alt"]["visits"], rows["alt"]["per_second"]), (300, 3000))  # only the move with visits
        self.assertEqual((rows["neu"]["seconds"], rows["alt"]["longest"]), (1.0, 0.1))
        plies = json.loads(watch.game("runs/change", 1, "en"))["plies"]
        self.assertEqual([p.get("winrate") for p in plies], [None, 60, 30, None, None])  # of Black

    def test_tourn7_one_game_at_a_time(self):
        self.events(start(["A", "B", "C"]), game(1, "A", "B", "B+R"), folder="cup")
        pgn = "".join('[White "%s"]\n[Black "%s"]\n[Result "1-0"]\n\n1. e4 e5 1-0\n\n' % pair
                      for pair in (("x", "y"), ("y", "z"), ("z", "x")))
        put(os.path.join(self.dir, "chess"), "games.pgn", pgn)
        watch = self.watch()
        for wanted in ("chess", "go"):
            data = json.loads(watch.tournaments("", "en", wanted))
            self.assertEqual(sorted(r["game"] for r in data["list"]), ["chess", "go"])
            self.assertEqual(data["tournament"]["game"], wanted)

    def test_go5_two_engines_are_no_tournament(self):
        self.events(start(["new", "old"]), game(1, "new", "old", "B+1.5"))
        self.assertEqual(json.loads(self.watch().tournaments())["list"], [])


if __name__ == "__main__":
    unittest.main()
