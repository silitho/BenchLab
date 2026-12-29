"""Acceptance tests for the queue order (QUEUE in docs/SPEC.md)."""

import json
import os
import re
import subprocess
import sys
import time
import unittest
import unittest.mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_tools  # noqa: E402
from test_benchlab import PYTHON, put  # noqa: E402  (also sets up sys.path)

import machine  # noqa: E402
import queuerun  # noqa: E402

QUEUERUN = os.path.join(test_tools.ROOT, "watch", "queuerun.py")


class Queue(test_tools.Control):
    """Two prepared runs "a" and "b" and a queue file with a test that is not prepared yet."""

    def setUp(self):
        super().setUp()
        # Only the processes of this test count: the computer may be busy with real tests.
        every = machine.processes
        patch = unittest.mock.patch.object(machine, "processes",
                                           lambda: [p for p in every() if self.dir in p[2]])
        patch.start()
        self.addCleanup(patch.stop)
        for name in ("a", "b"):
            self.assertEqual(self.start("--new", "new", "--base", "base", "--name", name, "--title", name).returncode, 0)
        self.folders = {n[0]: "runs/" + n for n in os.listdir(os.path.join(self.dir, "runs"))}
        now = time.time()
        for age, name in ((60, "a"), (30, "b")):  # the older preparation comes first
            os.utime(os.path.join(self.dir, self.folders[name], "run.json"), (now - age, now - age))
        self.queue = os.path.join(self.dir, "queue.json")
        self.write([{"title": "later", "text": "not prepared", "plan": {"minutes": 5}}], about="keep me")

    def write(self, items, **more):
        put(self.dir, "queue.json", json.dumps(dict(more, items=items)))

    def serve(self, **extra):
        watch = super().serve(**extra)
        watch.queue = self.queue
        return watch

    def shown(self, watch):
        watch.at = 0
        return json.loads(watch.state("en"))["queue"]

    def waiting(self, watch):
        return [i["title"] for i in self.shown(watch)["items"] if i["movable"]]

    def upcoming(self):
        return queuerun.upcoming(queuerun.read(self.queue), self.dir)["folder"]

    def test_queue1_move_changes_the_order_and_the_next_start(self):
        watch = self.serve(allow_control=True)
        token = watch.control.token
        self.assertEqual(self.waiting(watch), ["later", "a", "b"])
        self.assertEqual(self.upcoming(), self.folders["a"])  # "later" cannot be started
        _, out = self.post({"action": "up", "run": self.folders["b"]}, token)
        self.assertTrue(out["done"], out)
        self.assertEqual(self.waiting(watch), ["later", "b", "a"])
        self.assertEqual(self.upcoming(), self.folders["b"])
        self.assertEqual([i["title"] for i in self.shown(watch)["items"] if i["next"]], ["b"])
        self.assertTrue(self.post({"action": "down", "run": "later"}, token)[1]["done"])
        self.assertEqual(self.waiting(watch), ["b", "later", "a"])
        data = queuerun.read(self.queue)
        self.assertEqual(data["about"], "keep me")
        self.assertIn({"title": "later", "text": "not prepared", "plan": {"minutes": 5}}, data["items"])
        for run, action in (("later", "down"), ("nothing", "up")):
            if run == "later":
                self.post({"action": action, "run": run}, token)
            self.assertFalse(self.post({"action": action, "run": run}, token)[1]["done"], (run, action))

    def test_queue2_only_with_control_and_token(self):
        self.serve()
        self.assertEqual(self.post({"action": "up", "run": "later"}, "x")[0], 403)
        self.serve(allow_control=True)
        before = queuerun.read(self.queue)
        self.assertEqual(self.post({"action": "pause"}, "wrong")[0], 401)
        self.assertEqual(queuerun.read(self.queue), before)

    def test_queue3_a_broken_file_is_not_overwritten(self):
        watch = self.serve(allow_control=True)
        put(self.dir, "queue.json", "{broken")
        _, out = self.post({"action": "pause"}, watch.control.token)
        self.assertFalse(out["done"])
        with open(self.queue) as f:
            self.assertEqual(f.read(), "{broken")

    def test_queue4_starts_the_first_and_waits_while_busy(self):
        put(self.dir, self.folders["a"] + "/output.txt", "")  # started before: never again by itself
        self.assertEqual(self.upcoming(), self.folders["b"])
        put(self.dir, "fastchess", "#!%s\nimport time\ntime.sleep(20)\n" % PYTHON)
        match = subprocess.Popen([os.path.join(self.dir, "fastchess"), "-x"])
        self.addCleanup(match.wait)
        self.addCleanup(match.kill)
        time.sleep(0.5)
        self.assertEqual(queuerun.busy(self.dir), "a match is running")
        self.assertIsNone(queuerun.step(self.dir, self.queue))
        match.kill()
        match.wait()
        put(self.dir, "fastchess", "#!%s\nprint('Finished game 1')\n" % PYTHON)
        self.assertEqual(queuerun.step(self.dir, self.queue), "started " + self.folders["b"])
        self.assertTrue(os.path.isfile(os.path.join(self.dir, self.folders["b"], "output.txt")))
        self.assertIsNone(queuerun.step(self.dir, self.queue))  # nothing left that is prepared

    def test_queue5_measurements_and_other_tools_count_as_busy(self):
        for command in ("python3 spsa/spsa.py --engine e", "/usr/bin/python3 bench/quiet.py -- x",
                        "python3 sprt.py confirm runs/a", "/opt/fastchess -config file=x", "./engine bench"):
            self.assertIsNotNone(queuerun.busy(self.dir, [(1, 0.0, command)]), command)
        for command in ("tail -f runs/a/fastchess.log", "python3 watch/server.py --root .",
                        "python3 sprt.py status", "python3 watch/queuerun.py --root .",
                        "bash -c echo fastchess done", "grep fastchess x"):
            self.assertIsNone(queuerun.busy(self.dir, [(1, 0.0, command)]), command)

    def test_queue6_pause_and_failed_start(self):
        watch = self.serve(allow_control=True)
        token = watch.control.token
        self.post({"action": "pause"}, token)
        self.assertIsNone(queuerun.step(self.dir, self.queue))
        self.assertTrue(self.shown(watch)["auto"]["paused"])
        self.post({"action": "continue"}, token)
        put(self.dir, "fastchess", "#!%s\nimport sys\nprint('Fatal; broken')\nsys.exit(1)\n" % PYTHON)
        self.assertIn("could not start", queuerun.step(self.dir, self.queue))
        data = queuerun.read(self.queue)
        self.assertTrue(data["paused"])
        self.assertIn(self.folders["a"], data["error"])
        self.assertIsNone(queuerun.step(self.dir, self.queue))  # "b" is not used up

    def test_queue7_one_runner_per_queue(self):
        self.assertFalse(self.shown(self.serve())["auto"]["active"])
        held = queuerun.lock(self.queue)
        self.assertTrue(queuerun.running(self.queue))
        done = self.run_tool(QUEUERUN, "--root", self.dir, "--queue", self.queue, "--once")
        self.assertEqual(done.returncode, 2, done.stdout)
        held.close()
        self.assertFalse(queuerun.running(self.queue))
        done = self.run_tool(QUEUERUN, "--root", self.dir, "--queue", self.queue, "--list")
        self.assertIn("next: " + self.folders["a"], done.stdout)


# The tests of the base classes run in their own files.
for name in list(vars(test_tools.Control)):
    if name.startswith("test_"):
        setattr(Queue, name, None)

class Version(test_tools.Control):
    def test_watch20_every_page_names_the_version(self):
        self.serve()
        with open(os.path.join(test_tools.ROOT, "docs", "CHANGELOG.md"), encoding="utf-8") as f:
            version = re.search(r"(?m)^## (\d+\.\d+\.\d+)", f.read()).group(1)
        with open(os.path.join(test_tools.ROOT, "README.md"), encoding="utf-8") as f:
            self.assertIn("Version %s." % version, f.read())
        for path in ("/", "/dashboard", "/tournament"):
            with self.opener.open(self.url + path, timeout=20) as r:
                self.assertIn('>BenchLab <span class="ver">%s</span><' % version, r.read().decode(), path)


for name in list(vars(test_tools.Control)):
    if name.startswith("test_"):
        setattr(Version, name, None)

if __name__ == "__main__":
    unittest.main()
