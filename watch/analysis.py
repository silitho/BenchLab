"""Figures computed from finished games. Only what the files hold; nothing is estimated beyond the rate."""

import math
import re
import time

from i18n import Msg, Dec

POINTS = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}
LENGTHS = ((0, 30), (31, 50), (51, 70), (71, 90), (91, 120), (121, None))


# Last comment of a game as fastchess writes it -> how the game ended
ENDS = ((Msg("Matt"), ("mates",)), (Msg("Stellungswiederholung"), ("repetition",)),
        (Msg("50-Züge-Regel"), ("fifty",)), (Msg("zu wenig Material"), ("insufficient",)),
        (Msg("Patt"), ("stalemate",)), (Msg("Zeit abgelaufen"), ("on time",)),
        (Msg("vorzeitig gewertet"), ("adjudicat",)), (Msg("Absturz oder Hänger"), ("disconnect", "crash", "stall")),
        (Msg("illegaler Zug"), ("illegal",)))
EVAL = re.compile(r"\s*(?:[^{}]*, )?([+-]?)(M?)(\d+(?:\.\d+)?)/(\d+) ")


SEARCH = re.compile(r"\s*[+-]?M?\d+(?:\.\d+)?/(\d+) ([\d.]+)s(?:.*?\bnps=(\d+))?")


def ending(comments, termination):
    text = ((comments[-1] if comments else "") + " " + (termination or "")).lower()
    for label, words in ENDS:
        if any(w in text for w in words):
            return label
    return Msg("unbekannt")


def own_scores(comments):
    """Per ply the mover's own score in pawns, None for book moves; mate counts as 30."""
    out = []
    for c in comments:
        m = EVAL.match(c)
        if not m or m.group(4) == "0":
            out.append(None)
            continue
        value = 30.0 if m.group(2) else float(m.group(3))
        out.append(-value if m.group(1) == "-" else value)
    return out


def striking(scores, white_points, white_starts):
    """(weight, ply, reason) of what makes a game worth a look, or None. ply counts from 1."""
    found = []
    sides = [(Msg("Weiß") if (i % 2 == 0) == white_starts else Msg("Schwarz")) for i in range(len(scores))]
    for i in range(2, len(scores)):
        now, before = scores[i], scores[i - 2]
        if now is None or before is None:
            continue
        points = white_points if sides[i] == "Weiß" else 1 - white_points
        if now >= 3 and before >= 3 and points < 1:
            found.append((8 + min(now, 10) + (4 if points == 0 else 0), i + 1,
                          Msg("%s sah sich klar im Vorteil (%s) und gewann nicht", sides[i], Dec("%+.1f", now))))
        if abs(before) < 6 and abs(now - before) >= 3:
            found.append((min(abs(now - before), 15), i + 1, Msg("Bewertung von %s springt von %s auf %s", sides[i], Dec("%+.1f", before),
                              Msg("Matt") if abs(now) == 30 else Dec("%+.1f", now))))
    return max(found) if found else None


def elo(score):
    score = min(max(score, 1e-6), 1 - 1e-6)
    return -400 * math.log10(1 / score - 1)


def stamp(text):
    """"2026-12-26T05:34:58 +0100" (PGN tag of fastchess) as seconds; the zone is this machine's."""
    try:
        return time.mktime(time.strptime(text[:19], "%Y-%m-%dT%H:%M:%S"))
    except (TypeError, ValueError):
        return None


CLOCK = re.compile(r"tl=([\d.]+)s, latency=(-?[\d.]+)s")
PLAYER = re.compile(r'^\[(White|Black) "(.*)"\]', re.M)


def add_clock(figures, game_text, white, black, black_starts):
    """Adds the clock comments of one game to {engine: [moves, sum of latency, largest, smallest time left]}."""
    for i, c in enumerate(re.findall(r"\{([^}]*)\}", game_text)):
        m = CLOCK.search(c)
        if not m:
            continue
        name = white if (i % 2 == 0) != black_starts else black
        s = figures.setdefault(name, [0, 0.0, 0.0, float("inf")])
        latency = float(m.group(2))
        s[0] += 1
        s[1] += latency
        s[2] = max(s[2], latency)
        if float(m.group(1)) > 0:  # without a clock (fixed nodes or depth) fastchess writes 0
            s[3] = min(s[3], float(m.group(1)))


