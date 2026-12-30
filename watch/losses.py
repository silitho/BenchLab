"""When and where the Lichess bot loses, from the games it saved (ME-823).

    python3 watch/losses.py games.pgn --account NAME [--epd positions.epd]

The turning point of a lost game is the first own move from which on the bot's own score stays at or
below -LOST pawns. The position to look at is the one before the own move before that: there the score
was still better. This is where the score fell, not proof that this move was the mistake."""

import argparse
import sys

import chessmini
import sources
from i18n import Msg

LOST = 1.5  # pawns, from the bot's view
ENDGAME = 6  # knights, bishops, rooks and queens of both sides
OPENING = 15  # last move number that still counts as the opening
CLOCKS = ((10, Msg("unter 10 s")), (30, Msg("10 bis 30 s")), (60, Msg("30 bis 60 s")), (None, Msg("über 60 s")))
PHASES = (Msg("Eröffnung"), Msg("Mittelspiel"), Msg("Endspiel"))


def bucket(clock):
    return next(i for i, (limit, _) in enumerate(CLOCKS) if limit is None or clock < limit)


def phase(fen):
    placement, move = fen.split()[0], int(fen.split()[5])
    if sum(c in "nbrqNBRQ" for c in placement) <= ENDGAME:
        return 2
    return 0 if move <= OPENING else 1


def own_value(ply, white):
    """The bot's score after its search for this move, in pawns from its view, or None."""
    if "mate" in ply:
        value = 100.0 if ply["mate"] > 0 else -100.0
    elif "score" in ply:
        value = ply["score"]
    else:
        return None
    return value if white else -value


def colour(tags, account):
    for name, white in (("White", True), ("Black", False)):
        if tags.get(name, "").lower() == account:
            return white
    return None


def turning(plies, white):
    """(index of the own move to look at, early): the move before the score stayed lost. early says
    that it was already lost at the first move with a score. None if the score never showed it."""
    scored = [(i, own_value(p, white)) for i, p in enumerate(plies) if i and own_value(p, white) is not None]
    first = len(scored)
    while first and scored[first - 1][1] <= -LOST:
        first -= 1
    if first == len(scored):
        return None
    return scored[max(first - 1, 0)][0], first == 0


def clocks_of_all(games, account):
    """How many of the bot's moves were made with how much time left, over all its games."""
    counts = [0] * len(CLOCKS)
    for game in games:
        white = colour(game["tags"], account)
        if white is None:
            continue
        side = game["tags"].get("FEN", "x w").split()[1] == "w"
        for _, comments, _ in sources.movetext(game["text"]):
            if side == white:
                for c in comments:
                    m = sources.CLOCK_TAG.search(c)
                    if m:
                        counts[bucket(sources.seconds(m.group(1)))] += 1
            side = not side
    return counts


def report(games, account):
    """The figures of the lost games of `account`, or None without finished games of it."""
    account = account.lower()
    total, lost, rows, openings = 0, 0, [], {}
    phases, clocks, sudden, early = [0] * len(PHASES), [0] * len(CLOCKS), 0, 0
    for n, game in enumerate(games):
        tags = game["tags"]
        white = colour(tags, account)
        result = tags.get("Result")
        if white is None or result not in ("1-0", "0-1", "1/2-1/2"):
            continue
        total += 1
        loss = result == ("0-1" if white else "1-0")
        family = tags.get("Opening", "?").split(":")[0]
        opening = openings.setdefault(family, [0, 0, 0.0])
        opening[0] += 1
        opening[1] += loss
        opening[2] += 0.5 if result == "1/2-1/2" else 0.0 if loss else 1.0
        if not loss:
            continue
        lost += 1
        row = {"n": n, "opponent": tags.get("White" if not white else "Black", "?"), "date": tags.get("Date", ""),
               "tc": tags.get("TimeControl", ""), "opening": tags.get("Opening", ""),
               "termination": tags.get("Termination", "")}
        rows.append(row)
        plies = sources.replay(game)["plies"]
        found = turning(plies, white)
        if not found:
            sudden += 1
            continue
        i, was_early = found
        early += was_early
        before, ply = plies[i - 1]["fen"], plies[i]
        stage = phase(before)
        phases[stage] += 1
        value = own_value(ply, white)
        row.update(ply=i, move=int(before.split()[5]), san=ply["san"], fen=before, phase=PHASES[stage],
                   eval=None if abs(value) == 100 else value, early=was_early, clock=ply.get("clock"))
        if ply.get("clock") is not None:
            clocks[bucket(ply["clock"])] += 1
    if not total:
        return None
    every = clocks_of_all(games, account)
    timed, moves = sum(clocks), sum(every)
    return {"games": total, "losses": lost, "turned": sum(phases), "sudden": sudden, "early": early,
            "lost_from": LOST,
            "phases": [[PHASES[i], k] for i, k in enumerate(phases)],
            "clocks": [[CLOCKS[i][1], k, round(100 * k / timed) if timed else None,
                        round(100 * every[i] / moves) if moves else None] for i, k in enumerate(clocks)],
            "openings": [[name, g, l, round(100 * p / g)] for name, (g, l, p) in
                         sorted(openings.items(), key=lambda x: (-x[1][1], x[1][2] / x[1][0], x[0])) if l][:12],
            "rows": rows[::-1]}


def epd(data):
    """The positions to look at as EPD; sm is the move the bot played, not a solution."""
    out = []
    for row in data["rows"] if data else []:
        if "fen" not in row:
            continue
        fields = row["fen"].split()
        clean = row["opponent"].replace('"', "").replace(";", "")
        out.append('%s sm %s; hmvc %s; fmvn %s; id "%s %s %d";\n'
                   % (" ".join(fields[:4]), row["san"], fields[4], fields[5], clean, row["date"], row["n"] + 1))
    return "".join(out)


def main():
    p = argparse.ArgumentParser(description="When and where the Lichess bot loses.")
    p.add_argument("pgn", help="the games saved by lichess-bot")
    p.add_argument("--account", required=True, help="name of the bot")
    p.add_argument("--epd", help="write the positions of the turning points to this file")
    a = p.parse_args()
    source = sources.PgnFile(a.pgn)
    source.update()
    data = report(source.games, a.account)
    if not data:
        print("No finished games of %s in %s." % (a.account, a.pgn), file=sys.stderr)
        return 2
    print("%(games)d games, %(losses)d lost; turning point found in %(turned)d (%(early)d already at the "
          "first score), %(sudden)d without warning in the score" % data)
    for title, rows in (("Phase", data["phases"]), ("Time left at the turning point", data["clocks"]),
                        ("Openings (games, lost, score %)", data["openings"])):
        print("\n" + title)
        for row in rows:
            print("  " + "  ".join(str(x.english() if isinstance(x, Msg) else x) for x in row))
    if a.epd:
        with open(a.epd, "w", encoding="utf-8") as f:
            f.write(epd(data))
        print("\nPositions written to " + a.epd)
    return 0


if __name__ == "__main__":
    sys.exit(main())
