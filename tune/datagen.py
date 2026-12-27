#!/usr/bin/env python3
"""Training positions from self-play: an engine plays itself with a fixed number of nodes per move.

    python3 tune/datagen.py --engine build/engine --games 10000 --nodes 5000 --out train.epd

Every game starts with a few random moves, so that no two games are alike. Quiet positions are
written with the search score and the result of their game:

    <position> c9 "1-0"; ce 35;      (ce: centipawns for the side to move)

Stop it at any time; the same command continues where it stopped.
Exit code: 0 = all games played, 2 = the engine failed."""

import argparse
import concurrent.futures as cf
import json
import os
import random
import re
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "watch"))
import benchlab_config  # noqa: E402
import chessmini  # noqa: E402
import jsonout  # noqa: E402
from uciproc import Engine, Gone  # noqa: E402

SCORE = re.compile(r"\bscore (cp|mate) (-?\d+)")
MAX_PLIES = 400


def legal(board):
    return [m for m in board.pseudo() if board.legal(m)]


def bare(board):
    """No side can mate: kings with at most one minor piece."""
    rest = [p.lower() for p in board.b if p and p.lower() != "k"]
    return len(rest) == 0 or len(rest) == 1 and rest[0] in "bn"


def uci(move):
    return chessmini.name(move[0]) + chessmini.name(move[1]) + (move[2].lower() if len(move) > 2 else "")


def opening(rng, plies):
    """A start position after some random moves, not already decided by check or end of game."""
    while True:
        board = chessmini.Board()
        for _ in range(plies + rng.randint(0, 1)):
            moves = legal(board)
            if not moves:
                break
            board = board.after(rng.choice(moves))
        if legal(board):
            return board


def play(engine, rng, a):
    """([(position, score)], result) of one game."""
    board = opening(rng, a.random_plies)
    engine.send("ucinewgame")
    engine.ready()
    start, moves, seen, rows = board.fen(), [], {}, []
    decided = 0
    while True:
        options = legal(board)
        if not options:
            return rows, ("0-1" if board.white else "1-0") if board.in_check(board.white) else "1/2-1/2"
        key = " ".join(board.fen().split()[:4])
        seen[key] = seen.get(key, 0) + 1
        if seen[key] >= 3 or board.half >= 100 or bare(board) or len(moves) >= MAX_PLIES:
            return rows, "1/2-1/2"
        engine.send("position fen %s%s" % (start, " moves " + " ".join(moves) if moves else ""))
        engine.send("go nodes %d" % a.nodes)
        lines = engine.until(lambda x: x.startswith("bestmove"), 120)
        best = lines[-1].split()[1].lower() if len(lines[-1].split()) > 1 else ""
        move = next((m for m in options if uci(m) == best), None)
        if move is None:
            raise Gone("illegal move '%s' in %s" % (best, board.fen()))
        found = [m for m in map(SCORE.search, lines) if m]
        if found:
            kind, value = found[-1].group(1), int(found[-1].group(2))
            capture = bool(board.b[move[1]]) or (board.b[move[0]].lower() == "p" and move[1] == board.ep)
            if kind == "cp" and not board.in_check(board.white) and not capture and not (len(move) > 2 and move[2]) \
                    and abs(value) <= a.max_score * 100:
                rows.append((key, value))
            # Stop games that are clearly decided, as test matches do.
            white = value if board.white else -value
            if kind == "mate":
                white = 100000 if white > 0 else -100000
            decided = decided + (1 if white > 0 else -1) if abs(white) >= 1500 and decided * white >= 0 else 0
            if abs(decided) >= 6:
                return rows, "1-0" if decided > 0 else "0-1"
        moves.append(best)
        board = board.after(move)


def main():
    p = argparse.ArgumentParser(description="Training positions from self-play.")
    p.add_argument("--config", help="default: benchlab.ini in the current folder")
    p.add_argument("--engine", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--games", type=int, default=1000)
    p.add_argument("--nodes", type=int, default=5000, help="nodes per move")
    p.add_argument("--random-plies", type=int, default=8, help="random half moves at the start")
    p.add_argument("--max-score", type=float, default=20.0, help="leave out positions with a larger score (pawns)")
    p.add_argument("--concurrency", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    p.add_argument("--hash", type=int, default=16)
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    if a.games < 1 or a.nodes < 1 or a.concurrency < 1:
        raise ValueError("--games, --nodes and --concurrency must be at least 1")
    path, args = os.path.abspath(a.engine), benchlab_config.load(a.config, os.getcwd()).engine_args()
    state_path = a.out + ".state"
    wanted = {"nodes": a.nodes, "random_plies": a.random_plies, "seed": a.seed, "max_score": a.max_score}
    state = {"settings": wanted, "done": [], "bytes": 0, "positions": 0}
    if os.path.isfile(state_path):
        with open(state_path, encoding="utf-8") as f:
            state = json.load(f)
        if state["settings"] != wanted:
            raise ValueError("%s was written with other settings; use another --out" % a.out)
    elif os.path.exists(a.out):
        raise ValueError("%s exists and has no .state file; use another --out" % a.out)
    done = set(state["done"])
    todo = [i for i in range(a.games) if i not in done]
    local, lock, engines = threading.local(), threading.Lock(), []

    def game(index):
        if not hasattr(local, "engine"):
            local.engine = Engine(path, args)
            engines.append(local.engine)
            if "Hash" in local.engine.options:
                local.engine.send("setoption name Hash value %d" % a.hash)
        rows, result = play(local.engine, random.Random(a.seed * 1000003 + index), a)
        with lock:
            out.write("".join('%s c9 "%s"; ce %d;\n' % (fen, result, score) for fen, score in rows).encode())
            out.flush()
            done.add(index)
            state.update(done=sorted(done), bytes=out.tell(), positions=state["positions"] + len(rows))
            with open(state_path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(state, f)
            os.replace(state_path + ".tmp", state_path)
            if len(done) % 100 == 0 or len(done) == a.games:
                print("%d/%d games, %d positions" % (len(done), a.games, state["positions"]), flush=True)

    with open(a.out, "r+b" if os.path.exists(a.out) else "w+b") as out:
        out.truncate(state["bytes"])  # a game that was cut off in the middle of writing
        out.seek(state["bytes"])
        pool = cf.ThreadPoolExecutor(a.concurrency)
        try:
            for job in cf.as_completed([pool.submit(game, i) for i in todo]):
                job.result()
        except KeyboardInterrupt:
            pool.shutdown(cancel_futures=True)
            print("Stopped. The same command continues.")
        finally:
            pool.shutdown(cancel_futures=True)
            for e in engines:
                e.close()
    jsonout.add(games=len(done), positions=state["positions"], file=a.out)
    print("%d positions from %d games in %s" % (state["positions"], len(done), a.out))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError, KeyError, Gone) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
