"""Figures over many games and matches: how the Lichess bot scores (ME-824), every stored match with its
Elo (ME-825) and how the engine scores per opening (ME-826). Only what the files hold."""

import json
import math
import os
import re

import openings
import sources
import strength
from i18n import Msg

POINTS = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}
EVAL = re.compile(r"\[%eval (#?)(-?[\d.]+)")
FEWEST = 100  # games of a match before its Elo is listed
MOST_OPENINGS = 20


def scored(results):
    """[games, wins, draws, losses, score in %, 95 % range in percentage points] of a list of 1, 0.5, 0."""
    n = len(results)
    mean = sum(results) / n
    spread = 1.959964 * math.sqrt(sum((r - mean) ** 2 for r in results) / n / n)
    return [n, results.count(1.0), results.count(0.5), results.count(0.0), round(100 * mean, 1),
            round(100 * spread, 1)]


def colour(tags, own):
    for name, white in (("White", True), ("Black", False)):
        if tags.get(name, "").lower() == own:
            return white
    return None


def points(tags, white):
    result = POINTS.get(tags.get("Result"))
    return None if result is None else result if white else 1 - result


def time_class(tc):
    m = re.match(r"(\d+)\+(\d+)$", tc)
    if not m:
        return Msg("ohne Uhr")
    seconds = int(m.group(1)) + 40 * int(m.group(2))
    return "Bullet" if seconds < 180 else "Blitz" if seconds < 480 else \
        Msg("Schnellschach") if seconds < 1500 else Msg("Klassisch")


def out_of_book(game, white):
    """(own moves played without a score, first own score from its view) of a game of lichess-bot."""
    side = game["tags"].get("FEN", "x w").split()[1] == "w"
    silent = 0
    for _, comments, variations in sources.movetext(game["text"]):
        if side == white:
            for c in variations + comments:
                m = EVAL.search(c)
                if m:
                    value = float(m.group(2))
                    if m.group(1):
                        value = 100.0 if value > 0 else -100.0
                    return silent, value if white else -value
            silent += 1
        side = not side
    return silent, None


def bot(games, account):
    """The bot's score by colour, time control, opponent and book, or None without finished games of it."""
    account = account.lower()
    order = {"colour": [Msg("Weiß"), Msg("Schwarz")],
             "speed": ["Bullet", "Blitz", Msg("Schnellschach"), Msg("Klassisch"), Msg("ohne Uhr")],
             "opponent": [Msg("über 100 schwächer"), Msg("etwa gleich (± 100)"), Msg("über 100 stärker")],
             "exit": [Msg("schlechter (unter −0,5)"), Msg("ausgeglichen"), Msg("besser (über +0,5)")],
             "book": [Msg("ohne Buchzug"), Msg("1 bis 6 Züge"), Msg("7 und mehr Züge")]}
    groups = {name: [[] for _ in labels] for name, labels in order.items()}
    every = []
    for game in games:
        tags = game["tags"]
        white = colour(tags, account)
        if white is None:
            continue
        result = points(tags, white)
        if result is None:
            continue
        every.append(result)
        groups["colour"][0 if white else 1].append(result)
        groups["speed"][order["speed"].index(time_class(tags.get("TimeControl", "")))].append(result)
        mine, theirs = (tags.get(k, "") for k in (("WhiteElo", "BlackElo") if white else ("BlackElo", "WhiteElo")))
        if mine.isdigit() and theirs.isdigit():
            gap = int(theirs) - int(mine)
            groups["opponent"][0 if gap < -100 else 2 if gap > 100 else 1].append(result)
        silent, value = out_of_book(game, white)
        if value is not None:
            groups["exit"][0 if value < -0.5 else 2 if value > 0.5 else 1].append(result)
            groups["book"][0 if not silent else 1 if silent <= 6 else 2].append(result)
    if not every:
        return None
    return {"all": scored(every),
            "groups": {name: [[order[name][i]] + scored(r) for i, r in enumerate(lists) if r]
                       for name, lists in groups.items()}}


