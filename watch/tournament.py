"""Standings and crosstable of a tournament. Knows nothing of the game: players and results are enough,
so that other games than chess can be shown on the same page."""

POINTS = {"1-0": (1.0, 0.0), "0-1": (0.0, 1.0), "1/2-1/2": (0.5, 0.5)}


def table(games, players=(), seed=None, by_score=False):
    """games: [(first mover, second mover, "1-0" | "0-1" | "1/2-1/2")] in the order they ended.
    players: who takes part, also without a finished game. seed: the engine under test of a gauntlet,
    or a list of seeded engines.

    Returns {"players": [standing, best first], "cells": [[{"points", "games": [[points, colour]]}
    or None]]}, rows and columns in the order of the players. Colour "w" moved first, "b" second.
    Order: points, then Sonneborn-Berger, wins, name. In a gauntlet, where the others do not meet and
    play fewer games, the seed comes first and the rest follow by their score. by_score orders by score,
    then points and name, as sigo-match does. "first" and "second" are [points, games] by colour."""
    met = {name: {} for name in players}
    for first, second, result in games:
        if result not in POINTS or first == second:
            continue
        a, b = POINTS[result]
        met.setdefault(first, {}).setdefault(second, []).append([a, "w"])
        met.setdefault(second, {}).setdefault(first, []).append([b, "b"])
    rows = {}
    for name, against in met.items():
        results = [points for played in against.values() for points, _ in played]
        total = sum(results)
        rows[name] = {"id": name, "games": len(results), "points": total, "wins": results.count(1.0),
                      "draws": results.count(0.5), "losses": results.count(0.0),
                      "score": round(100 * total / len(results), 1) if results else None}
        for colour, word in (("w", "first"), ("b", "second")):
            part = [points for played in against.values() for points, c in played if c == colour]
            rows[name][word] = [sum(part), len(part)]
    for name, row in rows.items():
        # Each opponent's points, times what was scored against that opponent.
        row["sb"] = sum(sum(p for p, _ in played) * rows[other]["points"] for other, played in met[name].items())
    seeds = [seed] if isinstance(seed, str) else list(seed or ())
    if any(s in rows for s in seeds):
        key = lambda r: (r["id"] not in seeds, -(r["score"] if r["score"] is not None else -1), -r["points"], r["id"])
    elif by_score:
        key = lambda r: (-(r["score"] if r["score"] is not None else -1), -r["points"], r["id"])
    else:
        key = lambda r: (-r["points"], -r["sb"], -r["wins"], r["id"])
    ranked = sorted(rows.values(), key=key)
    order = [r["id"] for r in ranked]
    cells = [[{"points": sum(p for p, _ in met[a][b]), "games": met[a][b]} if b in met[a] else None
              for b in order] for a in order]
    return {"players": ranked, "cells": cells}
