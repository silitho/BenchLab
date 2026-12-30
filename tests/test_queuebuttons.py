"""WATCH-47: start, pause, stop and delete a test from the queue."""

import json
import os
import unittest
import unittest.mock

import test_queue

import queuerun  # noqa: E402


class Buttons(unittest.TestCase):
    def setUp(self):
        self.q = test_queue.Queue("test_queue1_move_changes_the_order_and_the_next_start")
        self.q.setUp()
        self.addCleanup(self.q.doCleanups)
        self.watch = self.q.serve(allow_control=True)
        self.folder = self.q.folders["a"]
        self.path = os.path.join(self.q.dir, self.folder)

    def act(self, action, run=None):
        return self.q.post({"action": action, "run": run or self.folder}, self.watch.control.token)[1]

    def item(self):
        return next((i for i in self.q.shown(self.watch)["items"] if i.get("folder") == self.folder), None)

    def trash(self):
        root = os.path.join(self.q.dir, ".geloescht")
        return [os.path.join(root, n) for n in sorted(os.listdir(root))] if os.path.isdir(root) else []

    def test_waiting_tests_move_to_the_top_and_to_the_end(self):
        self.assertEqual(self.q.waiting(self.watch), ["later", "a", "b"])
        self.assertTrue(self.act("top", self.q.folders["b"])["done"])
        self.assertEqual(self.q.waiting(self.watch), ["b", "later", "a"])
        self.assertTrue(self.act("bottom", self.q.folders["b"])["done"])
        self.assertEqual(self.q.waiting(self.watch), ["later", "a", "b"])
        self.assertFalse(self.act("bottom", self.q.folders["b"])["done"])

    def test_a_prepared_test_can_be_started_or_deleted(self):
        self.q.write([{"folder": self.folder}])
        self.assertEqual(self.item()["actions"], ["launch", "delete"])

    def test_reset_keeps_the_results_in_the_trash_and_holds_the_test(self):
        self.q.write([{"folder": self.folder}])
        with open(os.path.join(self.path, "output.txt"), "w") as f:
            f.write("Finished game 1\n")
        self.assertEqual(self.item()["actions"], ["launch", "reset", "delete"])
        self.assertTrue(self.act("reset")["done"])
        self.assertFalse(os.path.exists(os.path.join(self.path, "output.txt")))
        self.assertTrue(os.path.isfile(os.path.join(self.trash()[0], "output.txt")))
        with open(os.path.join(self.path, "state.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["stats"], {})
        self.assertEqual(self.item()["actions"], ["launch", "delete"])
        self.assertEqual(self.q.upcoming(), self.q.folders["b"])  # not taken up again by itself

    def test_delete_moves_the_folder_and_takes_the_entry_away(self):
        self.q.write([{"folder": self.folder}])
        self.assertTrue(self.act("delete")["done"])
        self.assertFalse(os.path.exists(self.path))
        self.assertTrue(os.path.isfile(os.path.join(self.trash()[0], "run.json")))
        self.assertNotIn(self.folder, [e.get("folder") for e in queuerun.read(self.q.queue)["items"]])

    def test_no_start_while_something_else_runs(self):
        with unittest.mock.patch.object(queuerun, "busy", lambda root: "a match is running"):
            out = self.act("launch")
        self.assertEqual((out["done"], out["message"]), (False, "busy: a match is running"))

    def test_only_runs_of_these_tools_and_only_with_the_token(self):
        os.makedirs(os.path.join(self.q.dir, "own"))
        for run in ("own", "..", ".", "/tmp"):
            for action in ("delete", "reset", "launch"):
                self.assertFalse(self.act(action, run)["done"], (action, run))
        self.assertTrue(os.path.isdir(self.path) and os.path.isdir(os.path.join(self.q.dir, "own")))
        self.assertEqual(self.q.post({"action": "delete", "run": self.folder}, "wrong")[0], 401)

    def test_launch_pause_and_delete_of_a_running_test(self):
        done = self.act("launch")
        self.assertTrue(done["done"], done)
        self.act("stop")  # the stand-in match may have ended already
        self.assertTrue(self.act("delete")["done"])
        self.assertFalse(os.path.exists(self.path))


import queueplan  # noqa: E402


class WaitingRun(unittest.TestCase):
    def test_a_prepared_run_is_not_past_because_a_later_one_runs(self):
        """ME-880"""
        queue = {"items": [{"title": "Go", "folder": "go"}, {"title": "old"}, {"title": "chess", "folder": "chess"}]}
        running = {"id": "chess", "running": True, "changed": 0, "stats": {"games": 2}}
        out = queueplan.plan(queue, "/nonexistent", [running], [], False, waiting=[{"id": "go", "created": 0}])
        states = {i["title"]: i["state"] for i in out["items"]}
        self.assertEqual((states["Go"], states["old"]), ("geplant", "vermutlich erledigt"))


if __name__ == "__main__":
    unittest.main()
