"""Acceptance tests for Bayesian optimizations in the queue (PAGE-6 in docs/SPEC.md)."""

import json
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_benchlab import Folder, put  # noqa: E402  (also sets up sys.path)

import bayesview  # noqa: E402
import queueplan  # noqa: E402

PLAN = {"games": 8320, "tc": "10+0.1", "concurrency": 2, "minutes": 2000}
QUEUE = {"items": [{"folder": "me-bayes", "title": "history", "text": "", "plan": PLAN}]}


class Optimization(Folder):
    def command(self, program="/x/Resources/Python.app/Contents/MacOS/Python -u"):
        return "%s /x/spsa/bayes.py --engine e --iterations 130 --pairs 32 --param A,1,9 --state %s/me-bayes/bayes_h.json" \
            % (program, self.dir)

    def state_file(self, rounds):
        put(self.dir, "me-bayes/bayes_h.json", json.dumps(
            {"params": [{"name": "A", "min": 1, "max": 9, "start": 5}], "observations": [[[5], 0.5, 64]] * rounds}))

    def item(self, processes, queue=QUEUE):
        views = bayesview.Views(self.dir)
        views.state(time.time())
        out = queueplan.plan(queue, self.dir, {}, [], False, optimizing=views.runs(processes))
        return out["items"] if out else []

    def test_page6_running_before_and_after_the_first_round(self):
        processes = "   05:00 %s\n   05:00 caffeinate -is %s" % (self.command(), self.command("python3"))
        [item] = self.item(processes)
        self.assertEqual((item["state"], item["games"], item["total_games"]), ("läuft", 0, 8320))
        self.state_file(13)
        [item] = self.item(processes)
        self.assertEqual((item["state"], item["games"], item["remaining_minutes"]), ("läuft", 832, 1800))

    def test_page6_entry_before_other_entries(self):
        queue = {"items": QUEUE["items"] + [{"folder": "later", "title": "later", "text": "", "plan": PLAN}]}
        items = self.item("05:00 " + self.command(), queue)
        self.assertEqual([i["state"] for i in items], ["läuft", "geplant"])

    def test_page6_without_a_queue_entry(self):
        [item] = self.item("1-02:00:00 " + self.command(), queue=None)
        self.assertEqual((item["state"], item["total_games"], item["movable"]), ("läuft", 8320, False))

    def test_page6_stopped_and_done(self):
        self.state_file(1)
        self.assertEqual(self.item("")[0]["state"], "angehalten")
        self.state_file(130)
        self.assertEqual(self.item("")[0]["state"], "erledigt")


if __name__ == "__main__":
    unittest.main()
