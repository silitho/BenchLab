#!/usr/bin/env python3
"""Bayesian optimization of a few settings of a UCI engine.

    python3 spsa/bayes.py --engine build/engine --param Margin,0,200,80 --iterations 40

SPSA (spsa.py) moves many constants a little; with only a few of them (at most eight, best one to
three) it is better to model the strength over the whole range. Each iteration plays game pairs of the
engine with some values against the same engine with the start values. A Gaussian process estimates
the score everywhere, and the next values are those with the highest upper confidence bound. The
answer is the best estimate, which should be confirmed with an SPRT.

The settings must be UCI options of the engine. --param is name,min,max[,start] for a number, with
",log" at the end for a range in which factors matter rather than differences (16 to 4096), or
name,a|b|c[,start] for a choice, also of a check (true|false) or combo option. Without a start the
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


MAX_PARAMS = 8
PAIR_VARIANCE = 0.075  # expected variance of the mean score of one game pair
PRIOR_PAIRS = 4  # weight of that expectation against the measured pairs of an iteration


def kernel(a, b, variance=0.01):
    """Squared exponential on values mapped to 0..1; a score deviation of about 0.1 is expected.
    Two different choices are as far apart as half a numeric range. With more than three settings
    the length grows, because points of a larger box lie farther from each other."""
    scale = 0.25 * max(1.0, math.sqrt(len(a) / 3))
    distance = sum((0.25 if x != y else 0.0) if isinstance(x, str) else (x - y) ** 2 for x, y in zip(a, b))
    return variance * math.exp(-distance / (2 * scale * scale))


def noise(observation):
    """Variance of the mean score of one iteration. observation: (point, score, games) and, if known,
    how many game pairs gave 0, 0.5, 1, 1.5 and 2 points. The two games of a pair start from the same
    opening with colours swapped, so the pairs, not the single games, are the independent measurements.
    Without pairs (state files before 0.41.0) every game counts for itself."""
    pairs = observation[3] if len(observation) > 3 else None
    count = sum(pairs) if pairs else 0
    if not count:
        return 0.15 / observation[2]
    mean = sum(n * k / 4 for k, n in enumerate(pairs)) / count
    squares = sum(n * (k / 4 - mean) ** 2 for k, n in enumerate(pairs))
    return (squares + PRIOR_PAIRS * PAIR_VARIANCE) / (count - 1 + PRIOR_PAIRS) / count


def pair_counts(results):
    """[pairs with 0, 0.5, 1, 1.5, 2 points] from the (first game, second game) points of each pair."""
    counts = [0] * 5
    for first, second in results:
        counts[int(round(2 * (first + second)))] += 1
    return counts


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
    """predict(point) -> (mean score - 0.5, standard deviation) from [(point, score, games[, pairs])]."""
    xs = [o[0] for o in observations]
    matrix = [[kernel(a, b) + (noise(observations[i]) if i == j else 0.0) for j, b in enumerate(xs)]
              for i, a in enumerate(xs)]
    low = cholesky(matrix)
    y = forward(low, [o[1] - 0.5 for o in observations])

    def predict(point):
        v = forward(low, [kernel(point, x) for x in xs])
        mean = sum(a * b for a, b in zip(v, y))
        return mean, math.sqrt(max(kernel(point, point) - sum(a * a for a in v), 0.0))
    return predict


def place(p, value):
    """A value of a numeric setting on 0..1."""
    low, high = p["min"], p["max"]
    if p.get("log"):
        return math.log(value / low) / math.log(high / low)
    return (value - low) / (high - low)


def value_at(p, u):
    """The value of a numeric setting at 0..1; whole if the setting is whole."""
    low, high = p["min"], p["max"]
    value = low * (high / low) ** u if p.get("log") else low + (high - low) * u
    value = min(high, max(low, value))
    return round(value, 6) if isinstance(low, float) else int(round(value))


def unit(params, values):
    """The point the model sees: numbers on 0..1, choices as they are."""
    return [v if "choices" in p else place(p, v) for p, v in zip(params, values)]


def scaled(params, observations):
    """Observations of a state file [values, score, games[, pairs]] as the model takes them."""
    return [(unit(params, o[0]), *o[1:]) for o in observations]


def draw(p, rng):
    if "choices" in p:
        return rng.choice(p["choices"])
    if p.get("log"):
        return value_at(p, rng.random())
    if isinstance(p["min"], float):
        return round(rng.uniform(p["min"], p["max"]), 6)
    return rng.randint(p["min"], p["max"])


def nearby(p, value, rng):
    if "choices" in p:
        return value if rng.random() < 0.8 else rng.choice(p["choices"])
    return value_at(p, min(1.0, max(0.0, place(p, value) + rng.gauss(0, 0.08))))


def candidates(params, rng, limit=1500):
    """Points of the box, all of them if there are few. A setting with a fraction (min, max or start is
    a float, as in gotune.py) is drawn anywhere in its range."""
    fraction = any(isinstance(p.get(k), float) for p in params for k in ("min", "max", "start"))
    if not fraction:
        sizes = [len(p["choices"]) if "choices" in p else p["max"] - p["min"] + 1 for p in params]
        if math.prod(sizes) <= limit:
            points = [[]]
            for p in params:
                values = p["choices"] if "choices" in p else range(p["min"], p["max"] + 1)
                points = [x + [v] for x in points for v in values]
            return points
    return [[draw(p, rng) for p in params] for _ in range(limit)]


def around(params, observations, predict, rng, centres=5, each=100):
    """Points close to the most promising measured ones. With more than three settings random points
    alone rarely come near the best region."""
    if len(params) <= 3:
        return []
    best = sorted(observations, key=lambda o: predict(o[0])[0], reverse=True)[:centres]
    out = []
    for o in best:
        values = [x if "choices" in p else value_at(p, x) for p, x in zip(params, o[0])]
        out += [[nearby(p, v, rng) for p, v in zip(params, values)] for _ in range(each)]
    return out


def next_point(params, observations, rng, beta=1.5):
    points = candidates(params, rng)
    if not observations:
        return rng.choice(points)
    predict = model(observations)

    def bound(values):
        mean, deviation = predict(unit(params, values))
        return mean + beta * deviation
    return max(points + around(params, observations, predict, rng), key=bound)


def best_point(params, observations, rng):
    predict = model(observations)
    points = candidates(params, rng) + [[p["start"] for p in params]]
    points += around(params, observations, predict, rng)
    values = max(points, key=lambda v: predict(unit(params, v))[0])
    return values, predict(unit(params, values))


def show(value):
    """A value without exponent."""
    if isinstance(value, float):
        return ("%.6f" % value).rstrip("0").rstrip(".") or "0"
    return str(value)


def parse_param(text, defaults, allowed=None):
    """name,min,max[,start][,log] or name,a|b|c[,start]. defaults: option -> default value of the
    engine; allowed: option -> the values it takes, for check and combo options."""
    parts = [x.strip() for x in text.split(",")]
    log = len(parts) > 3 and parts[-1].lower() == "log"
    if log:
        parts = parts[:-1]
    name = parts[0]
    usage = "--param is name,min,max[,start][,log] or name,a|b|c[,start] with an option of the engine, got " + text
    if len(parts) < 2 or name not in defaults:
        raise ValueError(usage)
    fixed = (allowed or {}).get(name)
    if "|" in parts[1]:
        choices = [x.strip() for x in parts[1].split("|")]
        if len(parts) > 3 or log:
            raise ValueError(usage)
        default = defaults[name]
        start = parts[2] if len(parts) == 3 else str(default).lower() if isinstance(default, bool) else str(default)
        if "" in choices or len(set(choices)) != len(choices) or len(choices) < 2:
            raise ValueError("%s: need at least two different choices" % name)
        if fixed and not set(choices) <= set(fixed):
            raise ValueError("%s: the engine only takes %s" % (name, ", ".join(fixed)))
        if fixed is None:  # a number option of the engine
            for x in choices:
                int(x)
        if start not in choices:
            raise ValueError("%s: the start value %s is not among the choices" % (name, start))
        return {"name": name, "choices": choices, "start": start}
    if fixed:
        raise ValueError("%s takes the values %s; write them as %s,%s" % (name, ", ".join(fixed), name, "|".join(fixed)))
    if len(parts) not in (3, 4):
        raise ValueError(usage)
    lo, hi = int(parts[1]), int(parts[2])
    start = int(parts[3]) if len(parts) == 4 else int(defaults[name])
    if not lo < hi or not lo <= start <= hi:
        raise ValueError("%s: need min < max and the start value between them" % name)
    if log and lo <= 0:
        raise ValueError("%s: a logarithmic range needs min > 0" % name)
    return dict({"name": name, "min": lo, "max": hi, "start": start}, **({"log": True} if log else {}))


def main():
    ap = argparse.ArgumentParser(description="Bayesian optimization of a few engine settings")
    ap.add_argument("--engine", required=True)
    ap.add_argument("--param", action="append", required=True, help="name,min,max[,start][,log] or name,a|b|c[,start]; up to eight")
    ap.add_argument("--iterations", type=int, default=40)
    ap.add_argument("--pairs", type=int, default=16, help="game pairs per iteration")
    ap.add_argument("--tc", default="5+0.05", help="base+increment in seconds")
    ap.add_argument("--concurrency", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--hash", type=int, default=16)
    ap.add_argument("--openings")
    ap.add_argument("--state", default="bayes_state.json")
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()
    if len(args.param) > MAX_PARAMS:
        ap.error("at most %d --param; use spsa.py for more" % MAX_PARAMS)
    import spsa  # needs python-chess

    base, inc = (float(x) for x in args.tc.split("+")) if "+" in args.tc else (float(args.tc), 0.0)
    openings = spsa.read_openings(args.openings or spsa.OPENINGS)
    probe = spsa.chess.engine.SimpleEngine.popen_uci(args.engine)
    defaults = {name: option.default for name, option in probe.options.items()
                if option.type in ("spin", "check", "combo") and not option.is_managed()}  # not Ponder etc.
    allowed = {name: ["false", "true"] if option.type == "check" else list(option.var)
               for name, option in probe.options.items() if name in defaults and option.type != "spin"}
    probe.quit()
    params = [parse_param(t, defaults, allowed) for t in args.param]
    if len({p["name"] for p in params}) != len(params):
        ap.error("the same --param twice")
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
        values = next_point(params, scaled(params, observations), rng)
        options = {p["name"]: v for p, v in zip(params, values)}
        jobs, score, faults = [], 0.0, 0
        with cf.ThreadPoolExecutor(args.concurrency) as pool:
            for _ in range(args.pairs):
                opening = rng.choice(openings)
                for tuned_is_white, white, black in ((True, options, start), (False, start, options)):
                    jobs.append((tuned_is_white, pool.submit(spsa.play_game, args.engine, white, black, opening,
                                                             base, inc, args.hash)))
            points = []
            for tuned_is_white, job in jobs:
                result, fault = job.result()
                points.append(result if tuned_is_white else 1 - result)
                score += points[-1]
                faults += fault is not None
        if faults == len(jobs):
            raise ValueError("every game of this iteration was lost on time, by a crash or an illegal move")
        observations.append([values, score / len(jobs), len(jobs), pair_counts(zip(points[::2], points[1::2]))])
        with open(args.state + ".tmp", "w") as f:
            json.dump(state, f, indent=1)
        os.replace(args.state + ".tmp", args.state)
        best, (mean, deviation) = best_point(params, scaled(params, observations), rng)
        print("iteration %d/%d: %s scored %.1f %%; best so far %s (%.1f +/- %.1f %%)%s" % (
            len(observations), args.iterations, " ".join("%s=%s" % (n, show(v)) for n, v in options.items()),
            100 * score / len(jobs), " ".join("%s=%s" % (p["name"], show(v)) for p, v in zip(params, best)),
            100 * (0.5 + mean), 196 * deviation, "; %d games lost by faults" % faults if faults else ""), flush=True)

    best, _ = best_point(params, scaled(params, observations), random.Random(args.seed))
    jsonout.add(values={p["name"]: v for p, v in zip(params, best)})
    print("\nResult (confirm it with an SPRT):")
    for p, v in zip(params, best):
        print("setoption name %s value %s" % (p["name"], show(v)))


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError, KeyError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
