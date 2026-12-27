#!/usr/bin/env python3
"""SPSA tuning of the search constants of a UCI engine.

The engine must offer the constants as UCI options. It names them with the command line argument
`tune`, one per line: `name, int, value, min, max, c_end, r_end` (the SPSA input of OpenBench),
or you write these lines into a file and pass it with --params-file.

Plays short games between two copies of the engine whose tunable constants are shifted in
opposite random directions, and moves the constants towards the better side (simultaneous
perturbation stochastic approximation, as in OpenBench). Needs python-chess
(`pip install chess`).

    python3 spsa/spsa.py --engine build/engine --iterations 2000 --pairs 4 \\
        --tc 5+0.05 --concurrency 4 --state spsa_state.json

Games start from the positions of an EPD file (--openings) and are cut short like the SPRT matches
(resign and draw rules, off with --no-adjudication). Games lost on time, by a crash or by an illegal
move count as losses and are reported separately.

The state file is
written after every iteration; running the script again with the same file continues the run.
The result is printed as `setoption` lines and can be put into a profile or a GUI.
"""
import argparse
import asyncio
import concurrent.futures as cf
import json
import os
import random
import subprocess
import sys
import time

try:
    import chess
    import chess.engine
except ImportError:
    sys.exit("spsa.py needs python-chess: pip install chess")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import jsonout  # noqa: E402
OPENINGS = os.path.join(os.path.dirname(HERE), "sprt", "openings.epd")
RESIGN_SCORE, RESIGN_PLIES = 600, 6  # both engines agree for 3 moves each
DRAW_SCORE, DRAW_PLIES, DRAW_MOVE = 10, 16, 40
FAULTS = {"time": "on time", "crash": "by a crash", "illegal": "by an illegal move"}


def start_position(line):
    """Board of an EPD line; lines with the move counters (FEN) are accepted as well."""
    fields = line.split(";")[0].split()
    if len(fields) == 6 and fields[4].isdigit() and fields[5].isdigit():
        return chess.Board(" ".join(fields))
    board = chess.Board()
    board.set_epd(line)
    return board


def read_openings(path):
    with open(path, encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]
    if not lines:
        sys.exit("no positions in " + path)
    try:
        for line in lines:
            start_position(line)
    except ValueError as e:
        sys.exit(f"{path}: not an EPD or FEN line: {e}")
    return lines


def read_params(engine, names, path=None):
    if path:
        with open(path, encoding="utf-8") as f:
            out = f.read()
    else:
        out = subprocess.run([engine, "tune"], capture_output=True, text=True, check=True).stdout
    params = {}
    for line in out.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 7 or parts[1] != "int":
            continue
        name = parts[0]
        if names and name not in names:
            continue
        value, lo, hi, c_end, r_end = (float(x) for x in parts[2:])
        params[name] = {"value": value, "min": lo, "max": hi, "c_end": c_end, "r_end": r_end}
    if not params:
        sys.exit("no tunable constants found (engine command 'tune')")
    uci = subprocess.run([engine], input="uci\nquit\n", capture_output=True, text=True).stdout
    missing = [n for n in params if f"option name {n} type" not in uci]
    if missing:
        sys.exit("the engine does not list the tunable constants as UCI options; "
                 "they are needed to set them")
    return params


def adjudicate(board, scores):
    """Result from White's view if the last scores (White's view, one per ply) settle the game, else None."""
    last = scores[-RESIGN_PLIES:]
    if len(last) == RESIGN_PLIES:
        if min(last) >= RESIGN_SCORE:
            return 1.0
        if max(last) <= -RESIGN_SCORE:
            return 0.0
    last = scores[-DRAW_PLIES:]
    if board.fullmove_number > DRAW_MOVE and len(last) == DRAW_PLIES and max(map(abs, last)) <= DRAW_SCORE:
        return 0.5
    return None


def play_game(engine, opts_white, opts_black, opening, base, inc, hash_mb, margin=0.05, adjudication=True):
    """Returns (result from White's view: 1, 0.5 or 0, fault: None, "time", "crash" or "illegal")."""
    engines = []
    side = 0
    try:
        for side, opts in enumerate((opts_white, opts_black)):
            e = chess.engine.SimpleEngine.popen_uci(engine)
            engines.append(e)
            e.configure(dict(opts, Hash=hash_mb, Threads=1))
        board = start_position(opening)
        clock = [base, base]
        scores = []
        while not board.is_game_over(claim_draw=True) and board.ply() < 500:
            side = 0 if board.turn == chess.WHITE else 1
            limit = chess.engine.Limit(white_clock=max(clock[0], 0.001), black_clock=max(clock[1], 0.001),
                                       white_inc=inc, black_inc=inc)
            t0 = time.monotonic()
            result = engines[side].play(board, limit, info=chess.engine.INFO_SCORE)
            clock[side] -= time.monotonic() - t0
            lost = 0.0 if side == 0 else 1.0
            if clock[side] < -margin:
                return lost, "time"
            if result.move is None or result.move not in board.legal_moves:
                return lost, "illegal"
            board.push(result.move)
            clock[side] += inc
            score = result.info.get("score")
            if adjudication and score is not None:
                scores.append(score.white().score(mate_score=100000))
                decided = adjudicate(board, scores)
                if decided is not None:
                    return decided, None
            else:
                scores.clear()
        outcome = board.outcome(claim_draw=True)
        if outcome is None or outcome.winner is None:
            return 0.5, None
        return (1.0 if outcome.winner == chess.WHITE else 0.0), None
    except (asyncio.TimeoutError, TimeoutError):  # no answer at all
        return (0.0 if side == 0 else 1.0), "time"
    except chess.engine.EngineTerminatedError:
        return (0.0 if side == 0 else 1.0), "crash"
    except chess.engine.EngineError:  # python-chess rejects an illegal or unreadable best move
        return (0.0 if side == 0 else 1.0), "illegal"
    finally:
        for e in engines:
            try:
                e.quit()
            except Exception:
                pass
            e.close()


