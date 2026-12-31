#!/usr/bin/env python3
"""How much does a build search to reach the same depth? Both search the same positions with go depth.

    python3 bench/depth.py --new build/engine --base build-old/engine --depth 12
    python3 bench/depth.py --new a --base b --positions quiet.epd

One thread, every position after ucinewgame. For each position and in total: nodes, time, selective
depth and best move of both, then the ratio of the nodes new to base and the number of changed best
moves. Fewer nodes for the same depth do not make an engine stronger; only an SPRT tells that.

Exit code: 0 = compared, 2 = it could not run."""

import argparse
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "watch"))
sys.path.insert(2, os.path.join(os.path.dirname(HERE), "check"))
import benchlab_config  # noqa: E402
import chessmini  # noqa: E402
import jsonout  # noqa: E402
from probe import PERFT  # noqa: E402
from uciproc import Engine, Gone  # noqa: E402

NODES = re.compile(r"\bnodes (\d+)")
SELDEPTH = re.compile(r"\bseldepth (\d+)")


def read_positions(path):
    """FENs of an EPD or FEN file; operations after the four fields are ignored."""
    positions = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for number, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            try:
                fields = line.split(";")[0].split()
                if len(fields) < 4 or fields[1] not in ("w", "b") or fields[0].count("/") != 7:
                    raise ValueError
                fen = " ".join(fields[:4])
                chessmini.Board(fen)
            except (ValueError, IndexError, KeyError):
                raise ValueError("%s line %d: no position" % (path, number)) from None
            clocks = fields[4:6] if len(fields) >= 6 and fields[4].isdigit() and fields[5].isdigit() else ["0", "1"]
            positions.append(fen + " " + " ".join(clocks))
    if not positions:
        raise ValueError("no positions in " + path)
    return positions


def search(engine, fen, depth, timeout):
    """{nodes, time (seconds), seldepth or None, best}"""
    engine.send("ucinewgame")
    engine.ready(timeout)
    engine.send("position fen " + fen)
    start = time.perf_counter()
    engine.send("go depth %d" % depth)
    lines = engine.until(lambda x: x.startswith("bestmove"), timeout)
    seconds = time.perf_counter() - start
    info = [x for x in lines if x.startswith("info ") and not x.startswith("info string")]
    nodes = [int(m.group(1)) for m in map(NODES.search, info) if m]
    if not nodes:
        raise ValueError("the engine reports no node count")
    deep = [int(m.group(1)) for m in map(SELDEPTH.search, info) if m]
    words = lines[-1].split()
    return {"nodes": nodes[-1], "time": round(seconds, 3), "seldepth": deep[-1] if deep else None,
            "best": words[1] if len(words) > 1 else None}


def main():
    p = argparse.ArgumentParser(description="Compare the search of two builds at a fixed depth.")
    p.add_argument("--config", help="default: benchlab.ini in the current folder")
    p.add_argument("--new", required=True)
    p.add_argument("--base", required=True)
    p.add_argument("--depth", type=int, default=10)
    p.add_argument("--positions", help="EPD or FEN file (default: six perft positions)")
    p.add_argument("--hash", type=int, default=64)
    p.add_argument("--timeout", type=int, default=600, help="seconds per position")
    a = p.parse_args()
    if a.depth < 1 or a.hash < 1 or a.timeout < 1:
        raise ValueError("--depth, --hash and --timeout must be at least 1")
    positions = read_positions(a.positions) if a.positions else [fen for _, fen, _ in PERFT]
    args = benchlab_config.load(a.config, os.getcwd()).engine_args()
    engines, rows = {}, []
    try:
        for side in ("new", "base"):
            engines[side] = e = Engine(os.path.abspath(getattr(a, side)), args)
            for name, value in (("Threads", 1), ("Hash", a.hash)):
                if name in e.options:
                    e.send("setoption name %s value %d" % (name, value))
        print("%3s %12s %12s %8s %8s %6s %6s  %s" % ("no.", "nodes new", "nodes base", "s new", "s base",
                                                     "sel n", "sel b", "best move new / base"))
        for number, fen in enumerate(positions, 1):
            row = {side: search(engines[side], fen, a.depth, a.timeout) for side in ("new", "base")}
            new, base = row["new"], row["base"]
            rows.append({"fen": fen, **row})
            print("%3d %12d %12d %8.2f %8.2f %6s %6s  %s / %s%s" % (
                number, new["nodes"], base["nodes"], new["time"], base["time"], new["seldepth"] or "-",
                base["seldepth"] or "-", new["best"], base["best"], "  changed" if new["best"] != base["best"] else ""),
                flush=True)
    finally:
        for e in engines.values():
            e.close()
    total = {side: (sum(r[side]["nodes"] for r in rows), sum(r[side]["time"] for r in rows)) for side in ("new", "base")}
    changed = sum(r["new"]["best"] != r["base"]["best"] for r in rows)
    ratio = round(total["new"][0] / total["base"][0], 4) if total["base"][0] else None
    jsonout.add(depth=a.depth, positions=rows, new_nodes=total["new"][0], base_nodes=total["base"][0],
                new_time=round(total["new"][1], 3), base_time=round(total["base"][1], 3), node_ratio=ratio,
                changed=changed)
    print("depth %d: new %d nodes in %.2f s, base %d nodes in %.2f s" % ((a.depth,) + total["new"] + total["base"]))
    print("nodes new/base: %s, %d of %d best moves changed" % ("-" if ratio is None else "%.2f" % ratio, changed,
                                                              len(rows)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError, Gone) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
