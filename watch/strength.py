"""The current rating of the engine under test, from its latest match against opponents of known rating."""

import math
import re

MINIMUM = 40  # games against rated opponents; a short try-out must not replace a real measurement


def estimate(rows):
    """(rating, 95 % error) from [(opponent's rating, wins, draws, losses)], or None if every point
    went one way. The rating is the one whose expected score equals the points scored."""
    games = sum(w + d + l for _, w, d, l in rows)
    points = sum(w + d / 2 for _, w, d, _ in rows)
    if not 0 < points < games:
        return None
    share = lambda rating, other: 1 / (1 + 10 ** ((other - rating) / 400))
    low, high = -2000.0, 8000.0
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (mid, high) if sum((w + d + l) * share(mid, other) for other, w, d, l in rows) < points else (low, mid)
    slope = sum((w + d + l) * share(low, o) * (1 - share(low, o)) for o, w, d, l in rows) * math.log(10) / 400
    variance = 0.0
    for _, w, d, l in rows:
        n = w + d + l
        if n:
            variance += max(0.0, w + d / 4 - (w + d / 2) ** 2 / n)
    return round(low), round(1.959964 * math.sqrt(variance) / slope)


# options that hold the engine under test back on purpose: such a match says nothing about its strength
THROTTLED = re.compile(r"UCI_LimitStrength=true|NpsLimit=[1-9]|EvalBlur=[1-9]|Skill Level=(?!20\b)\d", re.IGNORECASE)


def current(matches, reference):
    """The figures of the newest match that has at least MINIMUM games against rated opponents.

    matches: [{"version", "date", "tc", "versus": [[opponent, wins, draws, losses]],
    "levels": {opponent: rating}}]; reference: {opponent name in lower case: rating}. A rating of the
    match itself (sprt.py --levels) goes before the one of benchlab.ini. None without such a match."""
    for match in sorted(matches, key=lambda m: m["date"], reverse=True):
        if THROTTLED.search(match.get("version") or ""):
            continue
        rows = []
        for name, wins, draws, losses in match["versus"]:
            rating = match["levels"].get(name, reference.get(name.lower()))
            if rating is not None and wins + draws + losses:
                rows.append((name, rating, wins, draws, losses))
        games = sum(w + d + l for _, _, w, d, l in rows)
        found = games >= MINIMUM and estimate([r[1:] for r in rows])
        if found:
            return {"version": match["version"], "elo": found[0], "error": found[1], "games": games,
                    "date": match["date"], "tc": match["tc"],
                    "opponents": [{"name": n, "rating": r, "games": w + d + l} for n, r, w, d, l in rows]}
    return None
