"""The tests do not see other programs of the computer (ME-1059, tests/private_ps.py)."""

import os
import signal
import subprocess
import time
import unittest

from test_benchlab import Folder

import machine  # noqa: E402
import queuerun  # noqa: E402


class PrivatePs(Folder):
    def test_a_foreign_match_is_not_seen(self):
        # The shell ends at once, so the "fastchess" it leaves behind is not a child of this test.
        out = subprocess.run(["sh", "-c", "bash -c 'exec -a fastchess sleep 30' >/dev/null 2>&1 & echo $!"],
                             capture_output=True, text=True, check=True).stdout
        pid = int(out)
        self.addCleanup(os.kill, pid, signal.SIGKILL)
        end = time.time() + 10
        while time.time() < end:
            shown = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout
            if shown.startswith("fastchess"):
                break
            time.sleep(0.1)
        self.assertTrue(shown.startswith("fastchess"), shown)  # it is there
        self.assertNotIn(pid, [p[0] for p in machine.processes()])
        self.assertIsNone(queuerun.busy(self.dir))


if __name__ == "__main__":
    unittest.main()
