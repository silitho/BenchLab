"""A UCI engine process that can be talked to line by line, with time limits."""

import queue
import re
import subprocess
import threading
import time


class Gone(Exception):
    """The engine ended or did not answer in time."""


class Engine:
    def __init__(self, path, args=(), timeout=20):
        self.timeout = timeout
        self.process = subprocess.Popen([path, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT)
        self.lines = queue.Queue()
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()
        self.send("uci")
        head = self.until(lambda line: line == "uciok")
        self.name = next((x[8:].strip() for x in head if x.startswith("id name ")), "")
        self.options = {m.group(1) for m in (re.match(r"option name (.+?) type ", x) for x in head) if m}

    def _read(self):
        for raw in self.process.stdout:
            self.lines.put(raw.decode("utf-8", "replace").strip())
        self.lines.put(None)

    def send(self, text):
        try:
            self.process.stdin.write(text.encode("utf-8", "replace") + b"\n")
            self.process.stdin.flush()
        except (OSError, ValueError):
            raise Gone("the engine ended") from None

    def until(self, done, timeout=None):
        """All lines up to and including the first for which done(line) is true."""
        end, got = time.monotonic() + (timeout or self.timeout), []
        while True:
            try:
                line = self.lines.get(timeout=max(0.01, end - time.monotonic()))
            except queue.Empty:
                raise Gone("no answer within %d s" % (timeout or self.timeout)) from None
            if line is None:
                raise Gone("the engine ended (exit code %s)" % self.process.wait())
            got.append(line)
            if done(line):
                return got

    def settle(self, seconds=1.0):
        """Stops any search and throws away what is still coming from it."""
        self.send("stop")
        self.ready(60)
        time.sleep(seconds)
        self.ready(60)

    def ready(self, timeout=None):
        self.send("isready")
        return self.until(lambda line: line == "readyok", timeout)

    def close(self):
        try:
            self.send("quit")
            self.process.wait(timeout=3)
        except (Gone, subprocess.TimeoutExpired):
            self.process.kill()
            self.process.wait()
        self.reader.join(timeout=3)
        for pipe in (self.process.stdin, self.process.stdout):
            try:
                pipe.close()
            except OSError:
                pass
