#!/usr/bin/env python3
"""Collects positions for tuning an evaluation from played games.

    python3 tune/positions.py runs/*/games.pgn --out train.epd

Takes quiet positions from the games (not in check, the next move neither captures nor promotes,
no book moves, no mate scores), at most a few per game, and writes each position once with the
result of its game, as Texel tuners read it:

    <position> c9 "1-0";        (--format bracket: <position> [1.0])

Games lost on time, by a crash or by an illegal move are left out. No packages are needed.

Exit code: 0 = positions written, 2 = nothing to write."""

import argparse
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "watch"))
sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import chessmini  # noqa: E402
import jsonout  # noqa: E402
import sources  # noqa: E402

RESULTS = {"1-0": "1.0", "0-1": "0.0", "1/2-1/2": "0.5"}
USABLE = ("", "normal", "adjudication")


def quiet_positions(game, skip, limit):
    """FEN (four fields) of the quiet positions of one finished game."""
    plies = sources.replay(game)["plies"]
    scored = [i for i, p in enumerate(plies) if "depth" in p]
    start = max(skip, scored[0] if scored else 0)  # book moves carry no depth
    found = []
    for i in range(start, len(plies) - 1):
        now, after = plies[i], plies[i + 1]
        if "x" in after["san"] or "=" in after["san"] or "+" in (now.get("san") or ""):
            continue
        if "mate" in after or "mate" in now or abs(now.get("score", 0)) > limit:
            continue
        found.append(" ".join(now["fen"].split()[:4]))
    return found


def collect(paths, per_game=10, skip=8, limit=10.0, seed=1):
    """({position: result}, games used, games left out)."""
    rng, positions, used, left = random.Random(seed), {}, 0, 0
    for path in paths:
        if not os.path.isfile(path):
            raise ValueError("no file: " + path)
        pgn = sources.PgnFile(path)
        pgn.update()
        for game in pgn.games:
            tags = game["tags"]
            if tags.get("Result") not in RESULTS or tags.get("Termination", "").lower() not in USABLE:
                left += 1
                continue
            found = quiet_positions(game, skip, limit)
            used += 1
            for fen in rng.sample(found, min(per_game, len(found))):
                positions.setdefault(fen, tags["Result"])
    return positions, used, left


def main():
    p = argparse.ArgumentParser(description="Tuning positions from PGN files.")
    p.add_argument("pgn", nargs="+")
    p.add_argument("--out", required=True)
    p.add_argument("--per-game", type=int, default=10)
    p.add_argument("--skip", type=int, default=8, help="plies left out at the start of every game")
    p.add_argument("--max-score", type=float, default=10.0, help="leave out positions with a larger score (pawns)")
    p.add_argument("--format", choices=("c9", "bracket"), default="c9")
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    positions, used, left = collect(a.pgn, a.per_game, a.skip, a.max_score, a.seed)
    if not positions:
        raise ValueError("no positions found")
    with open(a.out, "w", encoding="utf-8") as f:
        for fen, result in positions.items():
            f.write('%s c9 "%s";\n' % (fen, result) if a.format == "c9" else "%s [%s]\n" % (fen, RESULTS[result]))
    print("%d positions from %d games written to %s (%d games left out)" % (len(positions), used, a.out, left))
    jsonout.add(positions=len(positions), games=used, left_out=left, file=a.out)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