def clock_summary(figures):
    return {name: {"latency_ms": 1000 * total / n, "max_latency_ms": 1000 * most,
                   "time_left": None if left == float("inf") else left}
            for name, (n, total, most, left) in figures.items() if n}


def clock_figures(pgn):
    """Latency and time left per engine of a whole PGN file of fastchess."""
    figures = {}
    for game in re.split(r"(?m)^(?=\[Event )", pgn):
        players = dict(PLAYER.findall(game))
        fen = re.search(r'^\[FEN "[^ ]+ (\w)', game, re.M)
        moves = re.sub(r"(?m)^\[.*\]$", "", game)
        add_clock(figures, moves, players.get("White"), players.get("Black"), bool(fen) and fen.group(1) == "b")
    return clock_summary(figures)


def ply_count(text):
    text = re.sub(r"\{[^}]*\}", " ", text)
    return sum(1 for t in text.split() if t[0] not in "0123456789*" or re.match(r"\d+\.+[^\d.]", t))


class Tally:
    """Everything about one match, fed game by game so that a refresh only reads the new ones."""

    def __init__(self, first):
        self.first, self.count = first, 0
        self.wdl = [0, 0, 0]
        self.played = 0  # finished games of the match, also those without self.first (round robin)
        self.color = {"white": [0, 0, 0], "black": [0, 0, 0]}
        self.open_pairs, self.penta = {}, [0] * 5
        self.sum = self.squares = 0.0
        self.pairs = 0
        self.openings, self.lengths = {}, []
        self.ends, self.first_start, self.last_end = [], None, None
        self.curve = []
        self.how, self.strikes = {}, []
        self.search = {}  # engine -> [moves, sum of depth, seconds, moves with nps, sum of nps]
        self.clock = {}  # engine -> see add_clock
        self.versus = {}  # opponent -> [wins, draws, losses] of self.first
        self.cross = {}  # (engine, opponent) -> [wins, draws, losses] of the first of the two
        self.course = {}  # opponent -> [[games, score of self.first in %]]
        self.moves = {}  # engine -> {move number: [moves, seconds, depth, moves with nodes, nodes]}

    def add(self, game):
        tags = game["tags"]
        self.count += 1
        result = tags.get("Result")
        if result not in POINTS:
            return
        self.played += 1
        names = tags.get("White"), tags.get("Black")
        for a, b, k in ((names[0], names[1], 0 if POINTS[result] == 1 else 2 - 2 * POINTS[result]),
                        (names[1], names[0], 2 if POINTS[result] == 1 else 2 * POINTS[result])):
            self.cross.setdefault((a, b), [0, 0, 0])[int(k)] += 1
        mine = self.first is None or self.first in names
        if mine:
            self.add_own(game, result)
        comments = re.findall(r"\{([^}]*)\}", game["text"])
        how = ending(comments, tags.get("Termination"))
        if mine:
            self.how[how] = self.how.get(how, 0) + 1
        fen = (tags.get("FEN") or "- w").split()
        for i, c in enumerate(comments):
            m = SEARCH.match(c)
            if m and m.group(1) != "0":
                mover = "White" if (i % 2 == 0) == (fen[1:2] != ["b"]) else "Black"
                s = self.search.setdefault(tags.get(mover), [0, 0, 0.0, 0, 0])
                s[0] += 1
                s[1] += int(m.group(1))
                s[2] += float(m.group(2))
                number = min(i // 2 + 1, 100)
                row = self.moves.setdefault(tags.get(mover), {}).setdefault(number, [0, 0.0, 0, 0, 0.0])
                row[0] += 1
                row[1] += float(m.group(2))
                row[2] += int(m.group(1))
                if m.group(3):
                    row[3] += 1
                    row[4] += int(m.group(3)) * float(m.group(2))
                if m.group(3):
                    s[3] += 1
                    s[4] += int(m.group(3))
        add_clock(self.clock, game["text"], tags.get("White"), tags.get("Black"), fen[1:2] == ["b"])
        strike = striking(own_scores(comments), POINTS[result], fen[1:2] != ["b"])
        if how in ("Zeit abgelaufen", "Absturz oder Hänger", "illegaler Zug"):
            strike = (100, len(comments), how)
        if strike:
            self.strikes.append((strike[0], self.count - 1, strike[1], strike[2], tags.get("White"),
                                 tags.get("Black"), result))
            self.strikes = sorted(self.strikes, reverse=True)[:12]
        end = stamp(tags.get("GameEndTime"))
        if end:
            start = stamp(tags.get("GameStartTime"))
            self.first_start = self.first_start or start
            self.last_end = end
            self.ends = (self.ends + [end])[-200:]

    def add_own(self, game, result):
        """The figures of the program under test: score, pairs, openings and lengths."""
        tags = game["tags"]
        white = tags.get("Black") != self.first
        points = POINTS[result] if white else 1 - POINTS[result]
        kind = 0 if points == 1 else 1 if points == 0.5 else 2
        self.wdl[kind] += 1
        self.color["white" if white else "black"][kind] += 1
        other_name = tags.get("Black" if white else "White")
        tally = self.versus.setdefault(other_name, [0, 0, 0])
        tally[kind] += 1
        self.course.setdefault(other_name, []).append(
            [sum(tally), round(100 * (tally[0] + tally[1] / 2) / sum(tally), 1)])
        pair = tags.get("Round"), other_name
        other = self.open_pairs.pop(pair, None)
        if other is None:
            self.open_pairs[pair] = points
        else:
            score = (points + other) / 2
            self.penta[int(round(score * 4))] += 1
            self.pairs += 1
            self.sum += score
            self.squares += score * score
            if self.pairs % 5 == 0:
                e, error = self.elo()
                if e is not None:
                    self.curve.append([sum(self.wdl), e, error])
        name = tags.get("Opening")
        if name:
            entry = self.openings.setdefault(name.split(":")[0], [0, 0.0])
            entry[0] += 1
            entry[1] += points
        self.lengths.append((game["plies"] + 1) // 2)

    def spread(self):
        mean = self.sum / self.pairs
        return mean, max(0.0, self.squares / self.pairs - mean * mean) / self.pairs

    def elo(self):
        """Elo and its 95 % range from game pairs, like fastchess."""
        if self.pairs < 2:
            return None, None
        mean, variance = self.spread()
        if not 0 < mean < 1:
            return None, None
        if variance == 0:  # every pair ended alike: take the spread of the single games instead
            w, d, lost = self.wdl
            n = w + d + lost
            variance = (w * (1 - mean) ** 2 + d * (0.5 - mean) ** 2 + lost * mean ** 2) / n / n
        error = 1.959964 * math.sqrt(variance)
        return round(elo(mean), 1), round((elo(mean + error) - elo(mean - error)) / 2, 1)

    def statistics(self):
        n = sum(self.wdl)
        out = {"games": n, "wins": self.wdl[0], "draws": self.wdl[1], "losses": self.wdl[2],
               "penta": self.penta, "pairs": self.pairs,
               "draw_ratio": round(100 * self.wdl[1] / n, 1) if n else None}
        e, error = self.elo()
        if e is not None:
            out["elo"], out["error"] = e, error
        if self.pairs > 1:
            mean, variance = self.spread()
            if variance > 0:
                # Normalized Elo as fastchess and fishtest report it: from the spread of the pairs, per game.
                per_game = 800 / math.log(10) / math.sqrt(2 * variance * self.pairs)
                out["nelo"] = round((mean - 0.5) * per_game, 1)
                out["nelo_error"] = round(1.959964 * math.sqrt(variance) * per_game, 1)
                out["los"] = round(50 * (1 + math.erf((mean - 0.5) / math.sqrt(2 * variance))), 1)
        return out

    def engines(self):
        """[{engine, moves, depth, seconds per move, nps, latency, time left}] from the finished games."""
        clocks = clock_summary(self.clock)
        out = []
        for name, (n, depth, seconds, with_nps, nps) in self.search.items():
            c = clocks.get(name)
            out.append({"engine": name, "moves": n, "depth": round(depth / n, 1), "time": round(seconds / n, 3),
                        "nps": round(nps / with_nps) if with_nps else None,
                        "latency_ms": round(c["latency_ms"]) if c else None,
                        "max_latency_ms": round(c["max_latency_ms"]) if c else None,
                        "time_left": c["time_left"] if c else None})
        return out

    def per_move(self):
        """{engine: [[move number, seconds, depth, nodes or None]]}: means over all finished games."""
        return {name: [[number, round(sec / n, 3), round(depth / n, 1), round(nodes / k) if k else None]
                       for number, (n, sec, depth, k, nodes) in sorted(rows.items()) if n >= 3]
                for name, rows in self.moves.items() if name}

    def crosstable(self):
        """{"engines": names, "cells": [[[wins, draws, losses] or None]], "course": {opponent: points}} for
        more than one opponent, else None."""
        if len(self.versus) < 2:
            return None
        names = sorted({a for a, _ in self.cross if a}, key=lambda n: (n != self.first, n))
        return {"engines": names, "cells": [[self.cross.get((a, b)) for b in names] for a in names],
                "course": {str(k): thin(v) for k, v in self.course.items()}}

    def opponents(self):
        """[[opponent, games, wins, draws, losses, score in %]] if there is more than one."""
        if len(self.versus) < 2:
            return []
        return [[name, sum(v), *v, round(100 * (v[0] + v[1] / 2) / sum(v), 1)] for name, v in sorted(self.versus.items())]

    def striking(self):
        return [{"n": n, "ply": ply, "why": why, "white": w, "black": b, "result": r}
                for _, n, ply, why, w, b, r in self.strikes]

    def breakdown(self):
        openings = sorted(self.openings.items(), key=lambda kv: -kv[1][0])[:8]
        bins = [["%d–%d" % (a, b) if b else Msg("ab %d", a),
                 sum(1 for x in self.lengths if x >= a and (b is None or x <= b))] for a, b in LENGTHS]
        n = len(self.lengths)
        return {"engine": self.first,
                "color": self.color,
                "openings": [{"name": k, "games": v[0], "score": round(100 * v[1] / v[0], 1)} for k, v in openings]
                or None,
                "openings_total": len(self.openings),
                "how": sorted(self.how.items(), key=lambda kv: -kv[1]),
                "length": {"mean": round(sum(self.lengths) / n, 1), "min": min(self.lengths),
                           "max": max(self.lengths), "bins": bins} if n else None}


def planned_games(cfg):
    """All games of a fastchess configuration: a gauntlet (type 1) pairs the first engine with each
    other one, a round robin (type 0) pairs everyone with everyone. Scripts without a type: 2 per round."""
    if cfg.get("cup"):  # knockout and Swiss tournaments (sprt/cup.py): tie-breaks may add games
        return cfg["cup"].get("total") or 0
    engines = len(cfg.get("engines") or []) or 2
    pairings = engines * (engines - 1) // 2 if cfg.get("type") == 0 else engines - 1
    return (cfg.get("games") or 2) * (cfg.get("rounds") or 0) * pairings


def thin(points, limit=160):
    if len(points) <= limit:
        return points
    step = len(points) / limit
    return [points[int(i * step)] for i in range(limit)] + [points[-1]]


def problem(reason):
    """(kind, side) of a game that ended badly, from fastchess's reason; side "white" or "black"."""
    text = reason.lower()
    side = "white" if text.startswith("white") else "black"
    for kind, words in (("time", ("on time",)), ("crash", ("disconnect", "crash")), ("stall", ("stall",)),
                        ("illegal", ("illegal",))):
        if any(w in text for w in words):
            return kind, side
    return None
