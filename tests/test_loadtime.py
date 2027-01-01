"""ME-1071: the page loads quickly, also right after a restart of the server (PAGE-8 to PAGE-10)."""

import gzip
import http.client
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "watch"))
sys.path.insert(0, REPO)
import saved  # noqa: E402


def free_port():
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Server:
    def __init__(self, root, cache):
        self.port = free_port()
        self.process = subprocess.Popen(
            [sys.executable, os.path.join(REPO, "watch", "server.py"), "--root", root, "--cache", cache,
             "--port", str(self.port)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.process.stdout.readline()

    def connect(self):
        return http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)

    def get(self, path, headers=None, connection=None):
        c = connection or self.connect()
        c.request("GET", path, headers=headers or {})
        r = c.getresponse()
        return r, r.read()

    def stop(self):
        self.process.terminate()
        self.process.wait()
        self.process.stdout.close()


class LoadTime(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.cache = os.path.join(self.root, "data", "archive.json")
        os.makedirs(os.path.dirname(self.cache))
        self.server = Server(self.root, self.cache)

    def tearDown(self):
        self.server.stop()
        shutil.rmtree(self.root)

    def test_text_is_compressed_for_who_asks(self):
        plain, body = self.server.get("/watch.js")
        self.assertIsNone(plain.getheader("Content-Encoding"))
        packed, small = self.server.get("/watch.js", {"Accept-Encoding": "gzip, deflate"})
        self.assertEqual(packed.getheader("Content-Encoding"), "gzip")
        self.assertEqual(gzip.decompress(small), body)
        self.assertLess(len(small), len(body) // 2)
        refused, _ = self.server.get("/watch.js", {"Accept-Encoding": "gzip;q=0"})
        self.assertIsNone(refused.getheader("Content-Encoding"))

    def test_files_are_kept_by_the_browser_and_one_connection_serves_many(self):
        c = self.server.connect()
        first, _ = self.server.get("/watch.js", connection=c)
        again, body = self.server.get("/watch.js", {"If-None-Match": first.getheader("ETag")}, connection=c)
        self.assertEqual((again.status, body), (304, b""))
        state, body = self.server.get("/api/state?lang=de", connection=c)
        self.assertEqual(state.status, 200)
        self.assertEqual(state.getheader("Cache-Control"), "no-store")

    def test_a_restart_shows_the_last_answer_and_says_so(self):
        fresh, _ = self.server.get("/api/state?lang=de")
        self.assertIsNone(fresh.getheader("X-BenchLab-Saved"))
        self.server.stop()
        # what the server showed last, marked so that it can be told from a new answer
        answers = saved.Answers(os.path.join(self.root, "data", "answers"))
        with open(answers.path("/api/state?lang=en"), "wb") as f:
            f.write(b'{"marked":true}')
        self.server = Server(self.root, self.cache)
        deadline = time.time() + 20
        r, body = self.server.get("/api/state?lang=en")
        # the state is built in the background; on an empty folder it may be ready before the first request
        if r.getheader("X-BenchLab-Saved"):
            self.assertEqual(body, b'{"marked":true}')
        while r.getheader("X-BenchLab-Saved") and time.time() < deadline:
            time.sleep(0.2)
            r, body = self.server.get("/api/state?lang=en")
        self.assertIsNone(r.getheader("X-BenchLab-Saved"))
        self.assertNotEqual(body, b'{"marked":true}')


class WhileReading(unittest.TestCase):
    def test_saved_answer_while_the_games_are_read(self):
        import threading
        import benchlab_config
        import server
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        cache = os.path.join(root, "archive.json")
        answers = saved.Answers(os.path.join(root, "answers"))
        answers.put("/api/state?lang=de", b'{"marked":true}')
        args = type("A", (), dict(root=root, cache=cache, ordo=None, config=None, queue=None, bot_log=None,
                                  bot_pgn=None, ogs=None, events=None, allow_control=False, token=None))
        web = server.Server(("127.0.0.1", 0), server.Handler)
        web.watch = server.Watch(args, benchlab_config.load(None, root))
        reading, go_on = threading.Event(), threading.Event()
        build = web.watch.build

        def slow(lang):
            reading.set()
            go_on.wait(20)
            return build(lang)
        web.watch.build = slow
        threading.Thread(target=web.serve_forever, daemon=True).start()
        self.addCleanup(web.server_close)
        self.addCleanup(web.shutdown)
        c = http.client.HTTPConnection("127.0.0.1", web.server_address[1], timeout=10)
        c.request("GET", "/api/state?lang=de")
        r = c.getresponse()
        self.assertEqual(r.read(), b'{"marked":true}')
        self.assertTrue(r.getheader("X-BenchLab-Saved"))
        self.assertTrue(reading.wait(5))
        go_on.set()
        web.watch.warmer.join(20)
        c.request("GET", "/api/state?lang=de")
        r = c.getresponse()
        self.assertNotEqual(r.read(), b'{"marked":true}')
        self.assertIsNone(r.getheader("X-BenchLab-Saved"))


class Kept(unittest.TestCase):
    def test_written_at_most_once_a_minute_and_only_the_newest(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        answers = saved.Answers(folder, most=2)
        answers.put("a", b"1")
        answers.put("a", b"2")
        self.assertEqual(answers.get("a")[0], b"1")
        os.utime(answers.path("a"), (1, 1))
        answers.put("b", b"3")
        answers.put("c", b"4")
        self.assertIsNone(answers.get("a"))


if __name__ == "__main__":
    unittest.main()
