"""An approximate name for a test's start position: the named position it is closest to, from the file of
[paths] opening_names. The start positions of SPRT openings almost never occur in an opening list themselves."""

import json
import os
import re
import threading

import chessmini
import interim
from i18n import Msg

DATA = None
LINE = re.compile(r'\s*\{"\w+", "(.*?)", "(.*?)"\},')
PIECES = "PNBRQKpnbrqk"
NEAR = 6  # bits: at most three pieces stand elsewhere

_known, _cache = [], {}
# ME-1087: finding the names takes minutes for thousands of positions, so they are kept on disk
_file, _new, _saving = None, 0, threading.Lock()
_ones = getattr(int, "bit_count", lambda x: bin(x).count("1"))  # Python 3.10, else slower


def bits(board):
    """A board as one number, 64 bits for each kind of piece."""
    out, square = 0, 0
    for c in board:
        if c.isdigit():
            square += int(c)
        elif c != "/":
            out |= 1 << (64 * PIECES.index(c) + square)
            square += 1
    return out


def use(path):
    """The file of named positions; without one the names only say what the pawns look like."""
    global DATA
    DATA = path
    _known.clear()
    _cache.clear()
    keep_in(None)


def source():
    """What the kept names were found with; another list of names makes them worthless."""
    try:
        st = os.stat(DATA) if DATA else None
    except OSError:
        st = None
    return [interim.FORMAT, NEAR, DATA, st and st.st_size, st and int(st.st_mtime)]


def keep_in(path):
    """The file that holds the names found so far, and takes over what it holds."""
    global _file, _new
    _file, _new = path, 0
    if not path:
        return
    try:
        with open(path, encoding="utf-8") as f:
            kept = json.load(f)
        if kept["source"] == source():
            names = {k: interim.unpack(v) for k, v in kept["names"].items()}
            known = [(k, name) for k, name in kept["known"]]
            _cache.update(names)
            _known[:] = known
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass


def save():
    """Writes the names found since the last time."""
    global _new
    with _saving:
        if not _file or not _new:
            return
        _new = 0
        try:
            os.makedirs(os.path.dirname(_file), exist_ok=True)
            with open(_file + ".tmp", "w", encoding="utf-8") as f:
                f.write(json.dumps({"source": source(), "known": list(_known),
                                    "names": {k: interim.pack(v) for k, v in dict(_cache).items()}},
                                   separators=(",", ":")))
            os.replace(_file + ".tmp", _file)
        except OSError:
            pass


def parse(line):
    """(name, moves) of one line: "eco<tab>name<tab>moves" as in lichess-org/chess-openings, or
    {"eco", "name", "moves"}, as in a C++ table. None for other lines."""
    m = LINE.match(line)
    if m:
        return m.group(1), m.group(2)
    words = line.rstrip("\n").split("\t")
    return (words[1], words[2]) if len(words) == 3 and words[2][:1].isdigit() else None


def known():
    if not _known and DATA:
        seen = set()
        try:
            with open(DATA, encoding="utf-8") as f:
                for line in f:
                    found = parse(line)
                    if not found:
                        continue
                    board = chessmini.Board()
                    try:
                        for san in re.sub(r"\d+\.", "", found[1]).split():
                            board = board.after(board.from_san(san))
                            placement = board.fen().split()[0]
                            if placement not in seen:  # the first and shortest name of a position
                                seen.add(placement)
                                _known.append((bits(placement), found[0].split(":")[0]))
                    except (ValueError, IndexError):
                        continue  # a line this board cannot play
        except OSError:
            pass
    return _known


def shape(placement):
    """What the middle pawns say, when no named position is near."""
    b = chessmini.Board(placement + " w - - 0 1").b
    if sum(1 for p in b if p and p.lower() != "p") <= 6:
        return Msg("Endspiel")
    at = lambda name: b[chessmini.square(name)]
    if at("e4") == "P":
        return Msg("Offene Stellung (e4 e5)") if at("e5") == "p" else Msg("Sizilianischer Aufbau") \
            if at("c5") == "p" else Msg("e4-Aufbau")
    if at("d4") == "P":
        return Msg("Damenbauern-Aufbau (d4 d5)") if at("d5") == "p" else Msg("d4-Aufbau")
    return Msg("Englischer Aufbau") if at("c4") == "P" else Msg("Flankenaufbau")


def label(fen):
    global _new
    placement = fen.split()[0]
    if placement not in _cache:
        here = bits(placement)
        distance, name = min(((_ones(here ^ k), name) for k, name in known()), default=(99, ""))
        _cache[placement] = name if distance == 0 else Msg("ähnlich %s", name) if distance <= NEAR else shape(placement)
        _new += 1
        if _new >= 500:  # not everything is lost if the server stops in the middle
            save()
    return _cache[placement]
