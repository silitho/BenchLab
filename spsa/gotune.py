#!/usr/bin/env python3
"""Tuning of the search settings of the Go engine of SiGo (`sigo --set NAME=VALUE`), by SPSA or by
Bayesian optimization. The games are played by sigo-match; SiGo itself is not changed.

    python3 spsa/gotune.py spsa --match /path/to/sigo-match --engine "/path/to/sigo --playouts 500" \\
        --param c_puct,0.3,0.05,1.5,0.05 --param widen_initial,5,1,20,1 \\
        --iterations 500 --pairs 4 > go-spsa.log

    python3 spsa/gotune.py bayes --match /path/to/sigo-match --engine "/path/to/sigo --playouts 500" \\
        --param c_puct,0.05,1.5,0.3 --iterations 40 --state bayes_go.json

SPSA takes name,value,min,max,c_end[,r_end] per setting, Bayes name,min,max,start[,log] (at most
eight settings; with log the range is searched by factors). The state file is written after every iteration; the same command continues the run.
Redirect the output of spsa into a .log file in the test folder: the dashboard draws its curves from it.
Options after "--" go to sigo-match as they are.
"""
import argparse
import concurrent.futures
import json
import os
import random
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.dirname(HERE))
import bayes  # noqa: E402
import jsonout  # noqa: E402

HEADER = "sigo tuning"  # the first line of the output; the dashboard knows a Go tuning by it
INTEGERS = {"expand_visits", "max_nodes", "widen_initial", "threads", "batch", "cache"}


def text(value):
    """A value without exponent, as sigo reads it and the dashboard draws it."""
    if isinstance(value, int):
        return str(value)
    return ("%.6f" % value).rstrip("0").rstrip(".") or "0"


def typed(name, value):
    return int(round(float(value))) if name in INTEGERS else round(float(value), 6)


def command(engine, values):
    return " ".join([engine] + ["--set %s=%s" % (n, text(v)) for n, v in values.items()])


def play(args, new, base, pairs, seed):
    """(wins, draws, losses, faults, pairs) of the settings `new` against `base` in pairs of games from
    random openings. faults: games lost on time or by a failure of an engine. pairs: how many pairs
    (games 1 and 2, 3 and 4, ... with colours swapped) gave 0, 0.5, ... 2 points, None if they do not
    pair up."""
    with tempfile.TemporaryDirectory() as tmp:
        events = os.path.join(tmp, "events.ndjson")
        line = [args.match, "--new", command(args.engine, new), "--base", command(args.engine, base), "--no-sprt",
                "--games", str(2 * pairs), "--concurrency", str(args.concurrency), "--size", str(args.size),
                "--seed", str(seed), "--events", events]
        if args.komi is not None:
            line += ["--komi", str(args.komi)]
        if args.time:
            line += ["--time", args.time]
        done = subprocess.run(line + args.extra, capture_output=True, text=True)
        games = {}
        try:
            with open(events, encoding="utf-8") as f:
                for row in f:
                    if row.startswith('{"type":"game_end"'):
                        event = json.loads(row)
                        games[event["game"]] = event
        except OSError:
            pass
    if done.returncode or not games:
        said = (done.stderr or done.stdout).strip().splitlines()
        raise ValueError("sigo-match failed: " + (said[-1] if said else "no game was finished"))
    wins = draws = losses = faults = 0
    points = {}
    for number, g in games.items():
        faults += g["result"][-2:] in ("+T", "+F")
        if g["winner"] not in ("b", "w"):
            draws += 1
            points[number] = (0.5, g["black"] == "neu")
            continue
        points[number] = (float(g[("black" if g["winner"] == "b" else "white")] == "neu"), g["black"] == "neu")
        if g["black" if g["winner"] == "b" else "white"] == "neu":
            wins += 1
        else:
            losses += 1
    if faults == len(games):
        raise ValueError("every game was lost on time or by a failure; check the engine")
    couples = [(points[n][0], points[n + 1][0]) for n in points
               if n % 2 and n + 1 in points and points[n][1] != points[n + 1][1]]
    return wins, draws, losses, faults, bayes.pair_counts(couples) if 2 * len(couples) == len(games) else None


def save(path, state):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)
    os.replace(path + ".tmp", path)


