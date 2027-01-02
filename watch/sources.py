"""Readers for what the running tests leave on disk. Everything is read only, and only file growth."""

import ast
import glob
import json
import math
import os
import re
import subprocess
import sys
import time

import analysis
import chessmini
import interim
from i18n import Msg, Dec

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sprt"))
import gomatch  # noqa: E402

STARTED = re.compile(r"^Started game (\d+) of (\d+) \((.+?) vs (.+?)\)")
FINISHED = re.compile(r"^Finished game (\d+) \((.+?) vs (.+?)\): (\S+) \{(.*)\}")
LLR = re.compile(r"^LLR: (\S+) .*?(?:\((-?[\d.]+), (-?[\d.]+)\))?")
TAG = re.compile(r'^\[(\w+) "(.*)"\]$')
RESULTS = ("1-0", "0-1", "1/2-1/2", "*")
KEPT = {"PlyCount", "GameEndTime", "White", "Black", "Result", "Round", "ECO", "Opening", "Termination", "Date", "TimeControl", "FEN",
        "GameId", "GameStartTime", "WhiteElo", "BlackElo", "Variant", "BenchLabKey"}


def clock_text(tc):
    """The time control of one engine of a fastchess run, or "" for a fixed limit without a clock."""
    if tc.get("fixed_time"):
        return Msg("%s s je Zug", "%g" % (tc["fixed_time"] / 1000))
    return Msg("%s s + %s s", Dec("%g", tc["time"] / 1000), Dec("%g", tc.get("increment", 0) / 1000)) if tc.get("time") else ""


def adjudication_text(resign, draw):
    """How games of a run are ended early, from the two rules of its fastchess configuration."""
    given_up = resign.get("enabled") and (resign.get("move_count", 3), resign.get("score", 600))
    drawn = draw.get("enabled") and (draw.get("move_number", 40), draw.get("move_count", 8), draw.get("score", 10))
    if not given_up and not drawn:
        return Msg("aus")
    if given_up == (3, 600) and drawn == (40, 8, 10):
        return Msg("Remis und Aufgabe durch fastchess")
    one = Msg("Aufgabe nach %d Zügen jenseits von %s Bauern", given_up[0], "%g" % (given_up[1] / 100)) \
        if given_up else Msg("keine Aufgabe")
    two = Msg("Remis ab Zug %d nach %d Zügen innerhalb von %s Bauern", drawn[0], drawn[1], "%g" % (drawn[2] / 100)) \
        if drawn else Msg("kein Remis")
    return Msg("%s; %s", one, two)


class Tail:
    """Returns the complete lines a file has gained since the last call."""

    def __init__(self, path, last_bytes=None):
        self.path, self.last_bytes = path, last_bytes
        self.inode, self.offset, self.rest = None, 0, b""

    def read(self):
        """(lines, restarted). restarted: the file is new or shorter, forget what came before."""
        lines, _, restarted = self.read_bytes()
        return [line.decode("utf-8", "replace") for line in lines], restarted

    def read_bytes(self):
        """(lines as bytes, place of the first one in the file, restarted)."""
        try:
            st = os.stat(self.path)
        except OSError:
            return [], 0, False
        restarted = st.st_ino != self.inode or st.st_size < self.offset
        if restarted:
            self.inode, self.rest = st.st_ino, b""
            self.offset = max(0, st.st_size - self.last_bytes) if self.last_bytes else 0
        if st.st_size <= self.offset:
            return [], 0, restarted
        start = self.offset - len(self.rest)
        with open(self.path, "rb") as f:
            f.seek(self.offset)
            data = self.rest + f.read(st.st_size - self.offset)
        self.offset = st.st_size
        data, _, self.rest = data.rpartition(b"\n")
        return data.split(b"\n") if data else [], start, restarted


class Game(dict):
    """A game known from a kept file: its moves are read from the games file only when somebody asks."""

    def __init__(self, path, tags, plies, at, end):
        super().__init__(tags=tags, plies=plies, at=at, end=end)
        self.path = path

    def __missing__(self, key):
        if key != "text":
            raise KeyError(key)
        with open(self.path, "rb") as f:
            f.seek(self["at"])
            lines = f.read(self["end"] - self["at"]).decode("utf-8", "replace").split("\n")
        # not remembered: a list of all games would fill the memory with their moves again
        return " ".join(line.rstrip("\r") for line in lines if line.rstrip("\r") and not TAG.match(line.rstrip("\r")))


