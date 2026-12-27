#!/usr/bin/env python3
"""Where do two versions first play differently?

    python3 history/diverge.py runs/lmr_.../games.pgn          # an SPRT: new against base
    python3 history/diverge.py old/games.pgn new/games.pgn     # the same match with each version

With one file, the two games of a pair are compared: same opening, colours swapped, so the first
different move is one where "new" and "base" chose differently in the same position. With two
files (the same matches against other engines, once with the old and once with the new version),
games with the same opening, opponent and colour are compared. Pairs in which the version did
worse come first. Exit code: 0 = compared, 2 = no two games to compare."""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "watch"))
import chessmini  # noqa: E402
import jsonout  # noqa: E402
import sources  # noqa: E402

POINTS = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}


def read(path):
    if not os.path.isfile(path):
        raise ValueError("no file: " + path)
    pgn = sources.PgnFile(path)
    pgn.update()
    return [g for g in pgn.games if g["tags"].get("Result") in POINTS]


def first_difference(a, b):
    """(half-move index, position, move in a, move in b) or None."""
    one, two = sources.movetext(a["text"]), sources.movetext(b["text"])
    board = chessmini.Board(a["tags"].get("FEN", chessmini.START))
    for i, (x, y) in enumerate(zip(one, two)):
        if x[0] != y[0]:
            return i, board, x[0], y[0]
        board = board.after(board.from_san(x[0]))
    return None


def points(game, subject):
    white = game["tags"].get("White") == subject
    return POINTS[game["tags"]["Result"]] if white else 1 - POINTS[game["tags"]["Result"]]


def pairs_of_one(games):
    """Two games of one opening with swapped colours."""
    waiting, out = {}, []
    for g in games:
        t = g["tags"]
        key = (t.get("Round"), t.get("FEN"), frozenset((t.get("White"), t.get("Black"))))
        other = waiting.pop(key, None)
        if other is None:
            waiting[key] = g
        elif other["tags"].get("White") != t.get("White"):
            out.append((other, g))
    return out


def pairs_of_two(old, new, subject):
    def key(g):
        t = g["tags"]
        white = t.get("White") == subject
        return t.get("FEN"), white, t.get("Black" if white else "White")
    index = {}
    for g in old:
        index.setdefault(key(g), []).append(g)
    return [(g, index[key(g)].pop(0)) for g in new if index.get(key(g))]


def compare(files, subject="new", other="base"):
    """(differences, pairs compared, pairs in which the opponent moved differently first)"""
    out, skipped = [], 0
    if len(files) == 1:
        pairs = pairs_of_one(read(files[0]))
    else:
        pairs = pairs_of_two(read(files[0]), read(files[1]), subject)
    for a, b in pairs:
        try:
            found = first_difference(a, b)
        except (ValueError, IndexError):
            continue
        if not found:
            continue
        ply, board, x, y = found
        a_white = a["tags"].get("White") == subject
        if len(files) == 1:
            # The mover is White: in game a that is "new" if a_white, in game b the other program.
            new_move, old_move = (x, y) if a_white == board.white else (y, x)
            # Points of new in the game where it chose new_move, and of base where it chose old_move.
            game_new, game_old = (a, b) if a_white == board.white else (b, a)
            change = points(game_new, subject) - points(game_old, other)
        else:
            if a_white != board.white:
                skipped += 1  # the other engine chose first
                continue
            new_move, old_move = x, y
            change = points(a, subject) - points(b, subject)
        out.append({"ply": ply + 1, "move": board.full, "fen": board.fen(), "new": new_move, "old": old_move, "change": change,
                    "opening": a["tags"].get("Opening")})
    out.sort(key=lambda d: (d["change"], d["ply"]))
    return out, len(pairs), skipped


def main():
    p = argparse.ArgumentParser(description="First different move of two versions.")
    p.add_argument("pgn", nargs="+", help="one file of an SPRT, or old and new match")
    p.add_argument("--engine", default="new", help="name of the version under test in the PGN (default: new)")
    p.add_argument("--base", default="base", help="name of the other version in a single file")
    p.add_argument("--limit", type=int, default=20, help="positions to print")
    a = p.parse_args()
    if len(a.pgn) > 2:
        raise ValueError("give one or two files")
    if len(a.pgn) == 2:  # old first on the command line, the new one is "a"
        files = [a.pgn[1], a.pgn[0]]
    else:
        files = a.pgn
    found, pairs, skipped = compare(files, a.engine, a.base)
    if not pairs:
        raise ValueError("no two games to compare; is the engine called %r in the PGN?" % a.engine)
    for d in found[:a.limit]:
        print("move %d%s %s\n    new %s, old %s; result of the new version %+g"
              % (d["move"], "" if " w " in d["fen"] else "...", d["fen"], d["new"], d["old"], d["change"]))
    worse, better = sum(d["change"] < 0 for d in found), sum(d["change"] > 0 for d in found)
    print("%d pairs compared, %d differ (%d times the new version did worse, %d times better)%s"
          % (pairs, len(found), worse, better, ", %d left out: the opponent moved differently first" % skipped
             if skipped else ""))
    print("A difference is not a fault by itself. With fixed nodes (sprt.py --nodes) games repeat exactly.")
    jsonout.add(pairs=pairs, differences=found, skipped=skipped)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
