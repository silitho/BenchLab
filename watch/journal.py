"""The log of what happened in BenchLab (ME-888): one line of JSON per entry, the last 5000 of them.

Only the server writes it. An entry says when, what kind, what happened, on which device, about which
test and a comment; the texts are kept in German and English."""

import json
import os
import tempfile
import threading
import time

KEEP, SLACK = 5000, 500  # the file is cut back to KEEP once it holds KEEP + SLACK lines
KINDS = ("test", "result", "problem", "device", "system")
# entries written before 0.51.5 are read with today's words
FORMER = {"Test bestanden": "Test angenommen", "Test durchgefallen": "Test abgelehnt",
          "Test passed": "Test accepted", "Test failed": "Test rejected"}


def both(text):
    """{"de", "en"} of a Msg, or of a plain name that is the same in both."""
    if not text:
        return None
    english = getattr(text, "english", None)
    return {"de": str(text), "en": english() if english else str(text)}


class Journal:
    def __init__(self, path=None):
        self.path, self.lock, self.kept = path, threading.Lock(), []
        self.new = not (path and os.path.exists(path))
        if not self.new:
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    for line in f:
                        try:
                            entry = json.loads(line)
                        except ValueError:
                            continue
                        if isinstance(entry, dict) and "time" in entry:
                            self.kept.append(entry)
            except OSError:
                pass

    def add(self, kind, event, test="", comment=None, device=None, game=None, when=None, run=None, tone=None, details=None):
        entry = {"time": when or time.time(), "kind": kind, "event": both(event), "test": str(test or ""),
                 "comment": both(comment), "device": both(device), "game": game, "run": run, "tone": tone, "details": details}
        with self.lock:
            self.kept.append(entry)
            cut = len(self.kept) >= KEEP + SLACK
            if cut:
                del self.kept[:-KEEP]
            if not self.path:
                return
            try:
                if cut:
                    handle, temp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(self.path)), suffix=".tmp")
                    with os.fdopen(handle, "w", encoding="utf-8") as f:
                        f.writelines(json.dumps(e, ensure_ascii=False) + "\n" for e in self.kept)
                    os.replace(temp, self.path)
                else:
                    with open(self.path, "a", encoding="utf-8") as f:
                        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            except OSError:
                pass

    def convert(self, change):
        """Rewrites the kept entries with change(entry), which returns an entry or None to drop it."""
        with self.lock:
            new = [e for e in map(change, self.kept) if e]
            if new == self.kept:
                return
            self.kept = new
            if self.path:
                try:
                    handle, temp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(self.path)), suffix=".tmp")
                    with os.fdopen(handle, "w", encoding="utf-8") as f:
                        f.writelines(json.dumps(e, ensure_ascii=False) + "\n" for e in new)
                    os.replace(temp, self.path)
                except OSError:
                    pass

    def entries(self, lang):
        """Newest first, in one language."""
        with self.lock:
            kept = self.kept[-KEEP:]

        def one(value):
            return value.get(lang) if isinstance(value, dict) else value

        def more(details):
            if not details:
                return None
            return {"facts": [[one(k), one(v)] for k, v in details.get("facts", ())], "lines": details.get("lines", [])}

        return [{"time": e["time"], "kind": e.get("kind"), "event": FORMER.get(one(e.get("event")), one(e.get("event"))), "test": e.get("test", ""),
                 "comment": one(e.get("comment")), "device": one(e.get("device")), "game": e.get("game"), "run": e.get("run"), "tone": e.get("tone"),
                 "details": more(e.get("details"))}
                for e in sorted(kept, key=lambda e: -e["time"])]
