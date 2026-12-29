#!/usr/bin/env python3
"""Bayesian optimization of one to three settings of a UCI engine.

    python3 spsa/bayes.py --engine build/engine --param Margin,0,200,80 --iterations 40

SPSA (spsa.py) moves many constants a little; with only one to three of them it is better to model
the strength over the whole range. Each iteration plays game pairs of the engine with some values
against the same engine with the start values. A Gaussian process estimates the score everywhere,
and the next values are those with the highest upper confidence bound. The answer is the best
estimate, which should be confirmed with an SPRT.

The settings must be UCI options of the engine. --param is name,min,max[,start]; without a start the
option's default is used. The state file is written after every iteration and continues the run.
Needs python-chess, like spsa.py."""

import argparse
import concurrent.futures as cf
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import jsonout  # noqa: E402


def kernel(a, b, scale=0.25, variance=0.01):
    """Squared exponential on values mapped to 0..1; a score deviation of about 0.1 is expected."""
    return variance * math.exp(-sum((x - y) ** 2 for x, y in zip(a, b)) / (2 * scale * scale))


def cholesky(m):
    n = len(m)
    low = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = m[i][j] - sum(low[i][k] * low[j][k] for k in range(j))
            low[i][j] = math.sqrt(max(s, 1e-12)) if i == j else s / low[j][j]
    return low


def forward(low, b):
    x = []
    for i, row in enumerate(low):
        x.append((b[i] - sum(row[k] * x[k] for k in range(i))) / row[i])
    return x


def model(observations):
    """predict(point) -> (mean score - 0.5, standard deviation) from [(point, score, games)]."""
    xs = [o[0] for o in observations]
    # variance of a mean score of n games: about 0.15 / n for chess results
    matrix = [[kernel(a, b) + (0.15 / observations[i][2] if i == j else 0.0) for j, b in enumerate(xs)]
              for i, a in enumerate(xs)]
    low = cholesky(matrix)
    y = forward(low, [o[1] - 0.5 for o in observations])

    def predict(point):
        v = forward(low, [kernel(point, x) for x in xs])
        mean = sum(a * b for a, b in zip(v, y))
        return mean, math.sqrt(max(kernel(point, point) - sum(a * a for a in v), 0.0))
    return predict


def candidates(params, rng, limit=1500):
    """Integer points of the box, all of them if there are few. A setting with a fraction (min, max or
    start is a float, as in gotune.py) is drawn anywhere in its range."""
    if any(isinstance(p[k], float) for p in params for k in ("min", "max", "start")):
        return [[round(rng.uniform(p["min"], p["max"]), 6) if isinstance(p["min"], float)
                 else rng.randint(p["min"], p["max"]) for p in params] for _ in range(limit)]
    sizes = [p["max"] - p["min"] + 1 for p in params]
    if math.prod(sizes) <= limit:
        points = [[]]
        for p in params:
            points = [x + [v] for x in points for v in range(p["min"], p["max"] + 1)]
        return points
    return [[rng.randint(p["min"], p["max"]) for p in params] for _ in range(limit)]


def unit(params, values):
    return [(v - p["min"]) / (p["max"] - p["min"]) for p, v in zip(params, values)]


def next_point(params, observations, rng, beta=1.5):
    points = candidates(params, rng)
    if not observations:
        return rng.choice(points)
    predict = model(observations)

    def bound(values):
        mean, deviation = predict(unit(params, values))
        return mean + beta * deviation
    return max(points, key=bound)


def best_point(params, observations, rng):
    predict = model(observations)
    points = candidates(params, rng) + [[p["start"] for p in params]]
    values = max(points, key=lambda v: predict(unit(params, v))[0])
    return values, predict(unit(params, values))


