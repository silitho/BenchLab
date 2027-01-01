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
    """(params, observations) of a state file, or None if it is something else. An observation is
    (values, score, games) and, from 0.41.0, the game pairs by their points."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        number = float if data.get("go") else int
        params = []
        for p in data["params"]:
            if "choices" in p:
                params.append({"name": p["name"], "choices": [str(c) for c in p["choices"]], "start": str(p["start"])})
            else:
                params.append({k: p[k] for k in ("name", "min", "max", "start")})
                if p.get("log"):
                    params[-1]["log"] = True
        if not 1 <= len(params) <= bayes.MAX_PARAMS or not data["observations"]:
            return None
        if any(("choices" not in p and p["max"] <= p["min"]) or (p.get("log") and p["min"] <= 0) for p in params):
            return None
        observations = []
        for row in data["observations"]:
            values, score, games = row[:3]
            if len(values) != len(params) or int(games) < 1:
                return None
            values = [str(x) if "choices" in p else number(x) for p, x in zip(params, values)]
            pairs = [[int(n) for n in row[3]]] if len(row) > 3 else []
            observations.append((values, float(score), int(games), *pairs))
    except (OSError, ValueError, KeyError, TypeError, IndexError):
        return None
    return params, observations


def help_file(path):
    """The explanations of a run stand beside its state file: bayes_x.json has bayes_x.help.json."""
    return os.path.splitext(path)[0] + ".help.json"


def read_help(path):
    """{value name or "": {"de": text, "en": text}} of the help file, {} without a usable one (BAYES-6)."""
    try:
        with open(help_file(path), encoding="utf-8") as f:
            data = json.load(f)
        found = {name: {k: v[k] for k in ("de", "en") if isinstance(v.get(k), str) and v[k]}
                 for name, v in data.items() if isinstance(v, dict)}
    except (OSError, ValueError, AttributeError):
        return {}
    return {name: texts for name, texts in found.items() if texts}


def explained(shown, texts):
    """A view with the explanations of its help file."""
    if "" in texts:
        shown["help"] = texts[""]
    for cut in shown["params"]:
        if cut["name"] in texts:
            cut["help"] = texts[cut["name"]]
    return shown


def is_go(path):
    """Whether gotune.py wrote this state file."""
    try:
        with open(path, encoding="utf-8") as f:
            return bool(json.load(f).get("go"))
    except (OSError, ValueError, AttributeError):
        return False


def view(params, observations):
    """Best values, one cut through the estimated landscape per parameter and the course of the search.
    A row of a cut is [value, score in %, 95 % range]; for a choice the value is its position in
    "choices", also in the measured dots."""
    scaled = bayes.scaled(params, observations)
    predict = bayes.model(scaled)
    best, _ = bayes.best_point(params, scaled, random.Random(1))
    cuts = []
    for i, p in enumerate(params):
        choices = p.get("choices")
        if choices:
            xs = choices
        else:
            xs = sorted({bayes.value_at(p, k / (POINTS - 1)) for k in range(POINTS)})

        def position(value):
            return choices.index(value) if choices else value
        line = []
        for x in xs:
            point = best[:i] + [x] + best[i + 1:]
            mean, deviation = predict(bayes.unit(params, point))
            line.append([position(x), round(100 * (0.5 + mean), 2), round(196 * deviation, 2)])
        means = [row[1] for row in line]
        cut = {"name": p["name"], "start": p["start"], "best": best[i], "line": line,
               "effect": round(max(means) - min(means), 2),
               "tried": [[position(o[0][i]), round(100 * o[1], 1)] for o in observations
                         if not choices or o[0][i] in choices]}
        cut.update({k: p[k] for k in ("choices", "log") if k in p})
        cuts.append(cut)
    total = sum(c["effect"] for c in cuts)
    for c in cuts:
        c["share"] = round(100 * c["effect"] / total) if total else None
    course, top = [], 0.0
    for i, o in enumerate(observations, 1):
        top = max(top, 100 * o[1])
        course.append([i, round(100 * o[1], 1), round(top, 1)])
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
                elif e.name.endswith(".json") and not e.name.endswith(".help.json") and "bayes" in e.name.lower():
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
                # the help file is read each time: writing it must not compute the model again
                shown = dict(self.cache[path][1], params=[dict(c) for c in self.cache[path][1]["params"]])
                out.append({"id": os.path.relpath(path, self.root), "changed": changed,
                            **explained(shown, read_help(path))})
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
                         "games": sum(o[2] for o in observations), "total_games": total * pairs * 2}
        for path in self.found:
            name = os.path.relpath(path, self.root)
            data = None if name in out else read(path)
            if data:
                out[name] = {"id": name, "folder": os.path.dirname(name), "running": False,
                             "games": sum(o[2] for o in data[1])}
        return list(out.values())
