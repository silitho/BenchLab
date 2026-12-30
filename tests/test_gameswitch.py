"""Acceptance tests of the switch Chess | Go (SPEC WATCH-45): what the server says about the two games."""

import json
import os
import unittest

from test_benchlab import put
import test_go


class GameSwitch(unittest.TestCase):
    def setUp(self):
        self.go = test_go.GoMatch("test_go1_only_files_of_sigo_match")
        self.go.setUp()
        self.addCleanup(self.go.tearDown)

    def present(self, watch):
        return json.loads(watch.state("en"))["present"]

    def test_only_go(self):
        self.go.events(test_go.start(["new", "old"]))
        watch = self.go.watch()
        self.assertEqual(self.present(watch), {"chess": False, "go": True})
        self.assertNotIn("present", json.loads(watch.tournaments()))  # nothing to switch between

    def test_queue_entries_name_their_game(self):
        self.go.events(test_go.start(["new", "old"]))
        queue = os.path.join(self.go.dir, "queue.json")
        put(self.go.dir, "queue.json", json.dumps({"items": [
            {"folder": "runs/change", "title": "Go test", "text": "go"},
            {"folder": "me-1", "title": "Chess test", "text": "chess", "plan": {"games": 100}}]}))
        watch = self.go.watch()
        watch.queue = queue
        state = json.loads(watch.state("en"))
        self.assertEqual({i["title"]: i.get("game") for i in state["queue"]["items"]},
                         {"Go test": "go", "Chess test": None})
        self.assertEqual(state["present"], {"chess": True, "go": True})


if __name__ == "__main__":
    unittest.main()
