"""WATCH-42: the games of SiGo on OGS, from the files of SiGo docs/OGS.md."""
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "watch"))
import ogs


class Ogs(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def put(self, name, data):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8") as f:
            f.write(data if isinstance(data, str) else json.dumps(data))

    def engine(self, number, **more):
        self.put("%d.json" % number, dict({"id": number, "size": 9, "komi": 6.5, "rules": "chinese", "own": "b",
                                            "setup": [], "moves": [["b", "C3"], ["w", "pass"]], "resigned": False,
                                            "updated": time.time()}, **more))

    def test_watch42_running_game_without_collector(self):
        self.engine(7)
        current, finished, record = ogs.Games(self.dir).state()
        self.assertEqual((current["id"], current["over"], current["number"]), (7, False, 2))
        self.assertEqual(current["black"]["name"], "SiGo")
        self.assertEqual(current["board"][6][2], "b")
        self.assertEqual(finished, [])

    def test_watch42_finished_game_record_and_replay_from_sgf(self):
        self.engine(8)
        self.put("8.ogs.json", {"id": 8, "black": {"name": "me", "rank": 25, "bot": True},
                                "white": {"name": "you", "rank": 31}, "ranked": False, "speed": "live",
                                "ended": 100, "winner": "b", "outcome": "Resignation"})
        self.put("8.sgf", "(;SZ[9];B[cg];W[ee](;B[aa])(;B[bb])))")
        games = ogs.Games(self.dir)
        current, finished, record = games.state()
        self.assertEqual((current["over"], current["black"]["rank"], current["white"]["rank"]), (True, "5k", "2d"))
        self.assertEqual(finished, [{"n": 8, "black": "me", "white": "you", "result": "B+"}])
        self.assertEqual((record["all"]["all"], record["colour"]["b"], record["speed"]["live"],
                          record["ranked"]["casual"]), ([1, 0], [1, 0], [1, 0], [1, 0]))
        replay = games.replay(8)
        self.assertEqual([p["last"]["move"] for p in replay["plies"][1:]], ["C3", "E5", "A9"])
        self.assertIsNone(games.replay(9))

    def test_watch42_no_folder_shows_nothing(self):
        self.assertEqual(ogs.Games(os.path.join(self.dir, "none")).state(), (None, [], None))


if __name__ == "__main__":
    unittest.main()
