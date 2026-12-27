#!/usr/bin/env python3
"""How many games can this computer play at the same time without slowing the engine down?

    python3 bench/parallel.py --engine build/engine

Runs "<engine> bench" 1, 2, ... n times at the same time and compares the nodes per second of each
process with those of a single one. Games use one core each, so the largest n with a small loss is
a good value for --concurrency. Keep the computer quiet meanwhile.

Exit code: 0 = measured, 2 = the engine prints no speed."""

import argparse
import concurrent.futures as cf
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import benchlab_config  # noqa: E402
import jsonout  # noqa: E402

NPS = re.compile(r"^\s*(?:(?:NPS|Nodes/second)\s*:?\s*(\d+)|\d+ nodes (\d+) nps)", re.M | re.I)
NODES = re.compile(r"^\s*Nodes(?: searched)?\s*:\s*(\d+)", re.M | re.I)


def speed(path, args, command):
    """Nodes per second of one run: as printed, else node count divided by the running time."""
    start = time.monotonic()
    p = subprocess.run([path, *args, *command.split()], input="quit\n", capture_output=True, text=True,
                       errors="replace", timeout=900)
    seconds = time.monotonic() - start
    text = p.stdout + "\n" + p.stderr
    found = NPS.findall(text)
    if found:
        return float(found[-1][0] or found[-1][1])
    nodes = NODES.findall(text)
    return int(nodes[-1]) / seconds if nodes else None


def measure(path, args, command, n, rounds):
    """nps of every process in rounds runs of n processes at the same time."""
    values = []
    with cf.ThreadPoolExecutor(n) as pool:
        for _ in range(rounds):
            values += list(pool.map(lambda _: speed(path, args, command), range(n)))
    return None if None in values else values


def main():
    p = argparse.ArgumentParser(description="Find a good number of games at the same time.")
    p.add_argument("--config", help="default: benchlab.ini in the current folder")
    p.add_argument("--engine", required=True)
    p.add_argument("--command", default="bench", help="arguments that start the benchmark (default: bench)")
    p.add_argument("--max", type=int, default=os.cpu_count() or 2, help="most processes (default: cores)")
    p.add_argument("--rounds", type=int, default=1, help="runs per number of processes")
    p.add_argument("--loss", type=float, default=10, help="accepted loss of speed in percent")
    a = p.parse_args()
    args = benchlab_config.load(a.config, os.getcwd()).engine_args()
    path = os.path.abspath(a.engine)
    print("%9s %12s %12s %12s %8s" % ("processes", "mean nps", "lowest", "total", "loss"))
    single, best, rows = None, 1, []
    for n in range(1, max(1, a.max) + 1):
        values = measure(path, args, a.command, n, max(1, a.rounds))
        if values is None:
            raise ValueError("no speed found in the output of '%s %s'" % (a.engine, a.command))
        mean = sum(values) / len(values)
        single = single or mean
        loss = 100 * (1 - mean / single)
        print("%9d %12.0f %12.0f %12.0f %7.1f%%" % (n, mean, min(values), mean * n, loss), flush=True)
        rows.append({"processes": n, "mean_nps": round(mean), "loss": round(loss, 1)})
        if loss <= a.loss:
            best = n
    jsonout.add(concurrency=best, rows=rows)
    print("Use at most --concurrency %d (loss up to %g %%)." % (best, a.loss))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