def main():
    ap = argparse.ArgumentParser(description="SPSA tuning of the search constants of a UCI engine")
    ap.add_argument("--engine", required=True)
    ap.add_argument("--iterations", type=int, default=1000)
    ap.add_argument("--pairs", type=int, default=2, help="game pairs per iteration")
    ap.add_argument("--tc", default="5+0.05", help="base+increment in seconds")
    ap.add_argument("--concurrency", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--hash", type=int, default=16)
    ap.add_argument("--openings", default=OPENINGS, help="EPD file; default: sprt/openings.epd")
    ap.add_argument("--no-adjudication", action="store_true", help="play every game to its end")
    ap.add_argument("--time-margin", type=int, default=50, metavar="MS",
                    help="milliseconds a clock may run over before the game is lost on time")
    ap.add_argument("--params", default="", help="comma-separated subset (default: all)")
    ap.add_argument("--params-file", help="constants from a file instead of the engine's tune command")
    ap.add_argument("--state", default="spsa_state.json")
    ap.add_argument("--alpha", type=float, default=0.602)
    ap.add_argument("--gamma", type=float, default=0.101)
    ap.add_argument("--A-ratio", type=float, default=0.1, dest="a_ratio")
    args = ap.parse_args()

    base, inc = (float(x) for x in args.tc.split("+")) if "+" in args.tc else (float(args.tc), 0.0)
    names = [n.strip() for n in args.params.split(",") if n.strip()]
    openings = read_openings(args.openings)
    if os.path.exists(args.state):
        with open(args.state) as f:
            state = json.load(f)
    else:
        state = {"iteration": 0, "params": read_params(args.engine, names, args.params_file)}
    params = state["params"]
    faults = state.setdefault("faults", {kind: 0 for kind in FAULTS})
    N = args.iterations
    A = args.a_ratio * N

    while state["iteration"] < N:
        k = state["iteration"]
        plus, minus, deltas = {}, {}, {}
        for name, p in params.items():
            c = p["c_end"] * N ** args.gamma
            a = p["r_end"] * p["c_end"] ** 2 * (A + N) ** args.alpha
            p["c_k"] = c / (k + 1) ** args.gamma
            p["a_k"] = a / (A + k + 1) ** args.alpha
            d = random.choice((-1, 1))
            deltas[name] = d
            plus[name] = int(round(min(p["max"], max(p["min"], p["value"] + p["c_k"] * d))))
            minus[name] = int(round(min(p["max"], max(p["min"], p["value"] - p["c_k"] * d))))
        jobs = []
        with cf.ThreadPoolExecutor(args.concurrency) as ex:
            for g in range(args.pairs):
                opening = random.choice(openings)
                for sign, white, black in ((1, plus, minus), (-1, minus, plus)):
                    jobs.append((sign, ex.submit(play_game, args.engine, white, black, opening, base, inc, args.hash,
                                                 args.time_margin / 1000, not args.no_adjudication)))
            score = 0.0  # wins - losses of the "plus" engine
            new = dict.fromkeys(FAULTS, 0)
            for sign, job in jobs:
                r, fault = job.result()
                if fault:
                    new[fault] += 1
                score += (r - 0.5) * 2 * sign
        if new["crash"] == len(jobs):
            sys.exit("every game of this iteration ended in a crash; check the engine")
        for kind, count in new.items():
            faults[kind] = faults.get(kind, 0) + count
        for name, p in params.items():
            p["value"] = min(p["max"], max(p["min"], p["value"] + p["a_k"] * score / (p["c_k"] * deltas[name])))
        state["iteration"] = k + 1
        with open(args.state + ".tmp", "w") as f:
            json.dump(state, f, indent=1)
        os.replace(args.state + ".tmp", args.state)
        print(f"iteration {k + 1}/{N}: score {score:+.0f}  " +
              " ".join(f"{n}={p['value']:.1f}" for n, p in params.items()), flush=True)
        if any(new.values()):
            print("  games lost " + ", ".join(f"{FAULTS[k]}: {n}" for k, n in new.items() if n), flush=True)

    total = sum(faults.values())
    print("\nGames lost " + ", ".join(f"{FAULTS[k]}: {faults.get(k, 0)}" for k in FAULTS) +
          (" (of %d games)" % (2 * args.pairs * N) if total else ""))
    jsonout.add(values={n: int(round(p["value"])) for n, p in params.items()}, faults=faults)
    print("\nResult:")
    for n, p in params.items():
        print(f"setoption name {n} value {int(round(p['value']))}")


if __name__ == "__main__":
    sys.exit(jsonout.run(main))
