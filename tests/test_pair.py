"""WATCH-48: pairing a device with a QR code."""

import json
import socket
import unittest
import unittest.mock
import urllib.error
import urllib.request

import test_queue

import link  # noqa: E402
import qr  # noqa: E402
import server  # noqa: E402


class Pairing(unittest.TestCase):
    def setUp(self):
        self.q = test_queue.Queue("test_queue1_move_changes_the_order_and_the_next_start")
        self.q.setUp()
        self.addCleanup(self.q.doCleanups)

    def get(self, headers={}, show="?show=1"):
        request = urllib.request.Request(self.q.url + "/api/pair" + show, headers=headers)
        try:
            with self.q.opener.open(request, timeout=20) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            e.close()
            return e.code, None

    def test_this_computer_gets_the_link_and_the_code(self):
        watch = self.q.serve(allow_control=True)
        with unittest.mock.patch.object(link, "address", lambda: "192.168.0.99"):
            self.assertEqual(self.get(show=""), (200, {"possible": True, "local": True}))
            status, out = self.get()
        self.assertEqual(status, 200)
        self.assertTrue(out["link"].startswith("http://192.168.0.99:"))
        self.assertTrue(out["link"].endswith("/#token=" + watch.control.token))
        self.assertIn("<svg", out["svg"])

    def test_refused_under_a_foreign_name_or_forwarded(self):
        self.q.serve(allow_control=True)
        self.assertEqual(self.get({"Host": "evil.example:8765"})[0], 403)
        self.assertEqual(self.get({"X-Forwarded-For": "1.2.3.4"})[0], 403)

    def test_refused_without_control(self):
        self.q.serve()
        self.assertEqual(self.get()[0], 403)

    def test_refused_from_another_computer(self):
        own = socket.gethostname()
        self.assertFalse(server.own_machine("192.168.0.50", "192.168.0.99", "192.168.0.99:8765", None))
        self.assertTrue(server.own_machine("192.168.0.99", "192.168.0.99", "192.168.0.99:8765", None))
        self.assertTrue(server.own_machine("127.0.0.1", "127.0.0.1", own.split(".")[0] + ".local:8765", None))

    def post(self, headers):
        request = urllib.request.Request(self.q.url + "/api/control", data=json.dumps({"action": "pause"}).encode(),
                                         headers=headers)
        try:
            with self.q.opener.open(request, timeout=20) as r:
                return r.status
        except urllib.error.HTTPError as e:
            e.close()
            return e.code

    def test_the_page_on_this_computer_needs_no_token(self):
        self.q.serve(allow_control=True)
        own = {"Origin": self.q.url, "Content-Type": "application/json", "Sec-Fetch-Site": "same-origin"}
        self.assertEqual(self.post(own), 200)
        for other in ({"Origin": "http://evil.example"}, {"Origin": "null"}, {"Content-Type": "text/plain"},
                      {"Sec-Fetch-Site": "cross-site"}, {"Host": "evil.example", "Origin": "http://evil.example"},
                      {"X-Forwarded-For": "1.2.3.4"}):
            self.assertEqual(self.post(dict(own, **other)), 401, other)
        self.assertEqual(self.post({"Content-Type": "application/json"}), 401)  # no Origin

    def test_a_paired_device_can_pair_the_next(self):
        watch = self.q.serve(allow_control=True)
        foreign = {"Host": "evil.example"}  # not the browser on the computer itself
        with unittest.mock.patch.object(link, "address", lambda: "192.168.0.99"):
            self.assertEqual(self.get(foreign)[0], 403)
            self.assertEqual(self.get(dict(foreign, **{"X-BenchLab-Token": "wrong"}))[0], 403)
            status, out = self.get(dict(foreign, **{"X-BenchLab-Token": watch.control.token}))
        self.assertEqual((status, out["link"].endswith(watch.control.token)), (200, True))

    def test_the_bonjour_name_is_a_name_of_this_computer_too(self):
        with unittest.mock.patch.object(server, "own_names", lambda: {"mini.fritz.box", "mac-mini.local"}):
            self.assertTrue(server.own_machine("192.168.0.99", "192.168.0.99", "Mac-mini.local:8765", None))
            self.assertFalse(server.own_machine("192.168.0.99", "192.168.0.99", "other.local:8765", None))

    def test_the_code_has_the_size_of_its_length(self):
        for length, side in ((17, 21), (18, 25), (53, 29), (106, 37)):
            self.assertEqual(len(qr.matrix("x" * length)), side)
        self.assertRaises(ValueError, qr.matrix, "x" * 107)


if __name__ == "__main__":
    unittest.main()