def load(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def spsa_param(spec):
    parts = [x.strip() for x in spec.split(",")]
    if len(parts) not in (5, 6):
        raise ValueError("--param is name,value,min,max,c_end[,r_end], got " + spec)
    name = parts[0]
    value, low, high, c_end = (float(x) for x in parts[1:5])
    if not (low <= value <= high and low < high and c_end > 0):
        raise ValueError("%s: need min <= value <= max and c_end > 0" % name)
    return name, {"value": value, "min": low, "max": high, "c_end": c_end,
                  "r_end": float(parts[5]) if len(parts) == 6 else 0.002}


def spsa(args):
    path = args.state or "gotune_spsa.json"
    params = dict(spsa_param(p) for p in args.param)
    state = load(path) or {"go": True, "iteration": 0, "params": params}
    if set(state["params"]) != set(params):
        raise ValueError("the state file %s belongs to other settings" % path)
    params, total = state["params"], args.iterations
    stability = 0.1 * total
    rng = random.Random()
    print(HEADER, flush=True)
    while state["iteration"] < total:
        k = state["iteration"]
        plus, minus, steps = {}, {}, {}
        for name, p in params.items():
            c = p["c_end"] * total ** 0.101
            a = p["r_end"] * p["c_end"] ** 2 * (stability + total) ** 0.602
            c_k, a_k, d = c / (k + 1) ** 0.101, a / (stability + k + 1) ** 0.602, rng.choice((-1, 1))
            steps[name] = (c_k, a_k, d)
            plus[name] = typed(name, min(p["max"], max(p["min"], p["value"] + c_k * d)))
            minus[name] = typed(name, min(p["max"], max(p["min"], p["value"] - c_k * d)))
        wins, _, losses, faults, _ = play(args, plus, minus, args.pairs, k + 1)
        score = wins - losses
        for name, p in params.items():
            c_k, a_k, d = steps[name]
            p["value"] = min(p["max"], max(p["min"], p["value"] + a_k * score / (c_k * d)))
        state["iteration"] = k + 1
        save(path, state)
        print("iteration %d/%d: score %+d  %s" % (
            k + 1, total, score, " ".join("%s=%s" % (n, text(round(p["value"], 6))) for n, p in params.items())),
            flush=True)
        if faults:
            print("  games lost on time or by a failure: %d" % faults, flush=True)
    result = {n: typed(n, p["value"]) for n, p in params.items()}
    jsonout.add(values=result)
    print("\nResult (confirm it with an SPRT):\n" + " ".join("--set %s=%s" % (n, text(v)) for n, v in result.items()))


def bayes_param(spec):
    parts = [x.strip() for x in spec.split(",")]
    log = len(parts) == 5 and parts[4].lower() == "log"
    if log:
        parts = parts[:4]
    if len(parts) != 4:
        raise ValueError("--param is name,min,max,start[,log], got " + spec)
    name = parts[0]
    low, high, start = (typed(name, x) for x in parts[1:])
    if not (low < high and low <= start <= high):
        raise ValueError("%s: need min < max and the start value between them" % name)
    if log and low <= 0:
        raise ValueError("%s: a logarithmic range needs min > 0" % name)
    return dict({"name": name, "min": low, "max": high, "start": start}, **({"log": True} if log else {}))


def optimize(args):
    if len(args.param) > bayes.MAX_PARAMS:
        raise ValueError("at most %d --param; use spsa for more" % bayes.MAX_PARAMS)
    path = args.state or "bayes_go.json"
    params = [bayes_param(p) for p in args.param]
    state = load(path) or {"go": True, "params": params, "observations": []}
    if state["params"] != params:
        raise ValueError("the state file %s belongs to other settings" % path)
    observations = state["observations"]
    start = {p["name"]: p["start"] for p in params}

    while len(observations) < args.iterations:
        rng = random.Random(1 + len(observations))
        values = bayes.next_point(params, bayes.scaled(params, observations), rng)
        options = {p["name"]: v for p, v in zip(params, values)}
        wins, draws, losses, _, pairs = play(args, options, start, args.pairs, len(observations) + 1)
        games = wins + draws + losses
        observations.append([values, (wins + draws / 2) / games, games] + ([pairs] if pairs else []))
        save(path, state)
        best, (mean, deviation) = bayes.best_point(params, bayes.scaled(params, observations), rng)
        print("iteration %d/%d: %s scored %.1f %%; best so far %s (%.1f +/- %.1f %%)" % (
            len(observations), args.iterations, " ".join("%s=%s" % (n, text(v)) for n, v in options.items()),
            100 * observations[-1][1], " ".join("%s=%s" % (p["name"], text(v)) for p, v in zip(params, best)),
            100 * (0.5 + mean), 196 * deviation), flush=True)
    best, _ = bayes.best_point(params, bayes.scaled(params, observations), random.Random(1))
    result = {p["name"]: v for p, v in zip(params, best)}
    jsonout.add(values=result)
    print("\nResult (confirm it with an SPRT):\n" + " ".join("--set %s=%s" % (n, text(v)) for n, v in result.items()))


def main():
    ap = argparse.ArgumentParser(description="SPSA or Bayesian tuning of the settings of the Go engine of SiGo")
    ap.add_argument("method", choices=("spsa", "bayes"))
    ap.add_argument("--match", default="sigo-match", help="the sigo-match program")
    ap.add_argument("--engine", required=True, help="command of sigo, without the settings to tune")
    ap.add_argument("--param", action="append", required=True)
    ap.add_argument("--iterations", type=int, help="spsa 500, bayes 40")
    ap.add_argument("--pairs", type=int, help="game pairs per iteration: spsa 4, bayes 16")
    ap.add_argument("--concurrency", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--size", type=int, default=9)
    ap.add_argument("--komi", type=float)
    ap.add_argument("--time", help="time control of sigo-match: main,period,stones")
    ap.add_argument("--state", help="default: gotune_spsa.json or bayes_go.json")
    argv = sys.argv[1:]
    end = argv.index("--") if "--" in argv else len(argv)
    args = ap.parse_args(argv[:end])
    args.extra = argv[end + 1:]
    args.iterations = args.iterations or (500 if args.method == "spsa" else 40)
    args.pairs = args.pairs or (4 if args.method == "spsa" else 16)
    return (spsa if args.method == "spsa" else optimize)(args)


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError, KeyError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