class PgnFile:
    def __init__(self, path):
        self.tail = Tail(path)
        self.games, self.cur = [], None
        self.done = 0  # the place after the last complete game

    def restore(self, games, offset):
        """Goes on after the first `offset` bytes; `games` as [[tags, plies, begin, end]]."""
        try:
            inode = os.stat(self.tail.path).st_ino
        except OSError:
            return
        self.games = [Game(self.tail.path, {k: sys.intern(v) for k, v in tags.items()}, plies, at, end)
                      for tags, plies, at, end in games]
        self.tail.inode, self.tail.offset, self.done = inode, offset, offset

    def kept(self):
        """The games without their moves, as restore() takes them."""
        return [[g["tags"], g["plies"], g["at"], g["end"]] for g in self.games]

    def update(self):
        lines, place, restarted = self.tail.read_bytes()
        if restarted:
            self.games, self.cur, self.done = [], None, 0
        for raw in lines:
            at, place = place, place + len(raw) + 1
            line = raw.decode("utf-8", "replace").rstrip("\r")
            m = TAG.match(line)
            if m:
                if self.cur is None or self.cur["text"]:
                    self.cur = {"tags": {}, "text": [], "at": at}
                if m.group(1) in KEPT:
                    self.cur["tags"][m.group(1)] = sys.intern(m.group(2))
            elif line and self.cur:
                self.cur["text"].append(line)
                # The result token outside any comment ends the game.
                if line.split()[-1] in RESULTS and line.count("}") >= line.count("{"):
                    text = " ".join(self.cur["text"])
                    count = self.cur["tags"].get("PlyCount", "")
                    plies = int(count) if count.isdigit() else analysis.ply_count(text)
                    self.games.append({"tags": self.cur["tags"], "text": text, "plies": plies,
                                       "at": self.cur["at"], "end": place})
                    self.cur, self.done = None, place


def movetext(text):
    """[(san, [comments], [comments of the variations after it])] of the main line."""
    moves, depth = [], 0
    for token in re.findall(r"\{[^}]*\}|\(|\)|[^\s{}()]+", text):
        if token == "(":
            depth += 1
        elif token == ")":
            depth -= 1
        elif token.startswith("{"):
            if moves:
                moves[-1][2 if depth else 1].append(token[1:-1].strip())
        elif not depth and token not in RESULTS:
            san = re.sub(r"^\d+\.+", "", token)
            if san:
                moves.append((san, [], []))
    return moves


CLOCK_TAG = re.compile(r"\[%clk ([\d:.]+)\]")


def seconds(clock):
    h, m, s = clock.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def replay(game):
    """Positions of a finished game. Scores are from White's view."""
    tags = game["tags"]
    board = chessmini.Board(tags.get("FEN", chessmini.START))
    plies = [{"fen": board.fen()}]
    error = None
    for san, comments, variations in movetext(game["text"]):
        sign = 1 if board.white else -1
        try:
            move = board.from_san(san)
        except (ValueError, IndexError):
            error = Msg("Zug %s nicht lesbar", san)
            break
        board = board.after(move)
        ply = {"san": san, "fen": board.fen(), "lm": chessmini.name(move[0]) + chessmini.name(move[1])}
        for c in comments:
            # fastchess: {+0.14/17 0.107s}, score from the mover's view, depth 0 = book move
            m = re.match(r"([+-]?(?:M?\d+(?:\.\d+)?))/(\d+) ([\d.]+)s", c)
            if m and m.group(2) != "0":
                text = m.group(1)
                if "M" in text:
                    ply["mate"] = sign * (-1 if text.startswith("-") else 1) * int(text.split("M")[1])
                else:
                    ply["score"] = sign * float(text)
                ply["depth"], ply["time"] = int(m.group(2)), float(m.group(3))
            m = CLOCK_TAG.search(c)
            if m:
                ply["clock"] = seconds(m.group(1))
        for c in variations + comments:  # lichess-bot: [%eval 0.23,24], White's view
            m = re.search(r"\[%eval (#?)(-?[\d.]+)(?:,(\d+))?\]", c)
            if m:
                ply["mate" if m.group(1) else "score"] = int(m.group(2)) if m.group(1) else float(m.group(2))
                if m.group(3):
                    ply["depth"] = int(m.group(3))
        plies.append(ply)
    return {"tags": {k: tags[k] for k in ("White", "Black", "Result", "ECO", "Opening", "Termination",
                                          "Round", "Date", "TimeControl") if k in tags},
            "plies": plies, "error": error}


