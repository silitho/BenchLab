"""What a Bayesian optimization (spsa/bayes.py) knows so far, from its state files."""

import json
import os
import random
import sys

import sources

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "spsa"))
import bayes  # noqa: E402

POINTS = 25


def arguments(command):
    """{option: value} of a command line that runs bayes.py, or None. Wrappers such as caffeinate,
    which only name the program in their arguments, do not count."""
    words = command.split()
    if not words or not os.path.basename(words[0]).lower().startswith("python") \
            or "bayes.py" not in [os.path.basename(w) for w in words[1:]]:
        return None
    found = {"--state": "bayes_state.json", "--iterations": "40", "--pairs": "16"}  # as in bayes.py
    for i, word in enumerate(words):
        name, sign, value = word.partition("=")
        if name in found and (sign or i + 1 < len(words)):
            found[name] = value if sign else words[i + 1]
    return found


def seconds(etime):
    """Seconds of the elapsed time of ps, [[days-]hours:]minutes:seconds."""
    parts = [int(x) for x in etime.replace("-", ":").split(":")]
    return sum(v * f for v, f in zip(reversed(parts), (1, 60, 3600, 86400)))


def read(path):
    """(params, observations) of a state file, or None if it is something else."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        params = [{k: p[k] for k in ("name", "min", "max", "start")} for p in data["params"]]
        number = float if data.get("go") else int
        observations = [([number(x) for x in v], float(s), int(n)) for v, s, n in data["observations"]]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not 1 <= len(params) <= 3 or not observations or any(p["max"] <= p["min"] for p in params) \
            or any(len(v) != len(params) or n < 1 for v, _, n in observations):
        return None
    return params, observations


def is_go(path):
    """Whether gotune.py wrote this state file."""
    try:
        with open(path, encoding="utf-8") as f:
            return bool(json.load(f).get("go"))
    except (OSError, ValueError, AttributeError):
        return False


def view(params, observations):
    """Best values, one cut through the estimated landscape per parameter and the course of the search."""
    scaled = [(bayes.unit(params, v), s, n) for v, s, n in observations]
    predict = bayes.model(scaled)
    best, _ = bayes.best_point(params, scaled, random.Random(1))
    cuts = []
    for i, p in enumerate(params):
        whole = not isinstance(p["min"], float)
        xs = sorted({(round if whole else lambda x: round(x, 6))(p["min"] + (p["max"] - p["min"]) * k / (POINTS - 1))
                     for k in range(POINTS)})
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
                self.cache[path] = (changed, data and {**view(*data), "go": is_go(path)})
            if self.cache[path][1]:
                out.append({"id": os.path.relpath(path, self.root), "changed": changed, **self.cache[path][1]})
        return sorted(out, key=lambda v: -v["changed"])[:3]

    def runs(self, processes):
        """Every optimization for the queue: the running ones from the output of
        "ps -o etime=,command=", the others from their state files."""
        out = {}
        for line in processes.splitlines():
            etime, _, command = line.strip().partition(" ")
            found = arguments(command.strip())
            if not found:
                continue
            path = found["--state"]
            if not os.path.isabs(path):  # ps does not tell the working directory
                same = [f for f in self.found if os.path.basename(f) == os.path.basename(path)]
                path = same[0] if len(same) == 1 else None
            try:
                total, pairs, elapsed = int(found["--iterations"]), int(found["--pairs"]), seconds(etime)
            except ValueError:
                continue
            data = read(path) if path else None  # not written before the first iteration ends
            observations = data[1] if data else []
            name = os.path.relpath(path, self.root) if path else found["--state"]
            out[name] = {"id": name, "folder": os.path.dirname(name), "running": True, "elapsed": elapsed,
                         "iteration": len(observations), "total": total,
                         "games": sum(n for _, _, n in observations), "total_games": total * pairs * 2}
        for path in self.found:
            name = os.path.relpath(path, self.root)
            data = None if name in out else read(path)
            if data:
                out[name] = {"id": name, "folder": os.path.dirname(name), "running": False,
                             "games": sum(n for _, _, n in data[1])}
        return list(out.values())
