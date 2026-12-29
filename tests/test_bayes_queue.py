"""Acceptance tests for Bayesian optimizations in the queue (PAGE-6 in docs/SPEC.md)."""

import json
import os
import subprocess
import sys
import threading
import time
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_benchlab import Folder, put  # noqa: E402  (also sets up sys.path)
from test_watch_page import playwright  # noqa: E402

import benchlab_config  # noqa: E402
import server  # noqa: E402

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

    @unittest.skipUnless(playwright(), "Node with Playwright is not installed")
    def test_page6_now_view_in_the_browser(self):
        put(self.dir, "bayes.py", "import time\ntime.sleep(300)\n")
        process = subprocess.Popen([sys.executable, "bayes.py", "--iterations", "3", "--pairs", "2"], cwd=self.dir)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)
        args = SimpleNamespace(root=self.dir, config=None, cache=None, ordo=None, bot_log=None, bot_pgn=None,
                               queue=None)
        httpd = server.Server(("127.0.0.1", 0), server.Handler)
        httpd.watch = server.Watch(args, benchlab_config.load(folder=self.dir))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        done = subprocess.run(["node", os.path.join(os.path.dirname(os.path.abspath(__file__)), "bayes_browser.js"),
                               "http://127.0.0.1:%d/" % httpd.server_address[1]],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        seen = json.loads(done.stdout)
        self.assertEqual(seen["errors"], [])
        self.assertIn("Bayesian optimization", seen["title"])
        self.assertEqual(seen["text"], "0 of 12 games")


if __name__ == "__main__":
    unittest.main()