def parse_param(text, defaults):
    parts = [x.strip() for x in text.split(",")]
    if len(parts) not in (3, 4) or parts[0] not in defaults:
        raise ValueError("--param is name,min,max[,start] with an option of the engine, got " + text)
    name, lo, hi = parts[0], int(parts[1]), int(parts[2])
    start = int(parts[3]) if len(parts) == 4 else int(defaults[name])
    if not lo < hi or not lo <= start <= hi:
        raise ValueError("%s: need min < max and the start value between them" % name)
    return {"name": name, "min": lo, "max": hi, "start": start}


def main():
    ap = argparse.ArgumentParser(description="Bayesian optimization of one to three engine settings")
    ap.add_argument("--engine", required=True)
    ap.add_argument("--param", action="append", required=True, help="name,min,max[,start]; up to three")
    ap.add_argument("--iterations", type=int, default=40)
    ap.add_argument("--pairs", type=int, default=16, help="game pairs per iteration")
    ap.add_argument("--tc", default="5+0.05", help="base+increment in seconds")
    ap.add_argument("--concurrency", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--hash", type=int, default=16)
    ap.add_argument("--openings")
    ap.add_argument("--state", default="bayes_state.json")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    if len(args.param) > 3:
        ap.error("at most three --param; use spsa.py for more")
    import spsa  # needs python-chess

    base, inc = (float(x) for x in args.tc.split("+")) if "+" in args.tc else (float(args.tc), 0.0)
    openings = spsa.read_openings(args.openings or spsa.OPENINGS)
    probe = spsa.chess.engine.SimpleEngine.popen_uci(args.engine)
    defaults = {name: option.default for name, option in probe.options.items() if option.type == "spin"}
    probe.quit()
    params = [parse_param(t, defaults) for t in args.param]
    if os.path.exists(args.state):
        with open(args.state) as f:
            state = json.load(f)
        if state["params"] != params:
            raise ValueError("the state file %s belongs to other settings" % args.state)
    else:
        state = {"params": params, "observations": []}
    observations = state["observations"]
    start = {p["name"]: p["start"] for p in params}

    while len(observations) < args.iterations:
        rng = random.Random(args.seed * 100003 + len(observations))
        values = next_point(params, [(unit(params, v), s, n) for v, s, n in observations], rng)
        options = {p["name"]: v for p, v in zip(params, values)}
        jobs, score, faults = [], 0.0, 0
        with cf.ThreadPoolExecutor(args.concurrency) as pool:
            for _ in range(args.pairs):
                opening = rng.choice(openings)
                for tuned_is_white, white, black in ((True, options, start), (False, start, options)):
                    jobs.append((tuned_is_white, pool.submit(spsa.play_game, args.engine, white, black, opening,
                                                             base, inc, args.hash)))
            for tuned_is_white, job in jobs:
                result, fault = job.result()
                score += result if tuned_is_white else 1 - result
                faults += fault is not None
        if faults == len(jobs):
            raise ValueError("every game of this iteration was lost on time, by a crash or an illegal move")
        observations.append([values, score / len(jobs), len(jobs)])
        with open(args.state + ".tmp", "w") as f:
            json.dump(state, f, indent=1)
        os.replace(args.state + ".tmp", args.state)
        best, (mean, deviation) = best_point(params, [(unit(params, v), s, n) for v, s, n in observations], rng)
        print("iteration %d/%d: %s scored %.1f %%; best so far %s (%.1f +/- %.1f %%)%s" % (
            len(observations), args.iterations, " ".join("%s=%d" % kv for kv in options.items()),
            100 * score / len(jobs), " ".join("%s=%d" % (p["name"], v) for p, v in zip(params, best)),
            100 * (0.5 + mean), 196 * deviation, "; %d games lost by faults" % faults if faults else ""), flush=True)

    best, _ = best_point(params, [(unit(params, v), s, n) for v, s, n in observations], random.Random(args.seed))
    jsonout.add(values={p["name"]: v for p, v in zip(params, best)})
    print("\nResult (confirm it with an SPRT):")
    for p, v in zip(params, best):
        print("setoption name %s value %d" % (p["name"], v))


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError, KeyError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
