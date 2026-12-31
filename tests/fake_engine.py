#!/usr/bin/env python3
"""A tiny UCI engine for the tests: it plays a random legal move. Argument "tune" lists one constant."""

import os
import random
import time
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), os.pardir, "watch"))
import chessmini  # noqa: E402


def main():
    if sys.argv[1:] == ["tune"]:
        print("Margin, int, 50, 0, 100, 5, 0.002")
        return
    board, chess960 = chessmini.Board(), False
    for line in sys.stdin:
        words = line.split()
        if not words:
            continue
        if words[0] == "uci":
            print("id name FakeEngine 1.0\noption name Hash type spin default 16 min 1 max 64\n"
                  "option name Threads type spin default 1 min 1 max 1\n"
                  "option name Margin type spin default 50 min 0 max 100\n"
                  "option name UCI_Chess960 type check default false\n"
                  "option name Careful type check default false\nuciok")
        elif words[0] == "setoption" and words[1:3] == ["name", "UCI_Chess960"]:
            chess960 = words[-1] == "true"
        elif words[0] == "isready":
            print("readyok")
        elif words[0] == "position":
            try:
                moves = words.index("moves") if "moves" in words else len(words)
                new = chessmini.Board() if words[1] == "startpos" else chessmini.Board(" ".join(words[2:moves]))
                new.chess960 = new.chess960 or chess960
                for uci in words[moves + 1:]:
                    new = new.after(new.from_uci(uci))
                board = new
            except (ValueError, IndexError, KeyError, TypeError):
                pass  # broken input keeps the old position
        elif words[0] == "go":
            try:
                legal = [m for m in board.pseudo() if board.legal(m)]
            except (ValueError, IndexError, KeyError, TypeError):
                legal = []  # a position from broken input
            time.sleep(float(os.environ.get("FAKE_DELAY", "0")))
            move = random.choice(legal) if legal else None
            text = "0000"
            if move:
                text = chessmini.name(move[0]) + chessmini.name(move[1]) + (move[2].lower() if len(move) > 2 and move[2] else "")
            print("info depth 1 score cp 0 nodes 1 nps 1000 pv %s\nbestmove %s" % (text, text))
        elif words[0] == "quit":
            return
        sys.stdout.flush()


if __name__ == "__main__":
    main()
