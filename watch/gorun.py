"""Go matches of sigo-match (the program of SiGo), read from its event file (--events, NDJSON).

A run is a folder with an events.ndjson that begins with a "start" event of sigo-match. Everything is
read only, and only file growth. A file that is appended to again (resume with --state) goes on."""

import json
import os
import re
import sys
import time

import analysis
import machine
import sources
import strength
import tournament
from i18n import Msg

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sprt"))
import gomatch  # noqa: E402

FILE = "events.ndjson"
# Moves are most of the file; they are picked out by a pattern, not parsed as JSON.
MOVE = re.compile(r'^\{"type":"move","game":(\d+),"ply":(\d+),(?:"color":"([bw])","move":"(\w+)"(?:,"seconds":([\d.]+)(?:,"visits":(\d+))?)?)?')
COLUMNS = "ABCDEFGHJKLMNOPQRSTUVWXYZ"  # as in GTP: no "I"
MARGIN = re.compile(r"^([BW])\+(\d+(?:\.\d+)?)$")


def position(size, moves):
    """The last of positions(): the board after all moves."""
    for out in positions(size, moves):
        pass
    return out


def positions(size, moves):
    """The empty board and the board after each of the moves [(colour "b" or "w", vertex such as "C3" or
    "pass")]: its rows from the top ("." empty, "b", "w") and how many stones each colour has captured.
    A group without liberties is taken off, first the other side's, then the mover's own (suicide,
    where the rules allow it)."""
    stones, captured = {}, {"b": 0, "w": 0}

    def board():
        return ["".join(stones.get((x, y), ".") for x in range(size)) for y in range(size)], dict(captured)

    def around(x, y):
        return [(a, b) for a, b in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                if 0 <= a < size and 0 <= b < size]

    def dead(point):
        """The group of a point if it has no liberty, else nothing."""
        group, open_ = {point}, [point]
        while open_:
            for n in around(*open_.pop()):
                if n not in stones:
                    return ()
                if stones[n] == stones[point] and n not in group:
                    group.add(n)
                    open_.append(n)
        return group

    yield board()
    for colour, vertex in moves:
        at = point(size, vertex)
        if not at:
            yield board()  # a pass
            continue
        stones[at] = colour
        for n in around(*at):
            if stones.get(n) not in (None, colour):
                taken = dead(n)
                captured[colour] += len(taken)
                for p in taken:
                    del stones[p]
        taken = dead(at)
        captured["w" if colour == "b" else "b"] += len(taken)
        for p in taken:
            del stones[p]
        yield board()


def point(size, vertex):
    """(column from the left, row from the top) of a vertex; None for "pass" and what is not on the board."""
    x, row = COLUMNS.find(vertex[:1].upper()), vertex[1:]
    if not (0 <= x < size and row.isdigit() and 1 <= int(row) <= size):
        return None
    return x, size - int(row)


