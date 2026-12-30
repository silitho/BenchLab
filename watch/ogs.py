"""The games of SiGo on OGS (ME-842), read from the folder that SiGo and its collector write
(SiGo docs/OGS.md): <number>.json from the engine, <number>.ogs.json with names and result,
<number>.sgf after the end. Only local files; nothing is asked from outside."""
import json
import os
import re
import time

import gorun

FILE = re.compile(r"^(\d+)(\.ogs\.json|\.json|\.sgf)$")
STALE = 600  # without the collector: a game that has not changed for this long is over


def sgf_moves(text):
    """(setup, moves) of the main line: [(colour, (x, y) or None)]; variations and comments are skipped."""
    setup, moves, depth, done, i = [], [], 0, False, 0
    token = re.compile(r"\s*(\(|\)|;|([A-Z]+)((?:\s*\[(?:\\.|[^\]\\])*\])+))", re.S)
    while not done:
        m = token.match(text, i)
        if not m:
            break
        i = m.end()
        if m.group(1) == "(":
            depth += 1
        elif m.group(1) == ")":
            done = True  # the first branch that closes ends the main line
        elif m.group(2):
            name = m.group(2)
            values = re.findall(r"\[((?:\\.|[^\]\\])*)\]", m.group(3))
            at = [(ord(v[0]) - 97, ord(v[1]) - 97) if len(v) == 2 and v != "tt" else None for v in values]
            if name in ("B", "W"):
                moves.append((name.lower(), at[0]))
            elif name in ("AB", "AW"):
                setup += [(name[1].lower(), p) for p in at if p]
    return setup, moves


