"""WATCH-50: the log of the page "Events"."""

import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "watch"), ROOT, os.path.join(ROOT, "sprt")]

import events  # noqa: E402
import journal  # noqa: E402
import sources  # noqa: E402
import tuning  # noqa: E402
from i18n import Msg  # noqa: E402


class Log(unittest.TestCase):
    def setUp(self):
        self.dir = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        self.path = os.path.join(self.dir, "journal.ndjson")

    def box(self):
        box = events.Events(sources.Matches(self.dir), tuning.Tunings(self.dir),
                            os.path.join(self.dir, "events.json"), notify=False)
        return box

    def run_folder(self, name):
        os.makedirs(os.path.join(self.dir, name))
        with open(os.path.join(self.dir, name, "run.json"), "w", encoding="utf-8") as f:
            json.dump({"title": "Test " + name}, f)

    def names(self, box):
        return [(e["event"], e["test"]) for e in box.log.entries("en")]

    def test_only_the_last_5000_entries_are_kept(self):
        log = journal.Journal(self.path)
        for i in range(journal.KEEP + journal.SLACK):
            log.add("test", "e", str(i), when=i + 1)
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(sum(1 for _ in f), journal.KEEP)
        again = journal.Journal(self.path).entries("de")
        self.assertEqual((len(again), again[0]["test"]), (journal.KEEP, str(journal.KEEP + journal.SLACK - 1)))

    def test_watch16_go_matches_of_the_log_are_messages(self):
        box = self.box()
        box.log.add("test", Msg("Test gestartet"), "Match 19", game="go", when=10)
        box.log.add("test", Msg("Test gestartet"), "Chess", game="chess", when=11)
        box.data["messages"] = [{"time": 5, "text": "Abstimmung fertig", "en": "Tuning done", "game": "go"}]
        messages = box.messages()
        self.assertEqual([(str(m["text"]), m["game"]) for m in messages], [("Match 19: Test gestartet", "go")])

    def test_both_languages_and_broken_lines(self):
        journal.Journal(self.path).add("device", Msg("Gerät gekoppelt"), device="iPad")
        with open(self.path, "a", encoding="utf-8") as f:
            f.write("half a li\n")
        log = journal.Journal(self.path)
        self.assertEqual([e["event"] for e in log.entries("de") + log.entries("en")],
                         ["Gerät gekoppelt", "Device paired"])

    def test_new_and_deleted_tests_and_the_automatic_start(self):
        self.run_folder("old")
        box = self.box()
        state = {"paused": False}
        box.queue = lambda: state
        box.check("")
        self.assertEqual(self.names(box), [])  # what was there before is not new
        self.run_folder("fresh")
        state["paused"] = True
        box.check("")
        self.assertCountEqual(self.names(box), [("Test created", "Test fresh"), ("Automatic start off", "")])
        shutil.rmtree(os.path.join(self.dir, "fresh"))
        box.check("")
        self.assertEqual(self.names(box)[0][0], "Test deleted")

    def test_what_was_done_on_the_page_is_noted_once_with_the_device(self):
        self.run_folder("a")
        box = self.box()
        state = {"paused": False}
        box.queue = lambda: state
        box.check("")
        box.acted("pause", "", "iPad")
        state["paused"] = True
        box.acted("delete", "a", "iPad")
        shutil.rmtree(os.path.join(self.dir, "a"))
        box.check("")
        entries = box.log.entries("en")
        self.assertCountEqual([(e["event"], e["device"]) for e in entries],
                              [("Automatic start off", "iPad"), ("Test deleted", "iPad")])

    def test_a_device_and_a_version_are_noted_once(self):
        box = self.box()
        for _ in range(2):
            box.device("10.0.0.2 iPad", "iPad")
            box.version("9.9.9")
        box = self.box()
        box.device("10.0.0.2 iPad", "iPad")
        box.version("9.9.9")
        self.assertEqual(sorted(e[0] for e in self.names(box)), ["Device paired", "New BenchLab version"])

    def test_a_message_of_before_gets_the_columns_and_a_run_outside_is_dropped(self):
        log = journal.Journal(self.path)
        for german, english in (("„A“ ist beendet: angenommen. 370 Partien, +66.5 ± 20.9 Elo.",
                                 '"A" has ended: accepted. 370 games, +66.5 ± 20.9 Elo.'),
                                ("„../../tmp/me-bayes“ läuft nicht mehr, nach 0 von 40 Iterationen.",
                                 '"../../tmp/me-bayes" is no longer running, after 0 of 40 iterations.')):
            log.add("result", Msg("Meldung"), comment=events.Both(german, english))
        log.convert(lambda e: events.from_message(e, {}))
        got = journal.Journal(self.path).entries("de")
        self.assertEqual([(e["event"], e["test"], e["comment"], e["tone"]) for e in got],
                         [("Test angenommen", "A", "370 Partien, +66,5 ± 20,9 Elo.", "good")])

    def test_watch50_a_go_match_that_has_ended_is_not_called_aborted(self):  # ME-958
        def match(name, *more):
            self.run_folder(name)
            lines = ['{"type":"start","engines":["new","old"],"size":9}',
                     '{"type":"game_end","game":1,"black":"new","white":"old","result":"B+R","winner":"new"}', *more]
            with open(os.path.join(self.dir, name, "events.ndjson"), "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        match("done", '{"type":"finished","verdict":"none"}')
        match("passed", '{"type":"finished","verdict":"H1"}')
        match("cut")
        old = journal.Journal(self.path)  # entries as versions before 0.44.2 wrote them
        for name in ("done", "passed", "cut"):
            old.add("problem", "Test läuft nicht mehr", "Test " + name, game="go", run=name, tone="warn")
        box = self.box()
        box.tidy()  # once at the start of the server
        entries = {e["test"]: (e["event"], e["kind"], e["tone"]) for e in box.log.entries("en")}
        self.assertEqual(entries, {"Test done": ("Test finished", "result", None),
                                   "Test passed": ("Test accepted", "result", "good"),
                                   "Test cut": ("Test aborted", "problem", "warn")})

    def test_the_details_of_an_entry(self):
        self.run_folder("t")
        with open(os.path.join(self.dir, "t", "run.json"), "w", encoding="utf-8") as f:
            json.dump({"tc": "10+0.1", "new": "1.1", "base": "1.0"}, f)
        with open(os.path.join(self.dir, "t", "output.txt"), "w", encoding="utf-8") as f:
            f.write("something\nFatal: %s/t broke\n" % self.dir)
        box = self.box()
        got = box.details(os.path.join(self.dir, "t"), tail=True)
        self.assertIn(["Time control", "10+0.1"], [[k["en"], v["en"]] for k, v in got["facts"]])
        self.assertEqual(got["lines"][-1], "Fatal: t broke")


if __name__ == "__main__":
    unittest.main()
