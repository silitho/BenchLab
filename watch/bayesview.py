"""What a Bayesian optimization (spsa/bayes.py) knows so far, from its state files."""

import json
import os
import random
import sys

import sources

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "spsa"))
import bayes  # noqa: E402

POINTS = 25


def read(path):
    """(params, observations) of a state file, or None if it is something else."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        params = [{k: p[k] for k in ("name", "min", "max", "start")} for p in data["params"]]
        observations = [([int(x) for x in v], float(s), int(n)) for v, s, n in data["observations"]]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not 1 <= len(params) <= 3 or not observations or any(p["max"] <= p["min"] for p in params) \
            or any(len(v) != len(params) or n < 1 for v, _, n in observations):
        return None
    return params, observations


def view(params, observations):
    """Best values, one cut through the estimated landscape per parameter and the course of the search."""
    scaled = [(bayes.unit(params, v), s, n) for v, s, n in observations]
    predict = bayes.model(scaled)
    best, _ = bayes.best_point(params, scaled, random.Random(1))
    cuts = []
    for i, p in enumerate(params):
        xs = sorted({round(p["min"] + (p["max"] - p["min"]) * k / (POINTS - 1)) for k in range(POINTS)})
        line = []
        for x in xs:
            point = best[:i] + [x] + best[i + 1:]
            mean, deviation = predict(bayes.unit(params, point))
            line.append([x, round(100 * (0.5 + mean), 2), round(196 * deviation, 2)])
        means = [row[1] for row in line]
        cuts.append({"name": p["name"], "start": p["start"], "best": best[i], "line": line,
                     "effect": round(max(means) - min(means), 2),
                     "tried": [[v[i], round(100 * s, 1)] for v, s, _ in observations]})
    total = sum(c["effect"] for c in cuts)
    for c in cuts:
        c["share"] = round(100 * c["effect"] / total) if total else None
    course, top = [], 0.0
    for i, (_, score, _) in enumerate(observations, 1):
        top = max(top, 100 * score)
        course.append([i, round(100 * score, 1), round(top, 1)])
    return {"params": cuts, "course": course, "iterations": len(observations)}


class Views:
    """The state files below the test folder; the model is only computed again when a file changes."""

    def __init__(self, root):
        self.root, self.found, self.cache, self.scanned = root, [], {}, -60.0

    def scan(self):
        found = []

        def walk(folder, depth):
            try:
                entries = list(os.scandir(folder))
            except OSError:
                return
            for e in entries:
                if e.is_dir(follow_symlinks=False):
                    if depth and not e.name.startswith(".") and e.name not in sources.SKIP:
                        walk(e.path, depth - 1)
                elif e.name.endswith(".json") and "bayes" in e.name.lower():
                    found.append(e.path)
        walk(self.root, 3)
        self.found = found

    def state(self, now):
        if now - self.scanned > 60:
            self.scanned = now
            self.scan()
        out = []
        for path in self.found:
            try:
                changed = os.path.getmtime(path)
            except OSError:
                continue
            if self.cache.get(path, (None,))[0] != changed:
                data = read(path)
                self.cache[path] = (changed, data and view(*data))
            if self.cache[path][1]:
                out.append({"id": os.path.relpath(path, self.root), "changed": changed, **self.cache[path][1]})
        return sorted(out, key=lambda v: -v["changed"])[:3]