def measurements(root, history, reference):
    """Every finished match with its Elo, oldest first: "changes" are two versions of an engine against
    each other, "strength" matches against engines of known rating."""
    changes, ratings = [], []
    for r in sorted(history, key=lambda r: r["changed"]):
        low = r["id"].lower()
        stats = r.get("stats") or {}
        if r.get("pending") or "fehlstart" in low or "spsa" in low or stats.get("games", 0) < FEWEST:
            continue
        row = {"id": r["id"], "title": r.get("title"), "version": r.get("new"), "date": r["changed"],
               "games": stats["games"]}
        if r.get("versus"):
            try:
                with open(os.path.join(root, r["id"], "run.json"), encoding="utf-8") as f:
                    info = json.load(f)
                names = info.get("opponents") or {}
                levels = {names[k]: v for k, v in (info.get("levels") or {}).items() if k in names}
            except (OSError, ValueError, AttributeError):
                continue
            if info.get("handicap"):  # the engine under test had its own time or depth limit (SET-4)
                continue
            found = strength.current([{"version": r.get("new"), "date": r["changed"], "tc": info.get("tc"),
                                       "versus": r["versus"], "levels": levels}], reference)
            if found:
                ratings.append(dict(row, elo=found["elo"], error=found["error"], games=found["games"]))
        elif stats.get("elo") is not None:
            players = r.get("players") or []
            test = r.get("sprt") or {}
            llr = test.get("llr")
            verdict = None if llr is None else "accepted" if llr >= test["upper"] else \
                "rejected" if llr <= test["lower"] else None
            changes.append(dict(row, elo=stats["elo"], error=stats["error"], verdict=verdict,
                                sides=None if set(players) <= {"new", "base"} else players[:2]))
    return {"changes": changes, "strength": ratings}


class Openings:
    """The engine's score per opening, from its games against other engines; each game counts once."""

    def __init__(self):
        self.cache = {}  # path -> (size, rows)

    def rows(self, path, own):
        """[(key of the game, opening, the engine had White, its points)] of a PGN file."""
        try:
            size = os.path.getsize(path)
        except OSError:
            return []
        if self.cache.get(path, (None,))[0] != (size, own):
            source = sources.PgnFile(path)
            source.update()
            out = []
            for game in source.games:
                tags = game["tags"]
                white = colour(tags, own)
                if white is None or points(tags, white) is None:
                    continue
                name = tags.get("Opening", "").split(":")[0]
                if not name:
                    name = openings.label(tags.get("FEN", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w"))
                moves = re.sub(r"\{[^}]*\}|\([^)]*\)", "", game["text"])
                key = hash((tags.get("White"), tags.get("Black"), tags.get("FEN"), " ".join(moves.split()),
                            tags.get("GameId") or tags.get("GameStartTime")))
                out.append((key, name, white, points(tags, white)))
            openings.save()
            self.cache[path] = ((size, own), out)
        return self.cache[path][1]

    def report(self, files):
        """files: [(PGN file, name of the engine in it)]."""
        seen, names, total = set(), {}, 0
        for path, own in files:
            for key, name, white, result in self.rows(path, own.lower()):
                if key in seen:
                    continue
                seen.add(key)
                total += 1
                names.setdefault(name, ([], []))[0 if white else 1].append(result)
        if not total:
            return None
        share = lambda r: round(100 * sum(r) / len(r)) if r else None
        top = sorted(names.items(), key=lambda kv: (-len(kv[1][0]) - len(kv[1][1]), kv[0]))[:MOST_OPENINGS]
        return {"games": total, "openings": len(names),
                "rows": [[name] + scored(w + b) + [share(w), share(b)] for name, (w, b) in top]}


def own_name(path):
    """The engine under test in a match of sprt.py ("new"), else the first White, as the match figures do."""
    folder = os.path.dirname(path)
    if os.path.isfile(os.path.join(folder, "run.json")):
        return "new"
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith('[White "'):
                return line.split('"')[1]
    return ""

