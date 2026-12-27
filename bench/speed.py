#!/usr/bin/env python3
"""Which of two builds is faster? Both search the same positions with a fixed number of nodes.

    python3 bench/speed.py --new build/engine --base build-old/engine
    python3 bench/speed.py --new a --base b --threads 4 --runs 10

The two programs run one after the other, in turns, never at the same time. The answer is the
difference in nodes per second with its 95 % range. Keep the computer quiet meanwhile.

Exit code: 0 = measured, 2 = a program does not report nodes."""

import argparse
import math
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "watch"))
sys.path.insert(2, os.path.join(os.path.dirname(HERE), "check"))
import benchlab_config  # noqa: E402
import jsonout  # noqa: E402
import load  # noqa: E402
from probe import PERFT  # noqa: E402
from uciproc import Engine, Gone  # noqa: E402

NODES = re.compile(r"\bnodes (\d+)")
# Student's t for 95 % with n-1 degrees of freedom
T = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26, 10: 2.23, 15: 2.13, 20: 2.09, 30: 2.04}


def speed(engine, nodes, positions):
    """Nodes per second over all positions, by the clock of this script."""
    total, seconds = 0, 0.0
    engine.send("ucinewgame")
    engine.ready()
    for fen in positions:
        engine.send("position fen " + fen)
        start = time.perf_counter()
        engine.send("go nodes %d" % nodes)
        lines = engine.until(lambda x: x.startswith("bestmove"), 600)
        seconds += time.perf_counter() - start
        found = [int(m.group(1)) for m in map(NODES.search, lines) if m]
        if not found:
            raise ValueError("the engine reports no node count")
        total += found[-1]
    return total / seconds


def interval(ratios):
    """(mean, 95 % error) in percent of nodes-per-second ratios."""
    logs = [math.log(r) for r in ratios]
    n, mean = len(logs), sum(logs) / len(logs)
    if n < 2:
        return 100 * math.expm1(mean), None
    se = math.sqrt(sum((x - mean) ** 2 for x in logs) / (n - 1) / n)
    t = T[max(k for k in T if k <= n - 1)]
    return 100 * math.expm1(mean), 100 * (math.exp(mean + t * se) - math.exp(mean - t * se)) / 2


def main():
    p = argparse.ArgumentParser(description="Compare the speed of two builds at a fixed number of nodes.")
    p.add_argument("--config", help="default: benchlab.ini in the current folder")
    p.add_argument("--new", required=True)
    p.add_argument("--base", required=True)
    p.add_argument("--nodes", type=int, default=1000000, help="nodes per position")
    p.add_argument("--runs", type=int, default=8, help="runs of each program")
    p.add_argument("--threads", type=int, default=1)
    p.add_argument("--hash", type=int, default=64)
    a = p.parse_args()
    if a.runs < 1 or a.nodes < 1 or a.threads < 1:
        raise ValueError("--runs, --nodes and --threads must be at least 1")
    total, used = load.sample(2)
    if total >= load.LIMIT:
        print("WARNING: other programs use %d %% of a core (%s)" % (total, load.describe(used)))
    args = benchlab_config.load(a.config, os.getcwd()).engine_args()
    positions = [fen for _, fen, _ in PERFT[:4]]
    engines = {}
    try:
        for side in ("new", "base"):
            engines[side] = e = Engine(os.path.abspath(getattr(a, side)), args)
            for name, value in (("Threads", a.threads), ("Hash", a.hash)):
                if name in e.options:
                    e.send("setoption name %s value %d" % (name, value))
                elif name == "Threads" and value > 1:
                    raise ValueError("--%s has no option Threads" % side)
        ratios, sums = [], {"new": 0.0, "base": 0.0}
        for i in range(a.runs):
            order = ("new", "base") if i % 2 == 0 else ("base", "new")
            nps = {side: speed(engines[side], a.nodes, positions) for side in order}
            ratios.append(nps["new"] / nps["base"])
            for side in order:
                sums[side] += nps[side]
            print("run %2d/%d: new %10.0f nps, base %10.0f nps" % (i + 1, a.runs, nps["new"], nps["base"]), flush=True)
    finally:
        for e in engines.values():
            e.close()
    mean, error = interval(ratios)
    jsonout.add(difference_percent=round(mean, 2), error_percent=None if error is None else round(error, 2),
                new_nps=round(sums["new"] / a.runs), base_nps=round(sums["base"] / a.runs))
    print("new is %+.2f %%%s compared with base (%.0f against %.0f nps)"
          % (mean, "" if error is None else " +/- %.2f" % error, sums["new"] / a.runs, sums["base"] / a.runs))
    if error is not None and abs(mean) <= error:
        print("The difference is within the noise.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError, Gone) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
