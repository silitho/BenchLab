"""Acceptance tests for the token of the page (TOKEN in docs/SPEC.md)."""

import os
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "watch", "server.py")


class Token(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.env = {k: v for k, v in os.environ.items() if k not in ("BENCHLAB_TOKEN", "BENCHLAB_CONFIG")}
        self.env["BENCHLAB_STATE"] = os.path.join(self.dir, "state")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = str(s.getsockname()[1])

    def server(self, *extra):
        process = subprocess.Popen([sys.executable, "-B", SERVER, "--root", self.dir, "--port", self.port,
                                    "--allow-control", *extra], env=self.env, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.stop, process)
        lines = []
        while not lines or not lines[-1].startswith("Shown again"):
            line = process.stdout.readline()
            self.assertTrue(line, lines)
            lines.append(line)
        token = re.search(r"\(keep it private\): (\S+)", "".join(lines)).group(1)
        self.assertIn("http://localhost:%s/#token=%s" % (self.port, token), "".join(lines))
        return process, token

    def stop(self, process):
        process.terminate()
        process.wait()
        process.stdout.close()

    def link(self):
        return subprocess.run([sys.executable, "-B", SERVER, "--link", "--port", self.port], env=self.env,
                              capture_output=True, text=True, timeout=60)

    def test_token1_to_4(self):
        self.assertEqual(self.link().returncode, 2)
        process, first = self.server()
        shown = self.link()
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertIn("#token=" + first, shown.stdout)
        file = os.path.join(self.env["BENCHLAB_STATE"], "link-%s.json" % self.port)
        self.assertEqual(stat.S_IMODE(os.stat(file).st_mode), 0o600)
        self.stop(process)
        self.assertEqual(self.link().returncode, 2)  # no server, no link
        process, second = self.server()
        self.assertNotEqual(first, second)
        self.stop(process)
        process, third = self.server("--keep-token")
        self.assertEqual(second, third)


if __name__ == "__main__":
    unittest.main()