def first_event(path):
    """The "start" event at the head of a file, or None if this is not sigo-match's."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            event = json.loads(f.readline(100_000))
        if event.get("type") == "start" and isinstance(event.get("engines"), list):
            return event
    except (OSError, ValueError, AttributeError):
        pass
    return None


def processes(found):
    """The event files named by the running sigo-match processes, as given on their command lines."""
    out = []
    for line in found.splitlines():
        parts = line.split(None, 1)
        if len(parts) < 2 or not re.match(r"(?:\S*/)?" + machine.SIGO_MATCH + r"\s", parts[1]):
            continue
        m = re.search(r"\s--events[ =](\S+)", parts[1])
        if m:
            out.append(m.group(1))
    return out


def writes(arguments, path, age):
    """Whether one of these --events arguments names this file. A relative name does not say from which
    folder it is meant; a bare file name fits every run, so then only a file written lately counts."""
    for name in arguments:
        if os.path.isabs(name):
            if os.path.realpath(name) == path:
                return True
            continue
        parts = os.path.normpath(name).split(os.sep)
        while parts and parts[0] == "..":
            parts.pop(0)
        if parts and path.endswith(os.sep + os.sep.join(parts)) and (len(parts) > 1 or age < 900):
            return True
    return False


OWN = {"neu", "alt"}  # the names sigo-match gives to --new and --base


class GoRun:
    def __init__(self, key, folder):
        self.key, self.folder = key, folder
        self.path = os.path.join(folder, FILE)
        self.tail = sources.Tail(self.path)
        self.reset({})

    def reset(self, start):
        self.start = start
        self.games, self.open = {}, {}  # number -> game_end event; number -> game_start event
        self.stats, self.curve, self.verdict = {}, [], None
        self.clock = {}  # engine -> [moves timed, seconds in all, longest, moves with visits, visits, their seconds]

    def update(self):
        lines, restarted = self.tail.read()
        if restarted:
            self.reset({})
        for line in lines:
            m = MOVE.match(line)
            if m:
                game = self.open.get(int(m.group(1)))
                if game:
                    game["moves"] = int(m.group(2))
                    if m.group(3):
                        game["played"].append((m.group(3), m.group(4)))
                    if m.group(5):
                        engine = game["black" if m.group(3) == "b" else "white"]
                        clock = self.clock.setdefault(engine, [0, 0.0, 0.0, 0, 0, 0.0])
                        seconds = float(m.group(5))
                        clock[0], clock[1], clock[2] = clock[0] + 1, clock[1] + seconds, max(clock[2], seconds)
                        if m.group(6):  # what the search said, sigo-match with ME-1068
                            clock[3], clock[4], clock[5] = clock[3] + 1, clock[4] + int(m.group(6)), clock[5] + seconds
                continue
            try:
                self.event(json.loads(line))
            except (ValueError, KeyError, TypeError, AttributeError):
                pass  # an unknown or cut line

    def event(self, event):
        kind = event.get("type")
        if kind == "start":
            if not event.get("resumed_pairs"):
                self.reset(event)  # a new match in the same file
            self.start, self.open, self.verdict = event, {}, None  # games cut off are played again
        elif kind == "game_start":
            opening = event.get("opening") or []  # played in turns, Black first
            self.open[event["game"]] = {"number": event["game"], "black": event["black"], "white": event["white"],
                                        "moves": len(opening),
                                        "played": [("bw"[i % 2], str(v)) for i, v in enumerate(opening)]}
        elif kind == "game_end":
            self.open.pop(event["game"], None)
            self.games[event["game"]] = {"number": event["game"], "black": event["black"], "white": event["white"],
                                         "result": event["result"], "winner": event["winner"],
                                         "moves": event.get("moves")}
        elif kind == "stats":
            self.stats[(event["first"], event["second"])] = event
            if len(self.start.get("engines", ())) == 2:
                self.curve.append([event["games"], event["llr"]])
        elif kind == "finished":
            self.open, self.verdict = {}, event.get("verdict", "none")

    def live(self, number):
        """A game being played, with its board if the size of the board is known."""
        game = self.open[number]
        out = {k: game[k] for k in ("number", "black", "white", "moves")}
        size = self.start.get("size")
        if isinstance(size, int) and 2 <= size <= len(COLUMNS):
            out["board"], out["captured"] = position(size, game["played"])
            if game["played"]:
                colour, vertex = game["played"][-1]
                out["last"] = {"color": colour, "move": vertex, "point": point(size, vertex)}
        return out

    def pace_of_games(self):
        """Seconds one game takes, both sides together, from the measured moves; None before the first
        move. Without a finished game a game is taken to have as many moves as the board has points."""
        timed = sum(c[0] for c in self.clock.values())
        if not timed:
            return None
        lengths = [g["moves"] for g in self.games.values() if g.get("moves")]
        size = self.start.get("size")
        moves = sum(lengths) / len(lengths) if lengths else (size if isinstance(size, int) else 9) ** 2
        return sum(c[1] for c in self.clock.values()) / timed * moves

    def latest(self, count=20):
        """The latest finished games for the tournament page, in the form of the chess ones."""
        return [{"n": n, "white": g["black"], "black": g["white"], "result": g["result"]}
                for n, g in list(self.games.items())[::-1][:count]]

    def sgf(self, number=None):
        """The records sigo-match (or gocup.py) saved in sgf/: all as one SGF collection, or one game."""
        folder = os.path.join(self.folder, "sgf")
        try:
            names = ["%06d.sgf" % number] if number is not None else \
                sorted(n for n in os.listdir(folder) if n.endswith(".sgf"))
        except OSError:
            return None
        out = []
        for name in names:
            try:
                with open(os.path.join(folder, name), "rb") as f:
                    out.append(f.read().rstrip(b"\n") + b"\n")
            except OSError:
                return None
        return b"".join(out) or None

    def run_info(self):
        try:
            with open(os.path.join(self.folder, "run.json"), encoding="utf-8") as f:
                info = json.load(f)
            return info if isinstance(info, dict) else {}
        except (OSError, ValueError):
            return {}

    def expected_end(self):
        """When the last game is likely to end, from the pace since the start; None if that is unknown."""
        info, summary = self.run_info(), self.summary(True)
        started, played, total = info.get("started"), summary["played"], summary["total"]
        new = played - info.get("games_before", 0)
        if not started or not total or new <= 0 or total <= played or time.time() <= started:
            return None
        return time.time() + (total - played) * (time.time() - started) / new

    def rows(self):
        """The finished games for the list of the replay."""
        return [{"n": n, "white": g["white"], "black": g["black"], "result": g["result"]}
                for n, g in sorted(self.games.items())]

    def replay(self, number):
        """A finished game move by move, read from the file again; None if there is no such game."""
        size = self.start.get("size")
        if number not in self.games or not (isinstance(size, int) and 2 <= size <= len(COLUMNS)):
            return None
        moves, played, rates = [], False, {}  # rates: ply -> win rate of Black in %
        mark = re.compile(r'^\{"type":"(?:game_start|move|game_end)","game":%d,' % number)
        try:
            with open(self.path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if not mark.match(line):
                        continue
                    try:
                        event = json.loads(line)
                        if event["type"] == "game_start":  # again after a resume: from the start
                            moves = [("bw"[i % 2], str(v), None) for i, v in enumerate(event.get("opening") or [])]
                            rates = {}
                        elif event["type"] == "move":
                            moves.append((event["color"], str(event["move"]), event.get("seconds")))
                            rate = event.get("winrate")  # of the side that moved, 0 to 1
                            if isinstance(rate, (int, float)) and 0 <= rate <= 1:
                                rates[len(moves)] = round(100 * (rate if event["color"] == "b" else 1 - rate), 1)
                        else:
                            played = True
                    except (ValueError, KeyError, TypeError):
                        pass
        except OSError:
            return None
        if not played:
            return None
        game = self.games[number]
        plies = []
        for i, (rows, captured) in enumerate(positions(size, [m[:2] for m in moves])):
            ply = {"board": rows, "captured": captured}
            if i:
                colour, vertex, seconds = moves[i - 1]
                ply.update(last={"color": colour, "move": vertex, "point": point(size, vertex)}, time=seconds)
                if i in rates:
                    ply["winrate"] = rates[i]
            plies.append(ply)
        return {"go": True, "size": size, "plies": plies,
                "tags": {"White": game["white"], "Black": game["black"], "Result": game["result"]}}

    def title(self):
        try:
            with open(os.path.join(self.folder, "run.json"), encoding="utf-8") as f:
                title = json.load(f).get("title")
        except (OSError, ValueError, AttributeError):
            title = None
        return title or os.path.basename(self.key) or os.path.basename(self.folder)

    def seeds(self):
        """How many of the first engines are the seeds of a gauntlet; 0 in any other match."""
        return (self.start.get("seeds") or 1) if self.start.get("tournament") == "gauntlet" else 0

    def planned(self):
        """What the "start" event says beforehand; sigo-match before 0.6.1 says none of it."""
        sprt = self.start.get("sprt")
        if sprt:
            sprt = {k: sprt.get(k) for k in ("elo0", "elo1", "alpha", "beta", "lower", "upper")}
        return {"total": self.start.get("games"), "time": self.start.get("time"), "sprt": sprt,
                "no_sprt": "sprt" in self.start and not sprt, "kind": self.start.get("tournament")}

    def standings(self):
        """The table of tournament.table for this match. Black moves first. Added to each player and
        cell: "margin", the average lead in points over the games that were counted to the end."""
        names = self.start.get("engines") or []
        games, leads = [], {}
        for number in sorted(self.games):
            g = self.games[number]
            result = {"b": "1-0", "w": "0-1"}.get(g["winner"], "1/2-1/2")
            games.append((g["black"], g["white"], result))
            m = MARGIN.match(g["result"])
            if m or g["result"] == "0":
                lead = 0.0 if not m else float(m.group(2)) * (1 if m.group(1) == "B" else -1)
                leads.setdefault((g["black"], g["white"]), []).append(lead)
                leads.setdefault((g["white"], g["black"]), []).append(-lead)
        out = tournament.table(games, names, by_score=True, seed=names[:self.seeds()])

        def average(values):
            return round(sum(values) / len(values), 1) if values else None

        for player in out["players"]:
            player["name"] = player["id"]
            player["margin"] = average([x for (a, _), v in leads.items() if a == player["id"] for x in v])
        for row, cells in zip(out["players"], out["cells"]):
            for other, cell in zip(out["players"], cells):
                if cell:
                    cell["margin"] = average(leads.get((row["id"], other["id"]), []))
        return out

    def counted(self, first, second, s):
        """The figures of a pairing with the games whose pair is not complete added to wins, draws and losses:
        the "stats" event of sigo-match counts complete pairs only (games 1 and 2, 3 and 4, ...)."""
        alone = [g for n, g in self.games.items() if n - 1 + 2 * (n % 2) not in self.games
                 and (g["black"], g["white"]) in ((first, second), (second, first))]
        games = sum((g["black"], g["white"]) in ((first, second), (second, first)) for g in self.games.values())
        # Only games beyond those of the event: else its figures already hold them.
        if first == second or not alone or games <= s.get("games", 0):
            return s
        wins = sum(g["winner"] == ("b" if g["black"] == first else "w") for g in alone)
        losses = sum(g["winner"] == ("b" if g["black"] == second else "w") for g in alone)
        return {**s, "games": s.get("games", 0) + len(alone), "wins": s.get("wins", 0) + wins,
                "losses": s.get("losses", 0) + losses, "draws": s.get("draws", 0) + len(alone) - wins - losses}

    def health(self):
        """Per engine of the match: finished games, losses on time and by failure, time per move, and what
        the engine dashboard compares: the conditions, the length of the games and the search."""
        out = []
        size, times = self.start.get("size"), self.start.get("time")
        for index, name in enumerate(self.start.get("engines") or []):
            games = [g for g in self.games.values() if name in (g["black"], g["white"])]
            lost = [g["result"][-2:] for g in games if g["winner"] != ("b" if g["black"] == name else "w")]
            moves, seconds, longest, searched, visits, spent = self.clock.get(name, (0, 0.0, 0.0, 0, 0, 0.0))
            lengths = [g["moves"] for g in games if g.get("moves")]
            time_control = times[index] if isinstance(times, list) and index < len(times) else None
            if games or moves:
                out.append({"engine": name, "games": len(games), "time": lost.count("+T"), "failure": lost.count("+F"),
                            "seconds": round(seconds / moves, 3) if moves else None,
                            "longest": round(longest, 3) if moves else None,
                            "length": round(sum(lengths) / len(lengths), 1) if lengths else None,
                            "visits": round(visits / searched) if searched else None,
                            "per_second": round(visits / spent) if spent else None,
                            # the engine a match is about: --new, or the first one named
                            "first": index == 0, "cond": {"size": size, "time": time_control}})
        return out

    def figures(self):
        """What chess has too, over the finished games of the match; None before the first. black and
        draws, resigned: shares in %. seconds: per move, both engines."""
        games = list(self.games.values())
        if not games:
            return None
        lengths = [g["moves"] for g in games if g.get("moves")]
        timed = sum(c[0] for c in self.clock.values())

        def share(wanted):
            return round(100 * sum(map(wanted, games)) / len(games), 1)

        return {"games": len(games), "seconds": round(sum(c[1] for c in self.clock.values()) / timed, 3) if timed else None,
                "length": round(sum(lengths) / len(lengths), 1) if lengths else None,
                "black": share(lambda g: g["winner"] == "b"), "draws": share(lambda g: g["winner"] not in ("b", "w")),
                "resigned": share(lambda g: g["result"].endswith("+R"))}

    def versus(self):
        """Per pairing of engines the result so far, without the tests of "neu" against "alt" (--new and
        --base), which are SPRT matches and not opponents."""
        out = []
        for (first, second), s in sorted(self.stats.items()):
            s = self.counted(first, second, s)
            games = s.get("games", 0)
            if {first, second} <= OWN or not games:
                continue
            score = (s.get("wins", 0) + s.get("draws", 0) / 2) / games
            sure = 0 < score < 1  # no Elo if every point went one way
            out.append({"engine": first, "opponent": second, "games": games, "wins": s.get("wins", 0),
                        "draws": s.get("draws", 0), "losses": s.get("losses", 0), "score": round(100 * score, 1),
                        "elo": round(s["elo"], 1) if sure else None,
                        "error": round(s["margin"], 1) if sure else None})
        return out

    def rated(self):
        """{(white, black, result): games} for the rating list. "neu" and "alt" do not say which program
        played, so their games do not count."""
        out = {}
        for g in self.games.values():
            if g["black"] != g["white"] and not {g["black"], g["white"]} & OWN:
                key = (g["white"], g["black"], {"w": "1-0", "b": "0-1"}.get(g["winner"], "1/2-1/2"))
                out[key] = out.get(key, 0) + 1
        return out

    def summary(self, running):
        names = self.start.get("engines") or []
        duel = None
        if len(names) == 2 and self.stats:
            s = self.stats.get((names[0], names[1]))
            if s:
                s = self.counted(names[0], names[1], s)
                duel = {k: s.get(k) for k in ("games", "wins", "losses", "draws", "elo", "margin", "los", "llr", "pairs")}
        problems = {}
        for g in self.games.values():
            kind = g["result"][-2:]
            if kind in ("+F", "+T"):  # failure of an engine, time forfeit: the loser's fault
                loser = g["white"] if g["winner"] == "b" else g["black"]
                problems[(kind[1], loser)] = problems.get((kind[1], loser), 0) + 1
        try:
            changed = os.path.getmtime(self.path)
        except OSError:
            changed = 0
        # A resumed run has the pairs of earlier runs in its figures, also without their games here.
        stored = sum(s.get("games", 0) for s in self.stats.values())
        return {"id": self.key, "title": self.title(), "running": running, "changed": changed, "engines": names,
                "size": self.start.get("size"), "komi": self.start.get("komi"), "rules": self.start.get("rules"),
                "played": max(len(self.games), stored), "verdict": self.verdict, "duel": duel, **self.planned(),
                "curve": analysis.thin(self.curve),
                "live": [self.live(n) for n in sorted(self.open)] if running else [],
                "recent": [self.games[n] for n in sorted(self.games, reverse=True)[:10]],
                "players": self.standings()["players"],
                "problems": [{"kind": k, "engine": e, "count": n} for (k, e), n in sorted(problems.items())]}


class GoMatches:
    """The Go matches below the test folder."""

    def __init__(self, root, max_age_days=3, others=3):
        self.root, self.max_age, self.others = os.path.realpath(root), max_age_days * 86400, others
        self.runs, self.found, self.scanned, self.sizes = {}, {}, 0, {}

    def find(self):
        """{key: (folder, start event, time of the last event)}, at most four levels below the folder."""
        if time.time() - self.scanned < 30:
            return self.found
        found = {}

        def walk(folder, depth):
            try:
                entries = list(os.scandir(folder))
            except OSError:
                return
            for e in entries:
                if e.name == FILE:
                    start = first_event(e.path)
                    if start:
                        found[os.path.relpath(folder, self.root)] = (folder, start, e.stat().st_mtime)
                elif depth and e.is_dir(follow_symlinks=False) and not e.name.startswith(".") \
                        and e.name not in sources.SKIP:
                    walk(e.path, depth - 1)

        walk(self.root, 4)
        self.found, self.scanned = found, time.time()
        return found

    def get(self, key):
        """A run by its key, read up to now; None if there is no such match."""
        entry = self.find().get(key)
        if not entry:
            return None
        if key not in self.runs:
            self.runs[key] = GoRun(key, entry[0])
        self.runs[key].update()
        return self.runs[key]

    def running(self, found_processes):
        arguments, out = processes(found_processes), set()
        for key, (folder, _, _) in self.find().items():
            path = os.path.join(folder, FILE)
            try:
                age = time.time() - os.path.getmtime(path)
            except OSError:
                continue
            # Started by gomatch.py (its pid file), or by hand with --events on the command line.
            if writes(arguments, path, age) or os.path.isfile(os.path.join(folder, "pid")) \
                    and gomatch.running_pid(folder):
                run = self.get(key)
                if run.verdict is None:
                    out.add(key)
        return out

    def plan_rows(self, running, measuring):
        """The matches as the queue (queueplan.plan) knows runs: progress, and the pace since the start."""
        out = []
        for key, (folder, _, changed) in self.find().items():
            run = self.runs.get(key) if measuring and key not in running else self.get(key)
            if not run or "fehlstart" in key.lower():
                continue
            summary = run.summary(key in running)
            played, total = summary["played"], summary["total"]
            try:
                with open(os.path.join(folder, "run.json"), encoding="utf-8") as f:
                    info = json.load(f)
                started, before = info.get("started"), info.get("games_before", 0)
            except (OSError, ValueError, AttributeError):
                info, started, before = {}, None, 0
            pace, timing = {}, {"started": started, "ended": changed, "resumed": bool(before)}
            new = played - before
            if key in running and started and new > 0 and time.time() > started:
                rate = new / (time.time() - started) * 60
                pace = {"per_minute": round(rate, 2), "basis": Msg("seit dem Start"),
                        "remaining_minutes": max(0, total - played) / rate if total else None}
            out.append({"id": key, "title": info.get("title") or summary["title"], "text": info.get("text"),
                        "running": key in running, "changed": changed, "played": played, "total": total,
                        "stats": {"games": played}, "verdict": run.verdict, "pace": pace, "timing": timing,
                        "go": True, "size": run.start.get("size"), "per_game": run.pace_of_games(),
                        "concurrency": gomatch.planned(info)["concurrency"] if info.get("sigo") else None,
                        "sprt_on": bool(run.start.get("sprt"))})
        return out

    def every(self, measuring):
        """(key, run, time of the last event) of every match, oldest first. Nothing is read anew while the
        speed is being measured."""
        for key, (_, _, changed) in sorted(self.find().items(), key=lambda kv: kv[1][2]):
            run = self.runs.get(key) if measuring else self.get(key)
            if run and "fehlstart" not in key.lower():
                yield key, run, changed

    def board(self, measuring):
        """For the dashboard: the engines and the opponents of every match, oldest first, and the games
        for the rating list as (event file, time, counted results)."""
        engines, opponents, rated, matches = [], [], [], []
        for key, run, changed in self.every(measuring):
            head = {"id": key, "title": run.title(), "date": changed}
            engines += [{**head, **row} for row in run.health()]
            opponents += [{**head, **row} for row in run.versus()]
            figures = run.figures()
            if figures:
                matches.append({**head, **figures})
            games = run.rated()
            if games:
                rated.append((run.path, changed, games))
        return {"engines": engines, "opponents": opponents, "matches": matches}, rated

    def last(self, running, measuring, count=3):
        """WATCH-52: the latest matches that are not running, however old, newest first."""
        out = []
        for key, (_, _, changed) in sorted(self.find().items(), key=lambda kv: kv[1][2], reverse=True):
            if key in running or "fehlstart" in key.lower():
                continue
            run = self.runs.get(key) if measuring else self.get(key)
            if run:
                summary = run.summary(False)
                out.append({k: summary.get(k) for k in ("id", "title", "changed", "verdict", "sprt", "duel", "engines", "kind",
                                                     "played", "total", "no_sprt")})
                if len(out) == count:
                    break
        return out

    def strength(self, reference, running, measuring):
        """DASH-18: how strong the engine under test is, the first engine of a match. With the rating of
        an opponent known (reference: name in lower case -> rating) as for chess; else the newest
        difference to the opponent it played most, marked by "against". Running matches do not count,
        nor do tests of "neu" against "alt". None without such a match."""
        rated, apart = [], None
        for key, run, changed in self.every(measuring):
            names = run.start.get("engines") or []
            if key in running or not names or names[0] in OWN:
                continue
            own, rows = names[0], []
            for row in run.versus():
                if own == row["engine"] and row["opponent"] not in OWN:
                    rows.append((row["opponent"], row["wins"], row["draws"], row["losses"], row))
                elif own == row["opponent"] and row["engine"] not in OWN:
                    turned = None if row["elo"] is None else -row["elo"]
                    rows.append((row["engine"], row["losses"], row["draws"], row["wins"], {**row, "elo": turned}))
            rated.append({"version": own, "date": changed, "tc": None, "versus": [r[:4] for r in rows], "levels": {}})
            long_ = [r for r in rows if r[4]["games"] >= strength.MINIMUM and r[4]["elo"] is not None]
            if long_:  # oldest first, so the newest stays
                name, _, _, _, row = max(long_, key=lambda r: r[4]["games"])
                apart = {"version": own, "elo": round(row["elo"]), "error": round(row["error"]),
                         "games": row["games"], "date": changed, "tc": None, "against": name}
        return strength.current(rated, reference) or apart

    def week(self, current, measuring, days=7):
        """The verdict of every match that is not running and changed in the last days, one entry each."""
        running = {r["id"] for r in current if r["running"]}
        out = []
        for key, (_, _, changed) in self.find().items():
            if key in running or time.time() - changed >= days * 86400 or "fehlstart" in key.lower():
                continue
            run = self.runs.get(key) if measuring else self.get(key)
            if run and not run.start.get("sprt") and run.verdict not in ("H1", "H0"):
                continue  # the tile counts tests, as in chess
            out.append(run.verdict if run else None)
        return out

    def state(self, found_processes, measuring):
        """The running matches and the few others that changed lately, running ones first, newest first."""
        running = self.running(found_processes)
        recent = sorted((k for k, v in self.find().items() if k not in running and time.time() - v[2] < self.max_age
                         and "fehlstart" not in k.lower()), key=lambda k: self.found[k][2], reverse=True)
        keys = sorted(running) + recent[:self.others]
        # Reading a whole old match is work; it waits while the speed is being measured.
        runs = [self.get(k) if k in running or not measuring else self.runs.get(k) for k in keys]
        out = [r.summary(r.key in running) for r in runs if r]
        out.sort(key=lambda r: (not r["running"], -r["changed"]))
        return out
