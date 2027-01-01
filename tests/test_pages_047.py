"""ME-1063: what the review of the test pages found (SPEC WATCH-15, WATCH-54, WATCH-56 to WATCH-59)."""

import os
import shutil
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "watch"))
sys.path.insert(0, os.path.dirname(HERE))
import machine  # noqa: E402
import queuerun  # noqa: E402
import server  # noqa: E402
import sources  # noqa: E402


class ComputerTime(unittest.TestCase):
    def test_what_a_match_runner_starts_plays_test_games(self):
        found = [(10, 0, "/opt/SiGo/sigo-match --games 200"), (11, 0, "/opt/SiGo/sigo --gtp"),
                 (12, 0, "sh -c wrapper"), (13, 0, "/usr/bin/gnugo --mode gtp"),
                 (20, 0, "fastchess -config file=x"), (21, 0, "/engines/stockfish"),
                 (30, 0, "python3 /bl/sprt/gocup.py run /t/events.ndjson"), (31, 0, "/engines/pachi"),
                 (40, 0, "/engines/sigo --analyze"), (41, 0, "less sigo-match.log")]
        parents = {10: 1, 11: 10, 12: 10, 13: 12, 20: 1, 21: 20, 30: 1, 31: 30, 40: 1, 41: 1}
        self.assertEqual(machine.match_processes(found, parents), {10, 11, 12, 13, 20, 21, 30, 31})


class VersionedSigoMatch(unittest.TestCase):
    def test_a_copy_named_after_its_version_is_sigo_match(self):
        found = [(10, 0, "/opt/SiGo/sigo-match-0.12.0-dev --games 200"), (11, 0, "/opt/SiGo/sigo-threads --gtp"),
                 (20, 0, "less sigo-match-0.12.0.log"), (30, 0, "/opt/sigo-matchmaker")]
        self.assertEqual(machine.match_processes(found, {11: 10}), {10, 11})
        self.assertTrue(queuerun.MATCH.search(found[0][2]))
        self.assertFalse(queuerun.MATCH.search(found[3][2]))


class Conditions(unittest.TestCase):
    def test_options_that_limit_the_engine_are_named_and_paths_are_not(self):
        options = [["Threads", "2"], ["NpsLimit", "5000"], ["BookFile", "/books/a.bin"], ["Hash", "16"]]
        self.assertEqual(sources.limiting(options), ["Hash=16", "NpsLimit=5000"])


class MatchNames(unittest.TestCase):
    def row(self, **more):
        return dict({"id": "gauntlet/interim-1", "stats": {}, "engines": ["SiCE 1", "Beta"]}, **more)

    def test_two_players(self):
        self.assertEqual(server.match_name(self.row()), "SiCE 1 – Beta")

    def test_several_opponents_in_both_languages(self):
        name = server.match_name(self.row(players=["Beta", "Gamma", "SiCE 1"]))
        self.assertEqual((name, name.english()), ("SiCE 1 gegen 2 Gegner", "SiCE 1 against 2 opponents"))
        name = server.match_name(self.row(engines=["new"], new="v2", versus=[["Beta", 1, 0, 0], ["Gamma", 0, 1, 0]]))
        self.assertEqual(name, "v2 gegen 2 Gegner")

    def test_the_day_tells_two_matches_apart(self):
        self.assertRegex(server.match_name(self.row(changed=1e9)), r"^SiCE 1 – Beta · \d\d\.\d\d\. \d\d:\d\d$")

    def test_no_name_where_there_is_nothing_to_say(self):
        for row in (self.row(engines=["new", "base"]), self.row(sprt={"elo0": 0}), self.row(id="spsa/x"),
                    {"id": "go/run", "players": [{"name": "SiGo"}]}, self.row(engines=["SiCE 1"])):
            self.assertIsNone(server.match_name(row), row)


@unittest.skipUnless(shutil.which("node") and subprocess.run(
    ["node", "-e", "require('playwright')"], capture_output=True).returncode == 0, "Node with Playwright is not installed")
class InTheBrowser(unittest.TestCase):
    def test_buttons_hints_and_phone_tables(self):
        done = subprocess.run(["node", os.path.join(HERE, "pages047_browser.js")], capture_output=True, text=True,
                              timeout=180)
        self.assertEqual(done.returncode, 0, done.stderr)


if __name__ == "__main__":
    unittest.main()
