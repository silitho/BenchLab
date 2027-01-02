"""What has been read of a games file, kept on disk (ME-1087): the figures of its games, the place up to
which they were read and a format number. After a restart only the games added since are read; the games
file stays the original, and a kept file that does not fit it is ignored and written anew."""

import hashlib
import json
import os
import threading

from i18n import Both, Dec, Msg

# Raise it whenever what is counted changes: older files are then read again from the start.
FORMAT = 2
EDGE = 4096


def pack(value):
    """JSON-like form of the figures: tuples, keys that are no strings and texts in two languages included."""
    if isinstance(value, Both):
        return {"~b": [str(value), value.other]}
    if isinstance(value, Msg):
        return {"~m": [value.template, [pack(a) for a in value.args]]}
    if isinstance(value, Dec):
        return {"~n": [str(value), value.plain]}
    if isinstance(value, dict):
        return {"~d": [[pack(k), pack(v)] for k, v in value.items()]}
    if isinstance(value, tuple):
        return {"~t": [pack(v) for v in value]}
    if isinstance(value, list):
        return [pack(v) for v in value]
    return value


def unpack(value):
    if isinstance(value, list):
        return [unpack(v) for v in value]
    if not isinstance(value, dict):
        return value
    (kind, body), = value.items()
    if kind == "~d":
        return {unpack(k): unpack(v) for k, v in body}
    if kind == "~t":
        return tuple(unpack(v) for v in body)
    if kind == "~m":
        return Msg(body[0], *[unpack(a) for a in body[1]])
    if kind == "~b":
        return Both(*body)
    text = str.__new__(Dec, body[0])
    text.plain = body[1]
    return text


def edges(path, offset):
    """A mark of the first `offset` bytes: their beginning and end. A file that was written anew differs."""
    with open(path, "rb") as f:
        head = f.read(min(EDGE, offset))
        f.seek(max(0, offset - EDGE))
        tail = f.read(min(EDGE, offset))
    return hashlib.sha1(head + b"\0" + tail).hexdigest()


class Store:
    def __init__(self, folder):
        self.folder = folder

    def path(self, source):
        return os.path.join(self.folder, hashlib.sha1(os.path.realpath(source).encode()).hexdigest() + ".json")

    def load(self, source):
        """What was kept of the games file `source`, if it still fits, else None."""
        try:
            with open(self.path(source), encoding="utf-8") as f:
                kept = json.load(f)
            if kept["format"] != FORMAT or os.path.getsize(source) < kept["offset"] \
                    or edges(source, kept["offset"]) != kept["mark"]:
                return None
            return kept
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def save(self, source, offset, **figures):
        """A full disk or a folder that cannot be written costs the quick start, never the page."""
        try:
            os.makedirs(self.folder, exist_ok=True)
            path = self.path(source)
            aside = "%s.%d.tmp" % (path, threading.get_ident())  # the page and the messages may both write
            with open(aside, "w", encoding="utf-8") as f:
                # dumps, not dump: many times faster
                f.write(json.dumps(dict(figures, format=FORMAT, offset=offset, mark=edges(source, offset),
                                        source=source), separators=(",", ":")))
            os.replace(aside, path)
        except (OSError, ValueError):
            pass
