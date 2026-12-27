#!/usr/bin/env python3
"""Runs an engine over test positions in EPD format and keeps the history per version.

    python3 epd/epd.py run --engine build/engine --suite wac.epd --movetime 1000 --label v1.2
    python3 epd/epd.py history

Every line of a suite has a position and the best moves (bm) or moves to avoid (am), as in the
suites Win at Chess, Bratko-Kopec or the Strategic Test Suite. No suite comes with Chess BenchLab;
check the licence of the file you use. Results are added to epd_history.json in the current folder,
which the spectator page shows. They compare tactics and endgames between versions and do not
replace an SPRT.

Exit code: 0 = the run is stored, 2 = it could not run."""

import argparse
import concurrent.futures as cf
import json
import os
import re
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "watch"))
import benchlab_config  # noqa: E402
import jsonout  # noqa: E402
import chessmini  # noqa: E402
from uciproc import Engine, Gone  # noqa: E402

HISTORY = "epd_history.json"
OPERATION = re.compile(r'\s*(\w+)\s+((?:"[^"]*"|[^;"])*);')


def uci_move(move):
    return chessmini.name(move[0]) + chessmini.name(move[1]) + (move[2].lower() if len(move) > 2 and move[2] else "")


def read_suite(path):
    """[{id, fen, bm: {uci}, am: {uci}}]; a line that cannot be read is an error."""
    positions = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for number, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            fields = line.split(None, 4)
            if len(fields) < 5:
                raise ValueError("%s line %d: no operation such as bm" % (path, number))
            fen = " ".join(fields[:4]) + " 0 1"
            operations = dict((k, v.strip()) for k, v in OPERATION.findall(fields[4] + ";"))
            board = chessmini.Board(fen)
            moves = {}
            for key in ("bm", "am"):
                try:
                    moves[key] = {uci_move(board.from_san(san)) for san in operations.get(key, "").split()}
                except (ValueError, IndexError) as e:
                    raise ValueError("%s line %d: %s" % (path, number, e)) from None
            if not moves["bm"] and not moves["am"]:
                raise ValueError("%s line %d: neither bm nor am" % (path, number))
            name = operations.get("id", "").strip('"') or "line %d" % number
            positions.append({"id": name, "fen": fen, **moves})
    if not positions:
        raise ValueError("no positions in " + path)
    return positions


def solved(position, move):
    return (not position["bm"] or move in position["bm"]) and move not in position["am"]


def search_all(engine_path, args, positions, go, limit, hash_mb, concurrency):
    """The engine's move for every position (None if it failed to answer)."""
    local, engines, lock = threading.local(), [], threading.Lock()

    def one(position):
        try:
            if not getattr(local, "engine", None):
                local.engine = Engine(engine_path, args)
                with lock:
                    engines.append(local.engine)
                if "Hash" in local.engine.options:
                    local.engine.send("setoption name Hash value %d" % hash_mb)
            engine = local.engine
            engine.send("ucinewgame")
            engine.ready()
            engine.send("position fen " + position["fen"])
            engine.send(go)
            words = engine.until(lambda x: x.startswith("bestmove"), limit)[-1].split()
            return words[1].lower() if len(words) > 1 else None
        except (Gone, OSError):
            local.engine = None  # start a new one for the next position
            return None

    try:
        with cf.ThreadPoolExecutor(concurrency) as pool:
            return list(pool.map(one, positions))
    finally:
        for engine in engines:
            engine.close()


def load_history(path=HISTORY):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except OSError:
        return []


def run(a, config):
    if sum(x is not None for x in (a.movetime, a.depth, a.nodes)) > 1:
        raise ValueError("give only one of --movetime, --depth and --nodes")
    if a.depth is not None:
        go, limit, text = "go depth %d" % a.depth, a.timeout, "depth %d" % a.depth
    elif a.nodes is not None:
        go, limit, text = "go nodes %d" % a.nodes, a.timeout, "%d nodes" % a.nodes
    else:
        ms = a.movetime or 1000
        go, limit, text = "go movetime %d" % ms, ms / 1000 + 20, "%d ms" % ms
    positions = read_suite(a.suite)
    path = os.path.abspath(a.engine)
    probe = Engine(path, config.engine_args())
    name = probe.name
    probe.close()
    moves = search_all(path, config.engine_args(), positions, go, limit, a.hash, max(1, a.concurrency))
    failed = [p["id"] for p, m in zip(positions, moves) if m is None or not solved(p, m)]
    silent = sum(m is None for m in moves)
    if silent == len(positions):
        raise ValueError("the engine answered no position")
    entry = {"suite": os.path.basename(a.suite), "engine": name, "label": a.label or name, "limit": text,
             "time": int(time.time()), "positions": len(positions), "solved": len(positions) - len(failed),
             "no_answer": silent, "failed": failed}
    history = load_history(a.history)
    before = [e for e in history if (e.get("suite"), e.get("limit")) == (entry["suite"], text)]
    history.append(entry)
    with open(a.history + ".tmp", "w", encoding="utf-8") as f:
        json.dump(history, f, indent=1)
    os.replace(a.history + ".tmp", a.history)
    print("%s, %s, %s: %d of %d solved" % (entry["suite"], entry["label"], text, entry["solved"], len(positions)))
    if silent:
        print("%d positions without an answer" % silent)
    if before:
        old = before[-1]
        print("Before (%s): %d of %d" % (old["label"], old["solved"], old["positions"]))
        new, gone = sorted(set(old["failed"]) - set(failed)), sorted(set(failed) - set(old["failed"]))
        for title, ids in (("Newly solved", new), ("No longer solved", gone)):
            if ids:
                print("%s: %s" % (title, ", ".join(ids)))
    jsonout.add(result=entry)
    return 0


def history(a, config):
    entries = load_history(a.history)
    jsonout.add(runs=entries)
    if not entries:
        print("No runs in " + a.history)
    for e in sorted(entries, key=lambda e: (e.get("suite"), e.get("limit"), e.get("time", 0))):
        print("%-24s %-10s %-24s %4d / %d  %s" % (e["suite"], e["limit"], e["label"], e["solved"], e["positions"],
                                                  time.strftime("%Y-%m-%d %H:%M", time.localtime(e["time"]))))
    return 0


def main():
    p = argparse.ArgumentParser(description="Test positions (EPD) with a history per version.")
    p.add_argument("--config", help="default: benchlab.ini in the current folder")
    sub = p.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run", help="run a suite and store the result")
    r.add_argument("--engine", required=True)
    r.add_argument("--suite", required=True, help="EPD file with bm or am")
    r.add_argument("--label", help="name of the version (default: the engine's name)")
    r.add_argument("--movetime", type=int, help="milliseconds per position (default 1000)")
    r.add_argument("--depth", type=int)
    r.add_argument("--nodes", type=int)
    r.add_argument("--hash", type=int, default=16)
    r.add_argument("--concurrency", type=int, default=1)
    r.add_argument("--timeout", type=int, default=600, help="seconds per position with --depth or --nodes")
    r.set_defaults(run_command=run)
    h = sub.add_parser("history", help="show the stored runs")
    h.set_defaults(run_command=history)
    for s in (r, h):
        s.add_argument("--history", default=HISTORY)
    a = p.parse_args()
    return a.run_command(a, benchlab_config.load(a.config, os.getcwd()))


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError, KeyError, Gone) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
