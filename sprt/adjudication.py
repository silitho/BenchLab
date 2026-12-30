"""Early ending of games: the rules for resignation and draw, and what other rules would have done.

replay() applies the rules of fastchess to the scores kept in the PGN of games that were played to
their end (sprt.py start --no-adjudication), so that one sees how many games a rule would have ended
and how often with another result than the one the game really had (ME-840)."""

import analysis
import sources

RESIGN = (3, 600)  # both engines agree for 3 moves that the score is beyond 6 pawns
DRAW = (40, 8, 10)  # from move 40, both engines within 0.10 pawns for 8 moves


def rule(text, fields, default):
    """A rule as tuple of whole numbers from "3,600"; None for "off"; `default` without a text."""
    if text is None:
        return default
    if text == "off":
        return None
    parts = text.split(",")
    if len(parts) != fields or not all(p.strip().isdigit() for p in parts):
        raise ValueError("give %d whole numbers separated by commas, or off: %s" % (fields, text))
    values = tuple(int(p) for p in parts)
    if min(values[:-1]) < 1:
        raise ValueError("move numbers must be at least 1: " + text)
    return values


def describe(resign, draw):
    return "resign %s, draw %s" % ("off" if not resign else "after %d move(s) beyond %g pawns" % (resign[0], resign[1] / 100),
                                   "off" if not draw else "from move %d, %d move(s) within %g pawns"
                                   % (draw[0], draw[1], draw[2] / 100))


def score(comments):
    """(centipawns, is mate) of the engine's comment, or None for a book move or without a score."""
    for comment in comments:
        m = analysis.EVAL.match(comment)
        if m and m.group(4) != "0":
            value = int(round(float(m.group(3)) * 100))
            return -value if m.group(1) == "-" else value, bool(m.group(2))
    return None


def plies_of(game):
    """[(score or None, halfmove clock and move number after the move)] of a game, or None if unreadable."""
    moves = sources.movetext(game["text"])
    positions = sources.replay(game)["plies"]
    if len(positions) != len(moves) + 1:
        return None
    result = []
    for (_, comments, _), after in zip(moves, positions[1:]):
        fields = after["fen"].split()
        result.append((score(comments), int(fields[4]), int(fields[5]), fields[1] == "b"))
    return result


def first_ending(plies, resign, draw, decided=False):
    """(number of half moves played, result) of the first rule that ends the game, or None.
    decided: the last move ended the game by the rules of chess, which come first."""
    resigning = drawing = 0
    for i, (found, halfmoves, number, white_moved) in enumerate(plies):
        if halfmoves == 0:
            drawing = 0
        if found is None:
            resigning = drawing = 0
            continue
        value, mate = found
        drawing = drawing + 1 if draw and not mate and abs(value) <= draw[2] else 0
        resigning = resigning + 1 if resign and (mate or abs(value) >= resign[1]) else 0
        if decided and i == len(plies) - 1:
            break
        if resign and resigning >= 2 * resign[0] and value < 0:
            return i + 1, "0-1" if white_moved else "1-0"
        if draw and drawing >= 2 * draw[1] and number - 1 >= draw[0]:
            return i + 1, "1/2-1/2"
    return None


def replay(games, resign, draw):
    """What the rules would have done with finished games."""
    out = {"games": 0, "skipped": 0, "ended": 0, "wrong": 0, "plies": 0, "saved": 0, "examples": []}
    for number, game in enumerate(games, 1):
        tags = game["tags"]
        result, how = tags.get("Result"), tags.get("Termination", "normal").lower()
        # A game ended early has no result of its own to compare with.
        plies = None if result not in analysis.POINTS or "adjudication" in how else plies_of(game)
        if not plies:
            out["skipped"] += 1
            continue
        out["games"] += 1
        out["plies"] += len(plies)
        found = first_ending(plies, resign, draw, decided=how == "normal")
        if found:
            out["ended"] += 1
            out["saved"] += len(plies) - found[0]
            if found[1] != result:
                out["wrong"] += 1
                out["examples"].append("game %d (%s - %s): %s after half move %d, played to the end %s"
                                       % (number, tags.get("White", "?"), tags.get("Black", "?"), found[1],
                                          found[0], result))
    return out