class Run:
    """One fastchess match: a folder with a PGN file and fastchess's console output."""

    def __init__(self, key, folder, pgn, log, store=None):
        self.key, self.folder = key, folder
        self.pgn = PgnFile(pgn)
        self.log = Tail(log)
        import livelog  # imports this module
        if os.path.isfile(os.path.join(folder, "live.log")):
            self.engine_log = livelog.LiveLog(os.path.join(folder, "live.log"))
        elif os.path.isfile(os.path.join(folder, "events.ndjson")) or (self.load_json("run.json") or {}).get("events"):
            self.engine_log = livelog.EventLog(os.path.join(folder, "events.ndjson"))
        else:
            self.engine_log = livelog.LiveLog(os.path.join(folder, "fastchess.log"))
        self.tally = None
        self.samples = []
        self.store, self.saved, self.saved_at = store, 0, 0
        self.reset()
        self.restore()

    def restore(self):
        """Takes over what an earlier server read of the games file."""
        kept = self.store and self.store.load(self.pgn.tail.path)
        if not kept:
            return
        try:
            tally = analysis.Tally(None)
            figures = interim.unpack(kept["tally"])
            if set(figures) != set(vars(tally)):
                return
            vars(tally).update(figures)
            self.pgn.restore(kept["games"], kept["offset"])
        except (KeyError, ValueError, TypeError, AttributeError):
            return
        self.tally, self.saved, self.saved_at = tally, tally.count, time.time()

    def keep(self):
        """Writes the figures when games were added, while a match runs at most once a minute."""
        if self.store and self.tally.count != self.saved and self.tally.count == len(self.pgn.games) \
                and (time.time() - self.saved_at >= 60 or not self.open):
            self.saved, self.saved_at = self.tally.count, time.time()
            self.store.save(self.pgn.tail.path, self.pgn.done, tally=interim.pack(vars(self.tally)),
                            games=self.pgn.kept())

    def reset(self):
        self.open, self.total, self.first, self.llr = {}, None, None, None
        self.llr_curve, self.report_games, self.starts, self.lines = [], None, 0, 0
        self.problems, self.how = {}, {}

    def update(self):
        self.pgn.update()
        lines, restarted = self.log.read()
        if restarted:
            self.reset()
        for line in lines:
            self.lines += 1
            m = STARTED.match(line)
            if m:
                number, self.total = int(m.group(1)), int(m.group(2))
                self.open[number] = (m.group(3), m.group(4))
                if number == 1:
                    self.first = m.group(3)
                continue
            m = FINISHED.match(line)
            if m:
                self.open.pop(int(m.group(1)), None)
                how = analysis.ending([m.group(5)], None)
                self.how[how] = self.how.get(how, 0) + 1
                bad = analysis.problem(m.group(5))
                if bad:
                    engine = m.group(2) if bad[1] == "white" else m.group(3)
                    self.problems[(bad[0], engine)] = self.problems.get((bad[0], engine), 0) + 1
                continue
            if line.startswith("Indexing opening suite"):
                self.starts += 1
            m = re.match(r"^Games: (\d+), ", line)
            if m:
                self.report_games = int(m.group(1))
            m = re.match(r"^LLR: (-?[\d.]+)", line)
            if m:
                self.llr = float(m.group(1))
                if self.report_games:
                    self.llr_curve.append([self.report_games, self.llr])

    def load_json(self, name):
        try:
            with open(os.path.join(self.folder, name), encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def count(self):
        games = self.pgn.games
        info = self.load_json("run.json")
        first = "new" if info else self.first or (games[0]["tags"].get("White") if games else None)
        if not self.tally or self.tally.first != first or self.tally.count > len(games):
            self.tally = analysis.Tally(first)
        for game in games[self.tally.count:]:
            self.tally.add(game)
        self.keep()
        return info, first

    def pace(self, age, sprt):
        """Games per minute and the time left, from whatever the run has stored."""
        t, games = self.tally, self.tally.played
        rate = basis = None
        if len(t.ends) > 1 and t.ends[-1] > t.ends[0]:
            rate, basis = 60 * (len(t.ends) - 1) / (t.ends[-1] - t.ends[0]), Msg("Endzeiten der letzten Partien")
        elif age is not None:
            now = time.time()
            self.samples = [x for x in self.samples if now - x[0] < 1800 and x[1] <= games] + [(now, games)]
            if now - self.samples[0][0] >= 180 and games > self.samples[0][1]:
                rate = 60 * (games - self.samples[0][1]) / (now - self.samples[0][0])
                basis = Msg("von dieser Seite beobachtet")
            elif self.starts == 1 and age > 60 and games:
                rate, basis = 60 * games / age, Msg("seit dem Start von fastchess")
        elif games and self.starts == 1:
            try:  # sprt.py writes run.json when the run is created
                seconds_run = os.path.getmtime(self.pgn.tail.path) - os.path.getmtime(
                    os.path.join(self.folder, "run.json"))
                if seconds_run > 60:
                    rate, basis = 60 * games / seconds_run, Msg("Start bis letzte Partie")
            except OSError:
                pass
        out = {"per_minute": round(rate, 1) if rate else None, "basis": basis}
        total = self.total
        if rate and age is not None and total and total > games:
            out["remaining_minutes"] = round((total - games) / rate)
            out["end"] = round(time.time() + 60 * (total - games) / rate)
            out["at_latest"] = bool(sprt)
        return out

    def timing(self, cfg, age, sprt):
        """Time control, real start and end, and the measured seconds one game takes."""
        engines = (cfg or {}).get("engines") or [{}]
        tc = engines[0].get("limit", {}).get("tc", {})
        conc = (cfg or {}).get("concurrency")
        games = self.pgn.games
        resumed = self.starts > 1
        first = analysis.stamp(games[0]["tags"].get("GameStartTime")) if games else None
        last = self.tally.last_end
        try:  # sprt.py: run.json is written when the run is created, the PGN grows until the last game
            if not first:
                first = os.path.getmtime(os.path.join(self.folder, "run.json"))
            if not last and games:
                last = os.path.getmtime(self.pgn.tail.path)
        except OSError:
            pass
        per_minute = None
        ends = self.tally.ends
        if len(ends) > 20 and ends[-1] > ends[0]:
            per_minute = 60 * (len(ends) - 1) / (ends[-1] - ends[0])
        elif not resumed and first and last and last - first > 300 and age is None:
            per_minute = 60 * len(games) / (last - first)
        # Sides with different clocks are no measure for another test.
        same = len({json.dumps(e.get("limit", {}).get("tc"), sort_keys=True) for e in engines}) == 1
        return {"base": tc["time"] / 1000 if same and tc.get("time") else None, "inc": tc.get("increment", 0) / 1000,
                "concurrency": conc, "adjudication": bool(((cfg or {}).get("draw") or {}).get("enabled")),
                "started": first, "ended": last if age is None else None, "resumed": resumed,
                "seconds_per_game": conc * 60 / per_minute if conc and per_minute else None}

    def conditions(self, info, cfg):
        """[[label, value]] as far as the run's files say; file names without their folders."""
        rows = []
        engines = (cfg or {}).get("engines") or []
        if info:
            rows += [[Msg("Neu"), Msg("%s (Programm %s)", info.get("new"), str(info.get("new_sha256"))[:12])],
                     [Msg("Vergleich"), Msg("%s (Programm %s)", info.get("base"), str(info.get("base_sha256"))[:12])
                      if info.get("base_sha256") else str(info.get("base"))]]
        if info and (info.get("new_bench") or info.get("base_bench")):
            rows.append([Msg("Bench-Knoten"), Msg("neu %s, Vergleich %s", info.get("new_bench") or "–",
                                                  info.get("base_bench") or "–")])
        if info and info.get("opponents"):
            rows.append([Msg("Gegner"), ", ".join("%s: %s" % kv for kv in info["opponents"].items())])
        if info and info.get("ltc"):
            rows.append([Msg("Bestätigung bei langer Bedenkzeit"), info["ltc"]])
        if info and info.get("confirms"):
            rows.append([Msg("Bestätigt den Lauf"), info["confirms"]])
        if engines:
            limit = engines[0].get("limit", {})
            if limit.get("nodes"):
                rows.append([Msg("Feste Grenze"), Msg("%d Knoten je Zug (sagt nichts über das Tempo)", limit["nodes"])])
            if limit.get("plies"):
                rows.append([Msg("Feste Grenze"), Msg("Tiefe %d je Zug (sagt nichts über das Tempo)", limit["plies"])])
            clocks = [clock_text(e.get("limit", {}).get("tc", {})) for e in engines]
            if any(clocks):
                shown = clocks[0]
                if len(set(map(str, clocks))) > 1:  # the first engine has its own clock
                    other = next(i for i, c in enumerate(clocks) if str(c) != str(clocks[0]))
                    shown = Msg("%s: %s, %s: %s", engines[0].get("name"), clocks[0],
                                engines[other].get("name"), clocks[other])
                rows.append([Msg("Bedenkzeit"), shown])
            options = [{k: os.path.basename(v) for k, v in e.get("options", [])} for e in engines]
            for name in sorted(set().union(*options)):
                values = [o.get(name, "–") for o in options]
                rows.append([name, values[0] if len(set(values)) == 1 else " / ".join(
                    "%s: %s" % (e.get("name"), v) for e, v in zip(engines, values))])
        if cfg:
            opening = (cfg.get("opening") or {}).get("file")
            rows.append([Msg("Eröffnungen"), os.path.basename(opening) if opening else Msg("keine Datei (Buch der Engines)")])
            if cfg.get("concurrency"):
                rows.append([Msg("Gleichzeitige Partien"), str(cfg["concurrency"])])
            if (cfg.get("tb_adjudication") or {}).get("enabled"):
                rows.append([Msg("Tablebases"), Msg("Partien werden nach Syzygy gewertet")])
            if "draw" in cfg:
                rows.append([Msg("Vorzeitige Wertung"), adjudication_text(cfg.get("resign") or {}, cfg["draw"])])
            sprt = cfg.get("sprt") or {}
            if sprt.get("enabled"):
                rows.append([Msg("SPRT"), Msg("[%g, %g] normalisierte Elo, alpha %g, beta %g",
                                             sprt["elo0"], sprt["elo1"], sprt["alpha"], sprt["beta"])])
        return rows

    def health(self, data):
        """Speed, depth and failures of the program under test, for the engine dashboard."""
        name = self.tally.first
        search = next((e for e in data["search"] if e["engine"] == name), {})
        out = {k: search.get(k) for k in ("nps", "depth", "time_left", "latency_ms")}
        # Without a console output nobody knows whether a game ended badly.
        for kind in ("time", "crash", "stall", "illegal"):
            out[kind] = self.problems.get((kind, name), 0) if self.lines else None
        # What Go has too: time per move, length, the first mover's share and games cut short.
        colour, total = self.tally.color, sum(self.tally.wdl)
        length = data["breakdown"]["length"]
        how = dict(data["breakdown"]["how"])
        known = sum(how.values()) - how.get("unbekannt", 0)
        out.update(seconds=search.get("time"), length=length and length["mean"],
                   white=round(100 * (colour["white"][0] + colour["black"][2]) / total, 1) if total else None,
                   draws=round(100 * (colour["white"][1] + colour["black"][1]) / total, 1) if total else None,
                   adjudicated=round(100 * how.get("vorzeitig gewertet", 0) / total, 1) if total and known else None)
        out["cond"] = self.measured_under(name)
        return out

    def measured_under(self, name):
        """What speed and depth of the program `name` depend on, or None without a fastchess configuration."""
        cfg = self.load_json("state.json") or self.load_json("config.json")
        engines = (cfg or {}).get("engines") or []
        if not engines:
            return None
        engine = next((e for e in engines if e.get("name") == name), engines[0])
        limit = engine.get("limit", {})
        tc = limit.get("tc", {})
        threads = dict(engine.get("options", [])).get("Threads")
        return {"base": tc["time"] / 1000 if tc.get("time") else None, "inc": tc.get("increment", 0) / 1000,
                "move": tc["fixed_time"] / 1000 if tc.get("fixed_time") else None, "nodes": limit.get("nodes") or None,
                "depth": limit.get("plies") or None, "threads": int(threads) if str(threads).isdigit() else 1,
                "games": cfg.get("concurrency") or 1, "options": limiting(engine.get("options", []))}

    def versus(self):
        """[[opponent, wins, draws, losses]] of a match against other engines (sprt.py --opponent)."""
        names = (self.load_json("run.json") or {}).get("opponents")
        if not names:
            return []
        return [[names.get(other, other), *wdl] for other, wdl in sorted(self.tally.versus.items())]

    def naming(self):
        """{name in the PGN: name to show}. Against other engines the PGN says new, opp1, opp2."""
        info = self.load_json("run.json") or {}
        names = dict(info.get("opponents") or {})
        if names and info.get("new"):
            names["new"] = info["new"]
        return names

    def players(self):
        """Names in the match: those in the finished games and, set up by sprt.py, the other engines."""
        opponents = (self.load_json("run.json") or {}).get("opponents") or {}
        names = {g["tags"].get(c) for g in self.pgn.games for c in ("White", "Black")} - {None}
        return sorted(names | (set(opponents) | {"new"} if opponents else set()))

    def summary(self, age):
        """age: seconds fastchess has been running, None if it is not."""
        running = age is not None
        info, first = self.count()
        cfg = self.load_json("state.json") or self.load_json("config.json")
        games = self.pgn.games
        names = [first] if first else []
        for g in games[-2:]:
            names += [g["tags"].get(c) for c in ("White", "Black") if g["tags"].get(c) not in names]
        sprt = (cfg or {}).get("sprt") or {}
        out = {"id": self.key, "running": running, "engines": names, "total": self.total,
               "stats": self.tally.statistics(), "played": self.tally.played, "sprt": None,
               "live": []}
        if running:
            self.engine_log.update()
            out["live"] = [{"number": n, "white": w, "black": b, **(self.engine_log.state(n) or {})}
                           for n, (w, b) in sorted(self.open.items())]
        if info:
            out["new"], out["base"], out["tc"] = info.get("new"), info.get("base"), info.get("tc")
            out["title"], out["text"] = info.get("title"), info.get("text")
            new, base = info.get("new_rev") or {}, info.get("base_rev") or {}
            if new.get("commit") and base.get("commit") and new["commit"] != base["commit"]:
                out["code"] = {"new": new["commit"], "base": base["commit"],
                               "dirty": bool(new.get("dirty") or base.get("dirty"))}
        if sprt.get("enabled"):
            a, b = sprt["alpha"], sprt["beta"]
            out["sprt"] = {"elo0": sprt["elo0"], "elo1": sprt["elo1"], "llr": self.llr,
                           "lower": round(math.log(b / (1 - a)), 2), "upper": round(math.log((1 - b) / a), 2)}
        if out["total"] is None and (cfg or {}).get("rounds"):  # before fastchess names it
            out["total"] = analysis.planned_games(cfg)
        out["pace"] = self.pace(age, out["sprt"])
        out["problems"] = {"checked": self.lines > 0,
                           "list": [{"kind": k, "engine": e, "count": n}
                                    for (k, e), n in sorted(self.problems.items())]}
        out["conditions"] = self.conditions(info, cfg)
        out["timing"] = self.timing(cfg, age, out["sprt"])
        curve = analysis.thin(self.tally.curve)
        out["history"] = {"elo": curve, "llr": analysis.thin(self.llr_curve)}
        out["breakdown"] = self.tally.breakdown()
        out["striking"] = self.tally.striking()
        out["search"] = self.tally.engines()
        out["opponents"] = self.tally.opponents()
        out["cross"] = self.tally.crosstable()
        out["per_move"] = self.tally.per_move()
        out["names"] = (info or {}).get("opponents") or {}  # opp1, opp2 in the PGN stand for these
        # sprt.py's older PGN files carry no comments; the console output has the reasons.
        if self.how and sum(self.how.values()) > self.tally.how.get("unbekannt", 0) * 0.5 \
                and self.tally.how.get("unbekannt", 0) > sum(self.tally.how.values()) * 0.5:
            out["breakdown"]["how"] = sorted(self.how.items(), key=lambda kv: -kv[1])
        finished = []
        for i in range(len(games) - 1, max(-1, len(games) - 41), -1):
            t = games[i]["tags"]
            finished.append({"n": i, "white": t.get("White"), "black": t.get("Black"),
                             "result": t.get("Result"), "eco": t.get("ECO"), "opening": t.get("Opening")})
        out["finished"] = finished
        naming = self.naming()
        for row in out["live"] + finished + out["striking"]:
            for colour in ("white", "black"):
                row[colour] = naming.get(row[colour], row[colour])
        return out


def game_list(games):
    """One row per finished game, for the list with filters."""
    out = []
    for n, game in enumerate(games):
        t = game["tags"]
        how = analysis.ending(re.findall(r"\{([^}]*)\}", game["text"]), t.get("Termination"))
        out.append({"n": n, "white": t.get("White"), "black": t.get("Black"), "result": t.get("Result"),
                    "how": how, "opening": t.get("Opening"), "moves": (game["plies"] + 1) // 2})
    return out


def fastchess_processes(found):
    """{match folder: seconds running} of the running fastchess processes."""
    folders = {}
    for line in found.splitlines():
        parts = line.split(None, 1)
        if len(parts) < 2:
            continue
        cup = re.search(r"[\s/]cup\.py run (.+)/state\.json\s*$", parts[1])  # knockout and Swiss tournaments
        if not cup and not re.match(r"\S*fastchess ", parts[1]):
            continue
        clock = [int(x) for x in re.split("[-:]", parts[0])]
        age = sum(v * f for v, f in zip(reversed(clock), (1, 60, 3600, 86400)))
        if cup:
            folders[os.path.realpath(cup.group(1))] = age
            continue
        for pattern in (r"-config file=(\S+)", r"-pgnout (?:\S+=\S+ )*?file=(\S+)"):
            m = re.search(pattern, parts[1])
            # the single games of a knockout or Swiss tournament are part of its run
            if m and "%s.games%s" % (os.sep, os.sep) not in m.group(1):
                folders[os.path.realpath(os.path.dirname(m.group(1)))] = age
    return folders


SKIP = ("build", "src", "external", "docs", "tests", "vibe-logs", "syzygy", "lichess", "tools", "website", "web")


def epd_history(root):
    """The stored runs over test positions (epd/epd.py), oldest first per suite and limit."""
    try:
        with open(os.path.join(root, "epd_history.json"), encoding="utf-8") as f:
            entries = json.load(f)
        keys = ("suite", "limit", "label", "engine", "time", "solved", "positions")
        return sorted(({k: e[k] for k in keys} for e in entries), key=lambda e: (e["suite"], e["limit"], e["time"]))
    except (OSError, ValueError, KeyError, TypeError):
        return []


# A label like v1.2 or 0.3.1: what history.py stored before it noted releases itself
RELEASE = re.compile(r"v?\d+(\.\d+)+")


def version_history(root):
    """The versions measured by history/history.py series, oldest first."""
    try:
        with open(os.path.join(root, "versions.json"), encoding="utf-8") as f:
            keys = ("label", "elo", "error", "total", "games")
            return [{**{k: e[k] for k in keys}, "commit": e.get("commit"), "against": e.get("against"),
                     "release": e["release"] if "release" in e
                     else e["label"] if RELEASE.fullmatch(str(e["label"])) else None}
                    for e in json.load(f)]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def version_tests(versions, history):
    """Adds to each version the match folder that measured it: the newest one of series with its two commits."""
    found = {}
    for r in sorted(history, key=lambda r: r.get("changed", 0)):
        code = r.get("code") or {}
        if os.path.basename(r["id"]).startswith("version_"):
            found[code.get("new"), code.get("base")] = r["id"]
    for v in versions:
        v["id"] = found.get((v["commit"], v["against"])) if v["commit"] else None


def alive(pid):
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True
    except (OSError, TypeError, OverflowError):
        return False
    return True


def bisect_states(root, most=3):
    """The searches of history.py bisect in bisect*.json, the latest first: every commit between the good
    and the bad revision with what is known of it."""
    out = []
    files = sorted(glob.glob(os.path.join(glob.escape(root), "bisect*.json")), key=os.path.getmtime, reverse=True)
    for path in files:
        try:
            with open(path, encoding="utf-8") as f:
                state = json.load(f)
            commits, results = state["commits"], state["results"]
            known = [results.get(c["sha"]) for c in commits]
            # everything up to the latest good one is good, everything from the first bad one on is bad
            low = max((i for i, good in enumerate(known) if good is True), default=-1)
            high = next((i for i in range(low + 1, len(known)) if known[i] is False), len(known) - 1)
            found = high - low == 1
            running = not found and alive(state.get("pid"))
            rows = [{"sha": c["sha"], "subject": c["subject"], "tested": c["sha"] in results,
                     "status": "good" if i <= low else "culprit" if found and i == high
                     else "bad" if i >= high else "testing" if running and c["sha"] == state.get("testing")
                     else "open"} for i, c in enumerate(commits)]
            out.append({"good": state["good_name"], "bad": state["bad_name"], "running": running, "commits": rows,
                        "tested": sum(r["tested"] for r in rows), "left": 0 if found else high - low})
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return out[:most]


def limiting(options):
    """["name=value"] of the options an engine played with that change its speed or depth. Threads is
    counted on its own, and a file or folder is not a setting."""
    return sorted("%s=%s" % (name, value) for name, value in options
                  if name != "Threads" and not re.search(r"[/\\]", str(value)))


class Matches:
    """The running matches and the few most recently changed others; all of them for the archive."""

    def __init__(self, root, cache=None, max_age_days=3, others=3):
        self.root, self.max_age, self.others = os.path.realpath(root), max_age_days * 86400, others
        self.runs, self.scanned, self.old = {}, 0, {}
        self.waiting = []  # runs set up with "sprt.py start --dry-run", not started yet
        self.cache_file, self.cache = cache, {}
        # ME-1087: beside the cache, what was read of each games file
        self.store = interim.Store(os.path.join(os.path.dirname(os.path.abspath(cache)), "games")) if cache else None
        if cache:
            try:
                with open(cache, encoding="utf-8") as f:
                    self.cache = json.load(f)
            except (OSError, ValueError):
                pass

    def make(self, folder, running=False):
        """running: also a match that has not finished its first game."""
        for pgn, log in (("games.pgn", "output.txt"), ("match.pgn", "match.log")):
            path = os.path.join(folder, pgn)
            if os.path.isfile(path) and (running or os.path.getsize(path)):
                return Run(os.path.relpath(folder, self.root), folder, path, os.path.join(folder, log), self.store)
        return None

    def find(self):
        """{folder: time of the last game} of every match, at most four levels below the test folder."""
        found, waiting = {}, []

        def walk(folder, depth):
            try:
                entries = list(os.scandir(folder))
            except OSError:
                return
            for e in entries:
                if e.name in ("match.pgn", "games.pgn") and e.stat().st_size:
                    found[folder] = e.stat().st_mtime
                elif depth and e.is_dir(follow_symlinks=False) and not e.name.startswith(".") and e.name not in SKIP:
                    walk(e.path, depth - 1)
                elif e.name == "run.json" and time.time() - e.stat().st_mtime < 7 * 86400:
                    waiting.append(folder)
        walk(self.root, 4)
        import gorun  # imports this module
        self.waiting = sorted((self.prepared(f) for f in waiting if f not in found and "fehlstart" not in f.lower()
                               and not gorun.first_event(os.path.join(f, gorun.FILE))), key=lambda r: r["created"])
        return found

    def prepared(self, folder):
        try:
            with open(os.path.join(folder, "run.json"), encoding="utf-8") as f:
                info = json.load(f)
            created = os.path.getmtime(os.path.join(folder, "run.json"))
        except (OSError, ValueError):
            info, created = {}, 0
        go = None
        if isinstance(info.get("sigo"), list) and all(isinstance(w, str) for w in info["sigo"]):
            go = gomatch.planned(info)
        return {"id": os.path.relpath(folder, self.root), "created": created, "go": go,
                "title": info.get("title"), "text": info.get("text")}

    def state(self, processes, now_measuring):
        folders = {f: age for f, age in fastchess_processes(processes).items() if f.startswith(self.root + os.sep)}
        if time.time() - self.scanned > 60:
            self.scanned = time.time()
            found = self.find()
            recent = sorted((f for f in found if time.time() - found[f] < self.max_age
                             and "spsa" not in f.lower() and "fehlstart" not in f.lower()),
                            key=found.get, reverse=True)[:self.others]
            keep = set(recent) | set(folders)
            for key, run in list(self.runs.items()):
                if run.folder not in keep:
                    del self.runs[key]
        else:
            keep = set(folders)
        for folder in keep:
            key = os.path.relpath(folder, self.root)
            # Reading a whole old match is work; it waits while the speed is being measured.
            if key not in self.runs and (folder in folders or not now_measuring):
                run = self.make(folder, folder in folders)
                if run:
                    self.runs[key] = run
        out = []
        for run in list(self.runs.values()):
            run.update()
            data = run.summary(folders.get(run.folder))
            try:
                data["changed"] = os.path.getmtime(run.pgn.tail.path)
            except OSError:
                continue
            out.append(data)
        out.sort(key=lambda r: (not r["running"], -r["changed"]))
        return out

    def get(self, key):
        """A run by its key, loaded on demand for the archive; None if there is no such match."""
        if key in self.runs:
            return self.runs[key]
        if key not in self.old:
            folder = next((f for f in self.find() if os.path.relpath(f, self.root) == key), None)
            run = folder and self.make(folder)
            if not run:
                return None
            while len(self.old) >= 2:
                del self.old[next(iter(self.old))]
            self.old[key] = run
        self.old[key].update()
        return self.old[key]

    def archive(self, now_measuring):
        """One line per match ever stored below the test folder. Figures are kept until the file changes."""
        out, changed = [], False
        for folder, stamp in sorted(self.find().items(), key=lambda kv: -kv[1]):
            key = os.path.relpath(folder, self.root)
            entry = self.cache.get(key)
            if not entry or entry.get("changed") != stamp or "timing" not in entry or "players" not in entry \
                    or "options" not in (entry.get("health", {}).get("cond") or {"options": 0}) \
                    or "cond" not in entry.get("health", {}) or "code" not in entry \
                    or len(entry.get("engines") or ()) > 2 and "played" not in entry:
                if now_measuring:
                    out.append({"id": key, "changed": stamp, "pending": True})
                    continue
                run = self.runs.get(key) or self.make(folder)  # a loaded match reads only what is new
                if not run:
                    continue
                run.update()
                data = run.summary(None)
                entry = {"id": key, "changed": stamp, "engines": data["engines"], "new": data.get("new"), "played": data.get("played"),
                         "title": data.get("title"), "timing": data["timing"], "total": data["total"],
                         "base": data.get("base"), "sprt": data["sprt"], "code": data.get("code"),
                         "stats": data["stats"],
                         "health": run.health(data), "versus": run.versus(), "players": run.players()}
                self.cache[key], changed = entry, True
            out.append(entry)
        if changed and self.cache_file:
            with open(self.cache_file, "w", encoding="utf-8") as f:
                json.dump(self.cache, f)
        return out


STATS = re.compile(r"\(engine_wrapper\.py:\d+\) INFO (Source|Evaluation|Depth|Nodes|Speed|Pv): (.*)$")


class Bot:
    """The current game of the Lichess bot, from the bot's own debug log. No request leaves this machine."""

    def __init__(self, log, account=""):
        self.tail, self.account = Tail(log, last_bytes=12_000_000), account.lower()
        self.reset()

    def reset(self):
        self.games, self.current, self.stats = {}, None, None
        self.cache = (None, [], None)

    def game(self, key):
        return self.games.setdefault(key, {"id": key, "moves": [], "info": {}, "over": False, "curve": {}})

    def update(self):
        lines, restarted = self.tail.read()
        if restarted:
            self.reset()
        for line in lines:
            try:
                self.line(line)
            except (ValueError, SyntaxError, KeyError, TypeError, IndexError):
                pass
        for key in list(self.games)[:-3]:
            if key != self.current:
                del self.games[key]

    def stamp(self, line):
        return time.mktime(time.strptime(line[:19], "%Y-%m-%d %H:%M:%S")) + int(line[20:23]) / 1000

    def line(self, line):
        if " Initial state: {" in line:
            d = ast.literal_eval(line[line.index("{"):])
            self.current = d["id"]
            g = self.game(d["id"])
            g["info"], g["fen"] = d, d.get("initialFen", "startpos")
            self.state(g, d["state"], line)
        elif " Game state: {" in line and self.current:
            self.state(self.game(self.current), ast.literal_eval(line[line.index("{"):]), line)
        elif " Searching for wtime " in line:
            self.current = line.split()[-1]
        elif "(engine_wrapper.py" in line and self.current:
            m = STATS.search(line)
            if not m:
                return
            what, value = m.groups()
            if what == "Source":
                self.stats = {"source": value}
                return
            if self.stats is None:
                return
            # A move without a search (ponder hit, book) keeps the figures of the last search.
            self.stats[what.lower()] = value
            self.game(self.current)["own"] = self.stats
            if what == "Pv":
                    self.point(self.game(self.current), value)
        elif " Game over" in line and self.current:
            self.game(self.current)["over"] = True

    def point(self, g, pv):
        """Puts the engine's score on the evaluation curve; the variation starts with its move number."""
        m = re.match(r"(\d+)\.(\.\.)?", pv)
        score = self.stats.get("evaluation")
        if not m or score is None:
            return
        ply = (int(m.group(1)) - 1) * 2 + (2 if m.group(2) else 1)
        g["curve"][ply] = score

    def state(self, g, s, line):
        g["moves"] = s["moves"].split()
        g["clock"] = {"w": s["wtime"] / 1000, "b": s["btime"] / 1000, "at": self.stamp(line)}
        g["status"], g["winner"] = s["status"], s.get("winner")
        if s["status"] not in ("started", "created"):
            g["over"] = True

    def positions(self, g):
        key, plies, board = self.cache
        fen = g.get("fen", "startpos")
        same = key == (g["id"], fen) and len(plies) - 1 <= len(g["moves"]) and \
            all(plies[i + 1]["uci"] == g["moves"][i] for i in range(len(plies) - 1))
        if not same:
            board = chessmini.Board(chessmini.START if fen == "startpos" else fen)
            plies = [{"fen": board.fen()}]
        for uci in g["moves"][len(plies) - 1:]:
            move = board.from_uci(uci)
            san = board.san(move)
            board = board.after(move)
            plies.append({"uci": uci, "san": san, "fen": board.fen(),
                          "lm": chessmini.name(move[0]) + chessmini.name(move[1])})
        self.cache = ((g["id"], fen), plies, board)
        return plies

    def state_json(self):
        self.update()
        g = self.games.get(self.current)
        if not g or "clock" not in g:
            return None
        info = g["info"]
        players = {c: {k: info.get(c, {}).get(k) for k in ("name", "title", "rating")} for c in ("white", "black")}
        black = str(info.get("black", {}).get("id", "")).lower() == self.account
        clock = info.get("clock") or {}
        sign = -1 if black else 1

        def white_view(text):
            if text.startswith("#"):
                return {"mate": sign * int(text[1:])}
            return {"score": sign * float(text)}

        try:
            plies = self.positions(g)
        except (ValueError, IndexError):
            return None
        return {"id": g["id"], "players": players, "own": "black" if black else "white",
                "speed": info.get("speed"), "rated": info.get("rated"),
                "tc": [clock.get("initial", 0) / 1000, clock.get("increment", 0) / 1000],
                "over": g["over"], "status": g.get("status"), "winner": g.get("winner"),
                "clock": {"w": g["clock"]["w"], "b": g["clock"]["b"],
                          "age": max(0, round(time.time() - g["clock"]["at"], 1))},
                "plies": [{k: p[k] for k in ("san", "lm", "fen") if k in p} for p in plies],
                "search": g.get("own"),
                "curve": [dict(white_view(v), ply=k) for k, v in sorted(g["curve"].items())]}
