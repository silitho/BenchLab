"""Acceptance tests of the figures over many games and matches (SPEC WATCH-27 to WATCH-29)."""

import json
import os
import sys
import unittest

from test_benchlab import ROOT, Folder, Watch, put

sys.path.insert(0, os.path.join(ROOT, "watch"))
import trends  # noqa: E402

SPRT = {"llr": 0, "lower": -2.94, "upper": 2.94}


def row(name, games=200, llr=None, versus=None, elo=5.0):
    return {"id": name, "changed": len(name), "new": "Mine 2", "stats": {"games": games, "elo": elo, "error": 3.0},
            "sprt": None if llr is None else dict(SPRT, llr=llr), "versus": versus or [], "players": ["base", "new"]}


def pgn(white, black, result, extra="", moves="1. e4 e5"):
    return '[White "%s"]\n[Black "%s"]\n[Result "%s"]\n%s\n%s %s\n\n' % (white, black, result, extra, moves, result)


class Bot(Folder):
    def test_watch27_groups_of_one_game(self):
        import sources
        text = pgn("Bot", "A", "1-0", '[TimeControl "180+2"]\n[WhiteElo "2500"]\n[BlackElo "2300"]\n',
                   "1. e4 { [%clk 0:03:00] } e5 2. Nf3 ( 2. Nf3 { [%eval 0.8,20] } )")
        source = sources.PgnFile(put(self.dir, "games.pgn", text))
        source.update()
        data = trends.bot(source.games, "bot")
        got = {name: [r[0] for r in rows] for name, rows in data["groups"].items()}
        self.assertEqual(got, {"colour": ["Weiß"], "speed": ["Blitz"], "opponent": ["über 100 schwächer"],
                               "exit": ["besser (über +0,5)"], "book": ["1 bis 6 Züge"]})
        self.assertEqual(data["all"], [1, 1, 0, 0, 100.0, 0.0])

    def test_watch27_time_classes(self):
        self.assertEqual([trends.time_class(t) for t in ("120+1", "180+0", "600+3", "1800+0")],
                         ["Bullet", "Blitz", "Schnellschach", "Klassisch"])


class Measurements(Folder):
    def test_watch28_rejected_and_accepted_short_and_false_starts(self):
        put(self.dir, "g/run.json", json.dumps({"opponents": {"opp1": "Ref"}}))
        data = trends.measurements(self.dir, [row("a", llr=-3), row("bb", llr=3), row("short", games=50),
                                              row("x-fehlstart"), row("g", versus=[["Ref", 100, 50, 50]])],
                                   {"ref": 3000})
        self.assertEqual([(r["id"], r["verdict"]) for r in data["changes"]], [("a", "rejected"), ("bb", "accepted")])
        self.assertEqual([r["id"] for r in data["strength"]], ["g"])


class Openings(Folder):
    def test_watch29_a_game_stored_twice_counts_once(self):
        text = pgn("new", "opp1", "1-0", '[Opening "Italian Game: Giuoco Piano"]\n') + \
            pgn("opp1", "new", "1/2-1/2", '[Opening "Italian Game"]\n')
        files = [(put(self.dir, "a/games.pgn", text), "new"), (put(self.dir, "b/games.pgn", text), "new")]
        data = trends.Openings().report(files)
        self.assertEqual(data["games"], 2)
        self.assertEqual(data["rows"][0][:5], ["Italian Game", 2, 1, 1, 0])
        self.assertEqual(data["rows"][0][-2:], [100, 50])


class Page(Folder):
    serve = Watch.serve

    def test_watch28_and_29_page_leaves_out_matches_of_two_own_versions(self):
        put(self.dir, "runs/self/games.pgn", pgn("new", "base", "1-0"))
        put(self.dir, "runs/self/output.txt", "")
        put(self.dir, "runs/self/run.json", json.dumps({"new": "Mine 2"}))
        get = self.serve()
        data = json.loads(get("/api/trends?lang=en"))
        self.assertIsNone(data["openings"])
        self.assertIsNone(data["bot"])
        self.assertIn('id="measuresec"', get("/"))
        self.assertIn("api/trends", get("/trends.js"))
        self.assertIn(".forest", get("/trends.css"))


if __name__ == "__main__":
    unittest.main()
