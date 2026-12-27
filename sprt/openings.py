#!/usr/bin/env python3
"""Checks an opening file (EPD or FEN, one position per line) before games are wasted on it.

    python3 sprt/openings.py sprt/openings.epd
    python3 sprt/openings.py my.epd --engine build/engine --out clean.epd

Reports unreadable and impossible positions, duplicates, finished games, positions with a large
difference in material and, with --engine, positions the engine already judges as one-sided.
--out writes the file without them.

Exit code: 0 = nothing found, 1 = findings, 2 = the file cannot be read."""

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "watch"))
import benchlab_config  # noqa: E402
import chessmini  # noqa: E402
import jsonout  # noqa: E402
from uciproc import Engine, Gone  # noqa: E402

VALUES = {"p": 1, "n": 3, "b": 3, "r": 5, "q": 9}
SCORE = re.compile(r"\bscore (cp|mate) (-?\d+)")


def position(line):
    """(board, four FEN fields) of a line; raises ValueError."""
    fields = line.split(";")[0].split()
    if len(fields) < 4 or fields[1] not in ("w", "b"):
        raise ValueError("not an EPD or FEN line")
    rows = fields[0].split("/")
    if len(rows) != 8 or any(sum(int(c) if c.isdigit() else 1 for c in r) != 8 for r in rows) \
            or re.search(r"[^pnbrqkPNBRQK1-8/]", fields[0]):
        raise ValueError("broken board")
    if fields[0].count("K") != 1 or fields[0].count("k") != 1:
        raise ValueError("needs exactly one king each")
    board = chessmini.Board(" ".join(fields[:4]))
    if board.in_check(not board.white):
        raise ValueError("the side not to move is in check")
    return board, " ".join(fields[:4])


def material(board):
    """White minus Black in pawns."""
    return sum(VALUES.get(p.lower(), 0) * (1 if p.isupper() else -1) for p in board.b if p)


def settled(board, alpha=-1000, beta=1000, depth=6):
    """Material for the side to move after the captures: a piece about to be taken back counts as even."""
    stand = material(board) if board.white else -material(board)
    if depth == 0 or stand >= beta:
        return stand
    alpha = max(alpha, stand)
    takes = [m for m in board.pseudo() if board.b[m[1]] and board.legal(m)]
    for move in sorted(takes, key=lambda m: -VALUES.get(board.b[m[1]].lower(), 0)):
        alpha = max(alpha, -settled(board.after(move), -beta, -alpha, depth - 1))
        if alpha >= beta:
            break
    return alpha


def evaluate(engine, fen, nodes):
    """Score in pawns from the side to move."""
    engine.send("position fen %s 0 1" % fen)
    engine.send("go nodes %d" % nodes)
    lines = engine.until(lambda x: x.startswith("bestmove"), 120)
    found = [m for m in map(SCORE.search, lines) if m]
    if not found:
        return 0.0
    kind, value = found[-1].groups()
    return int(value) / 100 if kind == "cp" else 1000.0


def check(lines, max_material=3, engine=None, nodes=100000, max_score=1.5):
    """[(line number, problem)] and the lines without a problem."""
    seen, findings, good = {}, [], []
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            board, fen = position(line)
        except (ValueError, IndexError, KeyError) as e:
            findings.append((number, "unreadable: %s" % e))
            continue
        problem = None
        if fen in seen:
            problem = "same position as line %d" % seen[fen]
        elif not any(board.legal(m) for m in board.pseudo()):
            problem = "no legal move, the game is over"
        elif abs(settled(board)) >= max_material:
            problem = "material differs by %d after the captures" % abs(settled(board))
        elif engine:
            score = evaluate(engine, fen, nodes)
            if abs(score) > max_score:
                problem = "one-sided: the engine says %+.2f for the side to move" % score
        seen.setdefault(fen, number)
        if problem:
            findings.append((number, problem))
        else:
            good.append(line)
    return findings, good


def main():
    p = argparse.ArgumentParser(description="Check an opening file.")
    p.add_argument("--config", help="default: benchlab.ini in the current folder")
    p.add_argument("file")
    p.add_argument("--max-material", type=int, default=3, help="pawns of difference that count as one-sided")
    p.add_argument("--engine", help="judge every position with this engine")
    p.add_argument("--nodes", type=int, default=100000)
    p.add_argument("--max-score", type=float, default=1.5, help="pawns")
    p.add_argument("--out", help="write the positions without findings to this file")
    p.add_argument("--limit", type=int, default=20, help="findings to print")
    a = p.parse_args()
    if a.file.lower().endswith(".pgn"):
        raise ValueError("only EPD and FEN files are checked")
    with open(a.file, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    engine = None
    if a.engine:
        engine = Engine(os.path.abspath(a.engine), benchlab_config.load(a.config, os.getcwd()).engine_args())
    try:
        findings, good = check(lines, a.max_material, engine, a.nodes, a.max_score)
    finally:
        if engine:
            engine.close()
    for number, problem in findings[:a.limit]:
        print("line %d: %s" % (number, problem))
    if len(findings) > a.limit:
        print("... and %d more (--limit)" % (len(findings) - a.limit))
    print("%d positions, %d without findings, %d with findings" % (len(good) + len(findings), len(good), len(findings)))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write("".join(line + "\n" for line in good))
        print("Written: " + a.out)
    jsonout.add(positions=len(good) + len(findings), findings=[{"line": n, "problem": t} for n, t in findings])
    return 1 if findings else 0


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError, Gone) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
