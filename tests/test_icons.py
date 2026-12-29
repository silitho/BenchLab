"""Acceptance test for the icons of the pages (PAGE-7 in docs/SPEC.md)."""

import os
import re
import sys
import threading
import unittest
import urllib.request
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_benchlab import Folder  # noqa: E402  (also sets up sys.path)

import benchlab_config  # noqa: E402
import server  # noqa: E402


class Icons(Folder):
    def test_page7_every_page_has_icons_that_are_served(self):
        args = SimpleNamespace(root=self.dir, config=None, cache=None, ordo=None, bot_log=None, bot_pgn=None,
                               queue=None)
        httpd = server.Server(("127.0.0.1", 0), server.Handler)
        httpd.watch = server.Watch(args, benchlab_config.load(folder=self.dir))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def get(path):
            with opener.open("http://127.0.0.1:%d/%s" % (httpd.server_address[1], path), timeout=30) as r:
                return r.read()

        for page in ("", "dashboard", "tournament"):
            links = re.findall(r'<link rel="(?:icon|apple-touch-icon)" href="([^"]+)"', get(page).decode())
            self.assertEqual(sorted(links), ["apple-touch-icon.png", "favicon.ico", "favicon.svg"], page)
        self.assertTrue(get("apple-touch-icon.png").startswith(b"\x89PNG"))
        self.assertTrue(get("favicon.ico").startswith(b"\x00\x00\x01\x00"))


if __name__ == "__main__":
    unittest.main()
