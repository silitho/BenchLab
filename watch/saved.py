"""The last answers of the page, kept on disk (ME-1071). After a restart the server reads hundreds of
megabytes of games before it can answer, which on a busy test computer takes minutes: until then the page
shows what it showed last, and says so."""

import hashlib
import os
import threading
import time


class Answers:
    def __init__(self, folder, every=60, most=80):
        self.folder, self.every, self.most = folder, every, most
        self.written, self.lock = {}, threading.Lock()

    def path(self, key):
        return os.path.join(self.folder, hashlib.sha1(key.encode()).hexdigest() + ".json")

    def get(self, key):
        """(body, time it was made), or None."""
        try:
            with open(self.path(key), "rb") as f:
                return f.read(), os.fstat(f.fileno()).st_mtime
        except OSError:
            return None

    def put(self, key, body):
        """Writes at most once a minute per answer; only the newest ones are kept. A full disk or a folder
        that cannot be written costs the quick start, never the page."""
        with self.lock:
            if time.time() - self.written.get(key, 0) < self.every:
                return
            self.written[key] = time.time()
            path = self.path(key)
            try:
                os.makedirs(self.folder, exist_ok=True)
                with open(path + ".tmp", "wb") as f:
                    f.write(body)
                os.replace(path + ".tmp", path)
                kept = [e for e in os.scandir(self.folder) if e.name.endswith(".json")]
                for old in sorted(kept, key=lambda e: e.stat().st_mtime, reverse=True)[self.most:]:
                    os.remove(old.path)
            except OSError:
                pass