class Games:
    def __init__(self, folder):
        self.folder = folder
        self.cache = {}  # path -> (mtime, content)

    def read(self, path):
        try:
            changed = os.path.getmtime(path)
            if self.cache.get(path, (None,))[0] != changed:
                with open(path, encoding="utf-8", errors="replace") as f:
                    text = f.read(2_000_000)
                self.cache[path] = (changed, text if path.endswith(".sgf") else json.loads(text))
            return self.cache[path][1]
        except (OSError, ValueError):
            return None

    def find(self):
        """{number: {".json": path, ".ogs.json": path, ".sgf": path}} of the folder."""
        out = {}
        try:
            names = os.listdir(self.folder)
        except OSError:
            return out
        for name in names:
            m = FILE.match(name)
            if m:
                out.setdefault(int(m.group(1)), {})[m.group(2)] = os.path.join(self.folder, name)
        return out

    def game(self, number, files, now):
        """Everything known about one game, or None if its files do not say what was played."""
        state = self.read(files[".json"]) if ".json" in files else None
        info = self.read(files[".ogs.json"]) if ".ogs.json" in files else None
        state = state if isinstance(state, dict) else {}
        info = info if isinstance(info, dict) else {}
        size = state.get("size")
        text = self.read(files[".sgf"]) if ".sgf" in files else None
        if not size and text:
            m = re.search(r"SZ\[(\d+)\]", text)
            size = int(m.group(1)) if m else 19
        if not (isinstance(size, int) and 2 <= size <= len(gorun.COLUMNS)):
            return None

        def vertex(at):
            return "pass" if not at or not (0 <= at[0] < size and 0 <= at[1] < size) else \
                gorun.COLUMNS[at[0]] + str(size - at[1])

        try:
            if text:  # the record of OGS decides about the moves
                setup, moves = sgf_moves(text)
                setup = [(c, vertex(p)) for c, p in setup]
                moves = [(c, vertex(p)) for c, p in moves]
            else:
                setup = [(str(c), str(v)) for c, v in state.get("setup") or []]
                moves = [(str(c), str(v)) for c, v in state.get("moves") or []]
        except (TypeError, ValueError):
            return None
        updated = state.get("updated")
        if not isinstance(updated, (int, float)):
            try:
                updated = os.path.getmtime(next(iter(files.values())))
            except OSError:
                updated = 0
        over = info.get("ended") is not None or bool(state.get("resigned")) or bool(text) \
            or (not info and now - updated > STALE)
        players = {}
        for colour, key in (("b", "black"), ("w", "white")):
            p = info.get(key) or {}
            players[key] = {"name": p.get("name") or ("SiGo" if state.get("own") == colour else "?"),
                            "rank": rank(p.get("rank")), "bot": bool(p.get("bot"))}
        own, winner = state.get("own"), info.get("winner")
        result = None if info.get("annulled") or winner not in ("b", "w") else winner.upper() + "+"
        return {"id": number, "size": size, "komi": state.get("komi"), "rules": state.get("rules"), "own": own,
                **players, "setup": setup, "moves": moves, "clock": state.get("clock"),
                "search": state.get("search"), "curve": state.get("curve") or [], "updated": updated,
                "over": over, "winner": winner, "outcome": info.get("outcome"), "result": result,
                "ranked": info.get("ranked"), "speed": info.get("speed"), "annulled": bool(info.get("annulled")),
                "started": info.get("started"), "ended": info.get("ended")}

    def all(self):
        """The games, the latest changed first."""
        now = time.time()
        games = (self.game(n, files, now) for n, files in self.find().items())
        return sorted((g for g in games if g), key=lambda g: (g["over"], -g["updated"]))

    def state(self):
        """(the running or latest game with its board, the finished games, the record) for the page."""
        games = self.all()
        current = None
        if games:
            g = games[0]
            rows, captured = gorun.position(g["size"], g["setup"] + g["moves"])
            last = None
            if g["moves"]:
                colour, v = g["moves"][-1]
                last = {"color": colour, "move": v, "point": gorun.point(g["size"], v)}
            current = {k: v for k, v in g.items() if k not in ("setup", "moves")}
            current.update(board=rows, captured=captured, last=last, number=len(g["moves"]))
        finished = [{"n": g["id"], "black": g["black"]["name"], "white": g["white"]["name"],
                     "result": g["result"] or "?"} for g in games if g["over"]]
        return current, finished[:200], record(games) if games else None

    def replay(self, number):
        files = self.find().get(number)
        g = files and self.game(number, files, time.time())
        if not g:
            return None
        steps = list(gorun.positions(g["size"], g["setup"] + g["moves"]))[len(g["setup"]):]
        plies = []
        for i, (rows, captured) in enumerate(steps):
            ply = {"board": rows, "captured": captured}
            if i:
                colour, v = g["moves"][i - 1]
                ply.update(last={"color": colour, "move": v, "point": gorun.point(g["size"], v)}, time=None)
            plies.append(ply)
        return {"go": True, "size": g["size"], "plies": plies,
                "tags": {"Black": g["black"]["name"], "White": g["white"]["name"], "Result": g["result"] or "?"}}


def rank(value):
    """OGS numbers ranks: 30 is the first dan, 29 the first kyu."""
    if not isinstance(value, (int, float)):
        return None
    return "%dd" % (int(value) - 29) if value >= 30 else "%dk" % (30 - int(value))


def record(games):
    """Wins and losses of SiGo among the finished games with a result: all, by colour, speed and ranking."""
    def add(table, key, won):
        row = table.setdefault(key, [0, 0])
        row[0 if won else 1] += 1

    out = {"all": {}, "colour": {}, "speed": {}, "ranked": {}}
    for g in games:
        if not g["over"] or g["annulled"] or g["own"] not in ("b", "w") or g["winner"] not in ("b", "w"):
            continue
        won = g["winner"] == g["own"]
        add(out["all"], "all", won)
        add(out["colour"], g["own"], won)
        add(out["speed"], g["speed"] or "?", won)
        if g["ranked"] is not None:
            add(out["ranked"], "ranked" if g["ranked"] else "casual", won)
    return out
