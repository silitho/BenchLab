#!/usr/bin/env python3
"""Spectator page for engine tests, for the home network only.

    nice -n 15 python3 watch/server.py --root <test folder> [--queue queue.json] [--port 8765]

Reads the files the tests write anyway. It starts no engine and changes nothing, unless it is run
with --allow-control: then existing runs can be stopped and continued with a token, and the queue
file can be reordered (see queuerun.py for the automatic start in that order).
"""

import argparse
import gzip
import hashlib
import ipaddress
import json
import math
import os
import re
import signal
import socket
import socketserver
import subprocess
import sys
import textwrap
import threading
import webbrowser
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit, quote

from html import escape

import bayesview
import ogs
import control
import gorun
import link
import machine
import newrun
from i18n import LANGUAGES, translate, Msg
import queueplan
import queuerun
import ratings
import saved
import strength
import tournament
import trends
import tuning
import analysis
import balance
import evals
import events
import goeval
import losses
import openings
import qr
import sources

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.append(os.path.join(os.path.dirname(HERE), "sprt"))
import benchlab_config  # noqa: E402
import cup  # noqa: E402
import cupplan  # noqa: E402
import gocup  # noqa: E402


def match_name(row):
    """A name for a match nobody described, made of who played: the folder says little. None for an SPRT,
    a tuning and where only "new" and "base" are known."""
    names = row.get("names") or {}
    versus = [v[0] for v in row.get("versus") or []] or [v for k, v in names.items() if k != "new"]
    played = row.get("players") or row.get("engines") or []
    if "stats" not in row or not all(isinstance(p, str) for p in played):  # not a chess match
        return None
    if versus:
        own, others = names.get("new") or row.get("new") or "new", versus
    else:
        first = (row.get("engines") or played or [None])[0]
        own, others = first, [p for p in played if p != first]
    if row.get("sprt") or "spsa" in str(row.get("id", "")).lower() or not others \
            or {own, *others} <= {"new", "base"}:
        return None
    title = "%s – %s" % (own, others[0]) if len(others) == 1 else Msg("%s gegen %d Gegner", own, len(others))
    if not row.get("changed"):
        return title
    return Msg("%s · %s", title, time.strftime("%d.%m. %H:%M", time.localtime(row["changed"])))


class Watch:
    def __init__(self, a, config):
        self.matches = sources.Matches(a.root, a.cache)
        self.go = gorun.GoMatches(a.root)
        self.tunings = tuning.Tunings(self.matches.root)
        self.bayes = bayesview.Views(self.matches.root)
        self.control = control.Control(a.root, a.config and os.path.abspath(a.config), getattr(a, "token", None)) \
            if getattr(a, "allow_control", False) else None
        self.ratings = ratings.Ratings(a.ordo or config.get("paths", "ordo") or None, self.matches.root)
        self.go_ratings = ratings.GoRatings(self.ratings.program, self.matches.root)
        self.name, self.repository = config.get("project", "name"), config.get("project", "repository_url").rstrip("/")
        queueplan.TICKET = config.get("project", "ticket_pattern")
        machine.Patterns.test = config.get("engine", "process_pattern")
        machine.Patterns.measure = config.get("engine", "measure_pattern")
        machine.Patterns.bot = config.get("bot", "process_pattern")
        self.bot = sources.Bot(a.bot_log or config.get("bot", "log") or os.path.join(
            a.root, "lichess", "lichess-bot", "lichess_bot_auto_logs", "lichess-bot.log"),
            config.get("bot", "account"))
        self.ogs = ogs.Games(getattr(a, "ogs", None) or config.get("ogs", "games") or os.path.join(a.root, "ogs", "games"))
        self.lichess = sources.PgnFile(a.bot_pgn or config.get("bot", "pgn") or os.path.join(a.root, "lichess", "games.pgn"))
        self.queue = a.queue
        self.reference = config.ratings()
        self.config, self.root = config, os.path.realpath(a.root)
        openings.use(config.get("paths", "opening_names") or None)
        self.balance = balance.Balance()
        beside = os.path.dirname(os.path.abspath(a.cache)) if a.cache else None
        openings.keep_in(beside and os.path.join(beside, "openings.json"))
        self.evaluations = evals.Evaluations(config.get("paths", "evaluation_engine"),
                                             beside and os.path.join(beside, "evaluations.json"))
        self.events = events.Events(sources.Matches(a.root), tuning.Tunings(self.matches.root),
                                    getattr(a, "events", None) or (beside and os.path.join(beside, "events.json")),
                                    "BenchLab – " + self.name, config.get("project", "notifications") == "yes")
        self.events.matches.store = self.matches.store
        self.events.names = self.queue_titles
        self.events.queue = self.read_queue
        self.lock, self.writing = threading.Lock(), threading.Lock()
        self.starting = threading.Lock()
        self.goeval = goeval.Evaluations(config.get("go", "analyze"), float(config.get("go", "seconds")),
                                         beside and os.path.join(beside, "goeval"), self.go, self.lock)
        self.lost = (None, None)
        self.opened = trends.Openings()
        self.scores = (None, None)
        self.at, self.data, self.bodies = 0, None, {}
        # ME-1071: after a restart the page shows its last answers until the games have been read again
        self.answers = saved.Answers(os.path.join(beside, "answers")) if beside else None
        self.warming, self.warmer = self.answers is not None, None
        self.warmer_lock = threading.Lock()
        self.language = config.get("project", "language")
        self.games = {}
        self.history = []
        pieces = {}
        with open(os.path.join(HERE, "pieces.py"), encoding="utf-8") as f:
            exec(f.read(), pieces)
        self.symbols = "".join('<symbol id="%s" viewBox="0 0 100 100">%s</symbol>' % kv for kv in pieces["pc"].items())

    def read_queue(self):
        if not self.queue:
            return None
        try:
            data = queuerun.read(self.queue) if os.path.exists(self.queue) else {"items": []}
            data["changed"] = os.path.getmtime(self.queue) if os.path.exists(self.queue) else None
            return data
        except (OSError, ValueError):
            return None

    def warm(self):
        """Builds the state in the background, once at a time."""
        with self.warmer_lock:
            if self.warmer and self.warmer.is_alive():
                return
            self.warmer = threading.Thread(target=self.state, args=(self.language,), daemon=True)
            self.warmer.start()

    def state(self, lang="de"):
        """The whole page as JSON, see build()."""
        try:
            return self.build(lang)
        finally:  # also after an error: then the page shows it instead of old figures for ever
            self.warming = False

    def build(self, lang):
        """The whole page as JSON, rebuilt at most every 2 seconds and only when somebody asks."""
        with self.lock:
            if time.time() - self.at >= 2:
                self.lichess.update()
                games = self.lichess.games
                finished = []
                for i in range(len(games) - 1, max(-1, len(games) - 21), -1):
                    t = games[i]["tags"]
                    finished.append({"n": i, "white": t.get("White"), "black": t.get("Black"),
                                     "result": t.get("Result"), "eco": t.get("ECO"), "opening": t.get("Opening")})
                found = machine.processes()
                host = machine.state(found)
                processes = subprocess.run(["ps", "-axww", "-o", "etime=,command="], capture_output=True,
                                           text=True).stdout
                runs = self.matches.state(processes, host["measuring"])
                go = self.titles(self.go.state(processes, host["measuring"]))
                history = self.matches.archive(host["measuring"])  # also finds the prepared runs
                self.history = history
                tunings = self.tunings.state()
                self.titles(runs)
                bayes = self.titles(self.bayes.state(time.time()))
                optimizing = self.bayes.runs(processes)
                progress = self.progress(history)
                folders = [os.path.join(self.matches.root, r["id"]) for r in history
                           if "spsa" not in r["id"].lower() and "fehlstart" not in r["id"].lower()]
                rated = self.ratings.state(folders, host["measuring"])
                balanced = balance.judged(self.balance.state(folders, host["measuring"]), self.evaluations,
                                          host["measuring"])
                go_runs = self.go.plan_rows({r["id"] for r in go if r["running"]}, host["measuring"])
                queue = queueplan.plan(self.read_queue(), self.matches.root, runs, history + go_runs,
                                       host["measuring"], self.matches.waiting, tunings, optimizing)
                if queue and self.queue:
                    self.automatic_start(queue)
                tests = sources.epd_history(self.matches.root)
                versions = sources.version_history(self.matches.root)
                sources.version_tests(versions, history)
                bisect = sources.bisect_states(self.matches.root)
                has_bot = os.path.isfile(self.bot.tail.path) or bool(games)
                prepared = {w["id"] for w in self.matches.waiting if w.get("go")}
                ogs_game, ogs_games, ogs_record = self.ogs.state()
                gos = prepared | set(self.go.find())
                go_tuned = [t for t in tunings + bayes if t.get("go")]  # spsa/gotune.py
                chess = (runs or [r for r in history if r["id"] not in prepared] or has_bot
                         or len(go_tuned) < len(tunings + bayes)
                         or tests or versions or bisect or [w for w in self.matches.waiting if not w.get("go")]
                         or [i for i in (queue or {}).get("items", []) if i.get("folder") and i["folder"] not in gos])
                has_go = bool(gos or go_tuned or ogs_game)
                go_only = has_go and not chess
                # Go has its own figures: nothing of it is added to those of chess.
                # ME-866: which game a queue entry belongs to, for the switch of the pages
                for item in (queue or {}).get("items", []):
                    folder = item.get("folder")
                    if folder and any(g == folder or g.startswith(folder + "/") for g in gos):
                        item["game"] = "go"
                go_board, go_rated = self.go.board(host["measuring"])
                self.titles(go_board["engines"])
                self.titles(go_board["matches"])
                self.titles(go_board["opponents"])
                go_board["ratings"] = self.go_ratings.state(go_rated, host["measuring"])
                go_running = {r["id"] for r in go if r["running"]}
                go_strength = self.go.strength(self.reference, go_running, host["measuring"])
                self.data = {"time": time.time(), "bot": self.bot.state_json(), "machine": host,
                                        "has_bot": has_bot, "go_only": go_only,
                                        "present": {"chess": bool(chess), "go": has_go},
                                        "go_week": self.go.week(go, host["measuring"]),
                                        "go_board": go_board if self.go.find() or go_tuned else None,
                                        "runs": runs,
                                        "go": go,
                                        "go_last": self.titles(self.go.last(go_running, host["measuring"], count=20)),
                                        "go_sources": self.titles([{"id": k, "title": self.go_title(k)}
                                                                   for k in sorted(self.go.find())]),
                                        "lichess": finished,
                                        "ogs": ogs_game, "ogs_games": ogs_games, "ogs_record": ogs_record,
                                        "sources": [{"id": r["id"], "title": r.get("title") or r["id"]}
                                                    for r in self.titles([dict(r) for r in history
                                                                          if not r.get("pending") and r["id"] not in prepared])],
                                        "queue": queue, "tuning": tunings,
                                        "progress": progress, "ratings": rated, "epd": tests,
                                        "balance": balanced, "events": self.events.messages(),
                                        "versions": versions, "bisect": bisect, "health": self.engine_history(history),
                                        "opponents": self.opponent_history(history),
                                        "strength": go_strength if go_only else self.strength(history, runs),
                                        "go_strength": go_strength,
                                        "bayes": bayes,
                                        "optimizing": [o for o in optimizing if o["running"]],
                                        "control": bool(self.control)}
                self.bodies = {}
                self.at = time.time()
            if lang not in self.bodies:
                self.bodies[lang] = encode(self.data, lang)
            return self.bodies[lang]

    def automatic_start(self, queue):
        """What the automatic start (queuerun.py) will do, for the page."""
        data = self.read_queue() or {}
        entry = queuerun.following(queueplan.automatic(data.get("items", []), {}, self.matches.waiting),
                                   self.matches.root)
        for item in queue["items"]:
            item["next"] = bool(entry) and item.get("folder") == entry["folder"]
        queue["auto"] = {"active": queuerun.running(self.queue), "paused": bool(data.get("paused")),
                         "error": data.get("error")}
        queue["editable"] = bool(self.control)
        for item in queue["items"] if self.control else ():
            # ME-872: buttons only for runs that sprt.py or gomatch.py made; others have their own scripts
            folder = self.control.folder(item["folder"]) if item.get("folder") else None
            if folder:
                state = self.control.describe(folder)["state"]
                finished = item.get("state") in ("erledigt", "vermutlich erledigt")
                item["actions"] = ["stop", "reset", "delete"] if state == "running" else [] if finished \
                    else ["launch", "reset", "delete"] if state == "stopped" else ["launch", "delete"]
                item["resumes"] = state == "stopped"

    def manage(self, action, key):
        """(done, message) for "launch" (start or continue), "reset" and "delete" of a run in the queue."""
        if action == "launch":
            if not self.control.folder(key):
                return False, "no such run"
            reason = queuerun.busy(self.control.root)
            if reason:  # two timed tests at once spoil both results
                return False, "busy: " + reason
            done, message = self.control.act("resume", key)
        else:
            done, message = getattr(self.control, action)(key)
        if done and self.queue:
            with self.writing:
                try:
                    data = queuerun.read(self.queue)
                    entries = [e for e in data["items"] if e.get("folder") == key]
                    if action == "delete":
                        data["items"] = [e for e in data["items"] if e.get("folder") != key]
                    elif action == "reset":  # or the automatic start would take it up again at once
                        if not entries:
                            data["items"].append({"folder": key})
                            entries = data["items"][-1:]
                        for e in entries:
                            e["hold"] = True
                    else:
                        for e in entries:
                            e.pop("hold", None)
                    queuerun.write(self.queue, data)
                except (OSError, ValueError) as e:
                    return False, str(e)
        self.at = 0
        return done, message

    def change_queue(self, action, key):
        """(done, message) for "up", "down", "pause" and "continue" from the page."""
        if not self.queue:
            return False, "the server runs without --queue"
        with self.writing:
            try:
                data = queuerun.read(self.queue)
                if action in ("up", "down", "top", "bottom"):
                    self.at = 0
                    self.state()
                    queue = self.data["queue"] or {"items": []}
                    items = queueplan.reorder(queue["items"], data["items"], key, {"up": -1, "down": 1, "top": -10**6, "bottom": 10**6}[action])
                    if items is None:
                        return False, "this test cannot move there"
                    data["items"] = items
                else:
                    data["paused"] = action == "pause"
                    if action == "continue":
                        data.pop("error", None)
                queuerun.write(self.queue, data)
            except (OSError, ValueError) as e:
                return False, str(e)
            self.at = 0
        return True, ""

    def log(self, lang):
        entries, played = self.events.log.entries(lang), {}
        for e in entries:  # a link only to a test that still has games to show
            key = e.get("run")
            if key and key not in played:
                folder = os.path.join(self.matches.root, key)
                played[key] = any(os.path.isfile(os.path.join(folder, n))
                                  for n in ("games.pgn", "match.pgn", "events.ndjson"))
            if key and not played[key]:
                e["run"] = None
        return json.dumps({"entries": entries}, ensure_ascii=False).encode()

    def queue_titles(self):
        return {q.get("folder"): q.get("title") for q in (self.read_queue() or {}).get("items", [])}

    def titles(self, rows):
        names = self.queue_titles()
        for row in rows:
            for folder, title in names.items():
                if folder and title and (row["id"] == folder or row["id"].startswith(folder + "/")):
                    row["title"] = title
        for row in rows:
            name = None if row.get("title") else match_name(row)
            if name:
                row["title"] = name
        return rows

    def progress(self, history):
        """Every SPRT that has been stored, oldest first: what was tried and what it measured."""
        rows = [dict(r) for r in history if r.get("sprt") and not r.get("pending") and r["stats"].get("elo") is not None
                and "fehlstart" not in r["id"].lower() and "spsa" not in r["id"].lower()]
        out = []
        for r in sorted(self.titles(rows), key=lambda r: r["changed"]):
            llr, p = r["sprt"].get("llr"), r["sprt"]
            verdict = None if llr is None else "angenommen" if llr >= p["upper"] else \
                "abgelehnt" if llr <= p["lower"] else None
            out.append({"id": r["id"], "title": r.get("title"), "date": r["changed"], "games": r["stats"]["games"],
                        "elo": r["stats"]["elo"], "error": r["stats"]["error"], "verdict": verdict})
        return out

    def engine_history(self, history):
        """Speed, depth and failures per stored test, oldest first."""
        rows = [dict(r) for r in history if r.get("health") and not r.get("pending")
                and "fehlstart" not in r["id"].lower() and "spsa" not in r["id"].lower()]
        return [{"id": r["id"], "title": r.get("title"), "version": r.get("new"), "date": r["changed"],
                 "games": r["stats"]["games"], **r["health"]}
                for r in sorted(self.titles(rows), key=lambda r: r["changed"])]

    def opponent_history(self, history):
        """Results against other engines, oldest first: one row per match and opponent."""
        out = []
        for r in sorted(self.titles([dict(r) for r in history if r.get("versus")]), key=lambda r: r["changed"]):
            for name, wins, draws, losses in r["versus"]:
                games = wins + draws + losses
                score = (wins + draws / 2) / games if games else 0
                elo = error = None
                if games > 1 and 0 < score < 1:
                    spread = 1.959964 * math.sqrt(max(0.0, (wins + draws / 4) / games - score * score) / games)
                    elo = round(analysis.elo(score), 1)
                    error = round((analysis.elo(score + spread) - analysis.elo(score - spread)) / 2, 1)
                out.append({"id": r["id"], "opponent": name, "version": r.get("new"), "title": r.get("title"), "date": r["changed"],
                            "games": games, "wins": wins, "draws": draws, "losses": losses,
                            "score": round(100 * score, 1), "elo": elo, "error": error})
        return out

    def strength(self, history, runs):
        """The current rating of the engine under test; running matches do not count yet."""
        running = {r["id"] for r in runs if r["running"]}
        matches = []
        for r in history:
            if not r.get("versus") or r["id"] in running or "fehlstart" in r["id"].lower():
                continue
            try:
                with open(os.path.join(self.matches.root, r["id"], "run.json"), encoding="utf-8") as f:
                    info = json.load(f)
                names = info.get("opponents") or {}
                levels = {names[k]: v for k, v in (info.get("levels") or {}).items() if k in names}
                tc = info.get("tc")
            except (OSError, ValueError, AttributeError):
                continue
            if info.get("handicap"):  # the engine under test had its own time or depth limit (SET-4)
                continue
            matches.append({"version": r.get("new"), "date": r["changed"], "tc": tc, "versus": r["versus"],
                            "levels": levels})
        return strength.current(matches, self.reference)

    def archive(self, lang="de"):
        with self.lock:
            rows = self.matches.archive(machine.measuring(machine.processes()))
            self.titles(rows)
            out = {"runs": rows}
            go = self.go_archive(machine.measuring(machine.processes()))
            if go:  # ME-867: apart from the chess runs, whose archive table knows nothing of Go
                out["go"] = go
            return encode(out, lang)

    def go_archive(self, measuring):
        """One line per Go match, in the shape of the chess lines as far as the figures exist in Go."""
        rows = []
        for _, run, changed in self.go.every(measuring):
            data = run.summary(False)
            s = data["duel"]
            stats = {"games": data["played"]}
            if s:
                stats.update(wins=s["wins"], losses=s["losses"], draws=s["draws"], elo=s["elo"], error=s["margin"],
                             penta=s["pairs"])
            sprt = dict(data["sprt"], llr=s["llr"]) if s and data["sprt"] else None
            rows.append({"id": data["id"], "title": data["title"], "changed": changed, "stats": stats,
                         "sprt": sprt, "total": data["total"], "kind": data["kind"], "size": data["size"],
                         "engines": data["engines"], "time": data["time"]})
        return self.titles(rows)

    def tournaments(self, key="", lang="de", game=""):
        """The matches with three or more engines, chess and Go, newest first, and one of them (default: a
        running one, else the newest; of the game asked for if there is one) with standings and crosstable."""
        self.state(lang)
        with self.lock:
            running = {r["id"]: r for r in self.data["runs"]}
            found = {r["id"]: r for r in self.history if len(r.get("players") or ()) > 2}
            for ident, run in self.matches.runs.items():  # also before the first game has ended
                if ident in running and len(run.players()) > 2:
                    found[ident] = running[ident]
            rows = self.titles([{"id": i, "title": r.get("title"), "changed": r.get("changed"),
                                 "running": bool(running.get(i, {}).get("running")),
                                 "game": "chess"}
                                for i, r in found.items() if "fehlstart" not in i.lower()])
            running_go = {r["id"] for r in self.data["go"] if r["running"]}
            go = {i: v for i, v in self.go.find().items()
                  if len(v[1]["engines"]) > 2 and "fehlstart" not in i.lower() and i not in found}
            rows += self.titles([{"id": i, "title": self.go_title(i), "changed": v[2], "running": i in running_go,
                                  "game": "go"}
                                 for i, v in go.items()])
            rows.sort(key=lambda r: (not r["running"], -(r["changed"] or 0)))
            if key not in found and key not in go:
                key = next((r["id"] for r in rows if r["game"] == game), rows[0]["id"] if rows else None)
            one = None
            run = None
            if key in go:
                one = self.go_tournament(self.go.get(key), next(r for r in rows if r["id"] == key))
            elif key:
                run = self.matches.get(key)
            if run:
                run.update()
                one = self.tournament(run, running.get(key), next(r for r in rows if r["id"] == key))
            out = {"list": rows, "tournament": one}
            if all(self.data["present"].values()):  # ME-866: the header offers the switch
                out["present"] = self.data["present"]
            return encode(out, lang)

    def go_title(self, key):
        run = self.go.runs.get(key) or gorun.GoRun(key, self.go.find()[key][0])
        return run.title()

    def go_tournament(self, run, row):
        """The same page for a Go match of sigo-match. Black moves first. No expected end."""
        data = run.summary(row["running"])
        head = {"id": row["id"], "title": row["title"], "game": "go", "kind": data["kind"] or "tournament",
                "running": row["running"], "played": data["played"], "total": data["total"], "tc": None,
                "time": data["time"], "end": run.expected_end() if row["running"] else None, "size": data["size"],
                "komi": data["komi"], "rules": data["rules"], "sgf": run.sgf() is not None,
                "now": [[g["black"], g["white"]] for g in data["live"]]}
        plan = run.run_info().get("cup")
        if not plan:
            return dict(run.standings(), games=run.latest(), **head)
        results = gocup.read_results(run.folder)
        state = gocup.progress(plan, results)
        played = {k: v[3] for k, v in results.items()}
        live = [(g["black"], g["white"]) for g in data["live"]]
        shown = {v[3]: v[4] for v in results.values()}  # the Go result, such as "B+3.5"
        head.update(cup_view(plan, state, {}, played, live, shown, {}))
        return head

    def tournament(self, run, now, row):
        """What the tournament page shows. Independent of the game: names, results, figures."""
        info = run.load_json("run.json") or {}
        cfg = run.load_json("state.json") or run.load_json("config.json") or {}
        if cfg.get("cup"):
            return self.cup_tournament(run, cfg, info, now, row)
        names = dict(info.get("opponents") or {})
        if names:
            names["new"] = info.get("new") or "new"
        gauntlet = cfg.get("type") == 1
        seed = "new" if info else run.first
        games = [(g["tags"].get("White"), g["tags"].get("Black"), g["tags"].get("Result")) for g in run.pgn.games]
        out = tournament.table(games, run.players(), seed if gauntlet else None)
        seen = {}
        for ident in run.players():  # two settings of one engine carry the same name
            name = names.get(ident, ident)
            seen[name] = seen.get(name, 0) + 1
            names[ident] = name if seen[name] == 1 else "%s (%d)" % (name, seen[name])
        for player in out["players"]:
            player["name"] = names[player["id"]]
        data = now or run.summary(None)
        out.update(id=row["id"], title=row["title"], game="chess", kind="gauntlet" if gauntlet else "roundrobin",
                   running=row["running"], played=data["played"], total=data["total"], tc=info.get("tc"),
                   end=data["pace"].get("end"),
                   now=[[names.get(g["white"], g["white"]), names.get(g["black"], g["black"])]
                        for g in data["live"]],
                   games=data.get("finished", []))  # ME-847: the latest ones, to replay on the spectator page
        return out

    def cup_tournament(self, run, cfg, info, now, row):
        """A knockout or Swiss tournament (SPEC TOURN-8 to 10): rounds with their matches or boards."""
        plan = cfg["cup"]
        state = cupplan.progress(plan, cup.read_results(os.path.join(run.folder, "games.pgn")))
        played = {}  # (round, match, game) -> position in games.pgn, for the replay
        for n, g in enumerate(run.pgn.games):
            where = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", g["tags"].get("Round") or "")
            if where:
                played[tuple(map(int, where.groups()))] = n
        running = row["running"]
        live = list(run.open.values()) if running else []  # [(white, black)] of the games on the board
        openings = {n: g["tags"].get("Opening") for n, g in enumerate(run.pgn.games)}
        data = now or run.summary(None)
        out = {"id": row["id"], "title": row["title"], "game": "chess", "kind": plan["kind"],
               "running": running, "tc": info.get("tc"), "end": data["pace"].get("end")}
        out.update(cup_view(plan, state, plan["names"], played, live, {}, openings))
        return out

    def losses(self, lang=None):
        """The lost games of the Lichess bot (ME-823); with lang None as EPD."""
        with self.lock:
            self.lichess.update()
            path = losses.analysis_file(self.lichess.tail.path)
            try:
                changed = os.path.getmtime(path)
            except OSError:
                changed = None
            key = (self.lichess.tail.path, len(self.lichess.games), changed)
            if self.lost[0] != key:
                account = self.bot.account
                self.lost = (key, losses.report(self.lichess.games, account, losses.load_analysis(path))
                             if account else None)
            data = self.lost[1]
            return losses.epd(data).encode() if lang is None else encode(data or {}, lang)

    def trends(self, lang):
        """Scores of the bot, every match with its Elo and the openings (ME-824 to ME-826)."""
        with self.lock:
            self.lichess.update()
            games, account = self.lichess.games, self.bot.account
            key = (self.lichess.tail.path, len(games))
            if self.scores[0] != key:
                self.scores = (key, trends.bot(games, account) if account else None)
            history = [dict(r) for r in self.matches.archive(machine.measuring(machine.processes()))]
            self.titles(history)
            files = []
            for r in history:
                if not r.get("versus") or "fehlstart" in r["id"].lower():
                    continue
                for name in ("games.pgn", "match.pgn"):
                    path = os.path.join(self.matches.root, r["id"], name)
                    if os.path.isfile(path):
                        files.append((path, trends.own_name(path)))
                        break
            if account and os.path.isfile(self.lichess.tail.path):
                files.append((self.lichess.tail.path, account))
            return encode({"bot": self.scores[1], "openings": self.opened.report(files),
                           **trends.measurements(self.matches.root, history, self.reference)}, lang)

    def pgn(self, key, n=None):
        """(file name, bytes) of a match's PGN, or of one game of it."""
        with self.lock:
            if key == "lichess":
                source = self.lichess
            else:
                match = self.matches.get(key)
                source = match and match.pgn
            if not source:
                return None
            name = re.sub(r"[^A-Za-z0-9._-]+", "_", key).strip("._") or "partien"
            if n is None:
                try:
                    with open(source.tail.path, "rb") as f:
                        data = f.read()
                except OSError:
                    return None
                return name + ".pgn", data if key == "lichess" else named_pgn(data, match)
            if not 0 <= n < len(source.games):
                return None
            game = source.games[n]
            tags = dict(game["tags"])
            if key != "lichess":
                naming = tournament_names(match)
                for colour in ("White", "Black"):
                    if tags.get(colour) in naming:
                        tags[colour] = naming[tags[colour]]
            if "FEN" in tags:
                tags["SetUp"] = "1"
            head = "".join('[%s "%s"]\n' % kv for kv in tags.items())
            return "%s_%d.pgn" % (name, n + 1), (head + "\n" + textwrap.fill(
                game["text"], 100, break_long_words=False, break_on_hyphens=False) + "\n").encode()

    def sgf(self, key, n=None):
        """(file name, bytes) of the game records of a Go match, or of one game of it."""
        with self.lock:
            run = self.go.get(key)
            data = run and run.sgf(n)
            if not data:
                return None
            name = re.sub(r"[^A-Za-z0-9._-]+", "_", key).strip("._") or "go"
            return name + ("" if n is None else "_%d" % n) + ".sgf", data

    def run(self, key, lang="de"):
        with self.lock:
            run = self.matches.get(key)
            if not run:
                return None
            data = run.summary(None)
            data["changed"] = os.path.getmtime(run.pgn.tail.path)
            return encode(data, lang)

    def game_rows(self, key, lang="de"):
        with self.lock:
            if key in self.go.find():
                run = self.go.get(key)
                return encode({"go": True, "size": run.start.get("size"), "games": run.rows()}, lang)
            run = self.matches.get(key)
            if not run:
                return None
            return encode({"games": sources.game_list(run.pgn.games)}, lang)

    def game(self, run, n, lang="de"):
        with self.lock:
            if run == "ogs":
                data = self.ogs.replay(n)
                return encode(data, lang) if data else None
            if run in self.go.find():
                data = self.go.get(run).replay(n)
                if data:
                    data["analysis"] = self.goeval.add(run, n, data)
                return encode(data, lang) if data else None
            if run == "lichess":
                games = self.lichess.games
            else:
                match = self.matches.get(run)
                if not match:
                    return None
                games = match.pgn.games
            if not 0 <= n < len(games):
                return None
            key = (run, n, lang, games[n]["tags"].get("GameStartTime") or games[n]["tags"].get("GameId"))
            if key not in self.games:
                if len(self.games) > 50:
                    self.games.clear()
                data = sources.replay(games[n])
                naming = {} if run == "lichess" else match.naming()
                for colour in ("White", "Black"):
                    name = data["tags"].get(colour)
                    if name in naming:
                        data["tags"][colour] = naming[name]
                self.games[key] = encode(data, lang)
            return self.games[key]


def cup_view(plan, state, names, played, live, shown, openings):
    """Rounds, matches and games of a knockout or Swiss tournament of either game (SPEC TOURN-8 to 10,
    GOCUP). played: {(round, match, game): number for the replay}, live: [(first, second mover)] on the
    board, shown: {number: result to show instead of "1-0"}, openings: {number: name of the opening}."""
    name = lambda i: names.get(i, i) if i else None
    live = list(live)
    rounds, games = [], []
    for r in state["rounds"]:
        matches = []
        for m in r["matches"]:
            out = []
            for g in m["games"]:
                on = not g["result"] and (g["white"], g["black"]) in live
                if on:
                    live.remove((g["white"], g["black"]))
                n = played.get((r["r"], m["m"], g["g"]))
                out.append({"white": name(g["white"]), "black": name(g["black"]), "result": g["result"],
                            "n": n, "live": on})
                if n is not None:
                    games.append({"n": n, "white": name(g["white"]), "black": name(g["black"]),
                                  "result": shown.get(n, g["result"]), "round": r["r"], "match": m["m"],
                                  "opening": openings.get(n)})
            matches.append({"m": m["m"], "a": name(m["a"]), "b": name(m["b"]), "score": m["score"],
                            "winner": name(m["winner"]), "by": m["by"], "games": out})
        rounds.append({"r": r["r"], "matches": matches, "bye": name(r.get("bye"))})
    games.sort(key=lambda g: -g["n"])
    return {"played": len(games), "total": max(cupplan.planned_games(plan), len(games) + len(state["pending"])),
            "rounds": rounds, "planned": plan["rounds"] or len(rounds),
            "table": [dict(t, name=name(t["id"])) for t in state["table"]], "winner": name(state["winner"]),
            "done": state["done"], "early": bool(state["early"]), "games": games,
            "now": [[g["white"], g["black"]] for r in rounds for m in r["matches"] for g in m["games"] if g["live"]]}


def tournament_names(match):
    """{name in the PGN: name to show} for a download of a tournament that needs it: knockout, Swiss,
    or engines with settings of their own. Other downloads stay as the file is."""
    info = match.load_json("run.json") or {}
    if not (info.get("cup") or info.get("settings")):
        return {}
    return ((match.load_json("state.json") or {}).get("cup") or {}).get("names") or match.naming()


def named_pgn(data, match):
    naming = tournament_names(match)
    if not naming:
        return data
    return re.sub(r'(?m)^\[(White|Black) "(.*)"\]', lambda m: '[%s "%s"]' % (m[1], naming.get(m[2], m[2])),
                  data.decode("utf-8", "replace")).encode()


def encode(data, lang):
    return json.dumps(translate(data, lang), ensure_ascii=False).encode()


def local(address):
    ip = ipaddress.ip_address(address.split("%")[0])
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return ip.is_private or ip.is_loopback or ip.is_link_local


def own_names():
    """The names of this computer: its host name, that name under ".local", and on macOS the Bonjour
    name, which need not be the same ("Mac-mini-of-Ann" while the router calls it "MiniofAnn")."""
    full = socket.gethostname().lower()
    names = {full, full.split(".")[0] + ".local"}
    try:
        bonjour = subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True,
                                 timeout=5).stdout.strip().lower()
    except (OSError, subprocess.TimeoutExpired):
        bonjour = ""
    if bonjour:
        names.add(bonjour + ".local")
    return names


def own_machine(client, server, host, forwarded):
    """Does this request come from a browser on the test computer itself (ME-873)? The address of the
    caller has to be this computer's, and the name it asked for has to be one of this computer: a page
    of somebody else that points its own name here (DNS rebinding) stays outside."""
    ip = ipaddress.ip_address(client.split("%")[0])
    ip = getattr(ip, "ipv4_mapped", None) or ip
    if forwarded or not (ip.is_loopback or str(ip) == server):
        return False
    name = re.sub(r":\d+$", "", (host or "").strip().lower()).strip("[]")
    return name in {"localhost", "127.0.0.1", "::1", server} | own_names()


class Handler(BaseHTTPRequestHandler):
    # ME-1071: one connection for many requests; an idle one is closed after a minute
    protocol_version, timeout = "HTTP/1.1", 60
    # the answers that need the games to have been read
    KEPT = ("/api/state", "/api/tournament", "/api/trends", "/api/losses", "/api/archive", "/api/run",
            "/api/games")

    FILES = {"/": (HERE, "static/index.html", "text/html"),
             "/watch.js": (HERE, "static/watch.js", "text/javascript"),
             "/trends.js": (HERE, "static/trends.js", "text/javascript"),
             "/trends.css": (HERE, "static/trends.css", "text/css"),
             "/losses.js": (HERE, "static/losses.js", "text/javascript"),
             "/log.js": (HERE, "static/log.js", "text/javascript"),
             "/lang.js": (HERE, "static/lang.js", "text/javascript"),
             "/opptable.js": (HERE, "static/opptable.js", "text/javascript"),
            "/parts.js": (HERE, "static/parts.js", "text/javascript"),
            "/common.css": (HERE, "static/common.css", "text/css"),
             "/opptable.css": (HERE, "static/opptable.css", "text/css"),
             "/game.js": (HERE, "static/game.js", "text/javascript"),
             "/help.js": (HERE, "static/help.js", "text/javascript"),
             "/dashboard": (HERE, "static/dashboard.html", "text/html"),
             "/tournament": (HERE, "static/tournament.html", "text/html"),
             "/tournament.js": (HERE, "static/tournament.js", "text/javascript"),
             "/newtournament.js": (HERE, "static/newtournament.js", "text/javascript"),
             "/tournament.css": (HERE, "static/tournament.css", "text/css"),
             "/dashboard.js": (HERE, "static/dashboard.js", "text/javascript"),
             "/dashboard.css": (HERE, "static/dashboard.css", "text/css"),
             "/watch.css": (HERE, "static/watch.css", "text/css"),
             "/style.css": (HERE, "static/style.css", "text/css"),
             "/header.css": (HERE, "static/header.css", "text/css"),
             "/logo.svg": (HERE, "static/logo.svg", "image/svg+xml"),
             "/favicon.svg": (HERE, "static/favicon.svg", "image/svg+xml"),
             "/favicon.ico": (HERE, "static/favicon.ico", "image/x-icon"),
             "/apple-touch-icon.png": (HERE, "static/apple-touch-icon.png", "image/png"),
             "/apple-touch-icon-precomposed.png": (HERE, "static/apple-touch-icon.png", "image/png")}

    def do_GET(self):
        if not local(self.client_address[0]):
            return self.send_error(403)
        url = urlsplit(self.path)
        watch = self.server.watch
        lang = parse_qs(url.query).get("lang", ["en"])[0]
        lang = lang if lang in LANGUAGES else "en"
        key = url.path + "?" + "&".join(sorted(url.query.split("&")))
        self.keep = key if url.path in self.KEPT and watch.answers else None
        if self.keep and watch.warming:
            old = watch.answers.get(key)
            if old:
                watch.warm()
                self.keep = None  # not to be written back as new
                return self.reply(old[0], "application/json", saved_at=old[1])
        if url.path == "/api/newtournament":
            return self.form_options()
        if url.path == "/api/pair":
            return self.pair(parse_qs(url.query).get("show") == ["1"])
        if url.path == "/api/log":
            return self.reply(watch.log(lang), "application/json")
        if url.path == "/api/state":
            return self.reply(watch.state(lang), "application/json")
        if url.path == "/api/tournament":
            query = parse_qs(url.query)
            return self.reply(watch.tournaments(query.get("id", [""])[0], lang, query.get("game", [""])[0]),
                              "application/json")
        if url.path == "/api/trends":
            return self.reply(watch.trends(lang), "application/json")
        if url.path == "/api/losses":
            return self.reply(watch.losses(lang), "application/json")
        if url.path == "/api/losses.epd":
            return self.reply(watch.losses(), "text/plain", "losses.epd")
        if url.path == "/api/archive":
            return self.reply(watch.archive(lang), "application/json")
        if url.path == "/api/run":
            body = watch.run(parse_qs(url.query).get("id", [""])[0], lang)
            return self.reply(body, "application/json") if body else self.send_error(404)
        if url.path == "/api/games":
            body = watch.game_rows(parse_qs(url.query).get("id", [""])[0], lang)
            return self.reply(body, "application/json") if body else self.send_error(404)
        if url.path == "/api/pgn":
            q = parse_qs(url.query)
            try:
                found = watch.pgn(q["run"][0], int(q["n"][0]) if "n" in q else None)
            except (KeyError, ValueError):
                found = None
            return self.reply(found[1], "application/x-chess-pgn", found[0]) if found else self.send_error(404)
        if url.path == "/api/sgf":
            q = parse_qs(url.query)
            try:
                found = watch.sgf(q["run"][0], int(q["n"][0]) if "n" in q else None)
            except (KeyError, ValueError):
                found = None
            return self.reply(found[1], "application/x-go-sgf", found[0]) if found else self.send_error(404)
        if url.path == "/api/game":
            q = parse_qs(url.query)
            try:
                body = watch.game(q["run"][0], int(q["n"][0]), lang)
            except (KeyError, ValueError):
                body = None
            return self.reply(body, "application/json") if body else self.send_error(404)
        if url.path in self.FILES:
            folder, name, kind = self.FILES[url.path]
            with open(os.path.join(folder, name), "rb") as f:
                body = f.read()
            if url.path in ("/", "/dashboard", "/tournament"):
                body = body.replace(b"{{language}}", watch.language.encode())
                body = body.replace(b"{{name}}", escape(watch.name).encode())
                body = body.replace(b"{{repository}}", escape(watch.repository).encode())
                body = body.replace(b"{{symbols}}", watch.symbols.encode())
                body = body.replace(b"{{version}}", benchlab_config.VERSION.encode())
            return self.reply(body, kind, etag='"%s"' % hashlib.sha1(body).hexdigest()[:20])
        self.send_error(404)

    def device_name(self):
        """The kind of device, as far as the browser says; never an address."""
        if self.this_computer():
            return Msg("Testrechner")
        agent = self.headers.get("User-Agent") or ""
        for word, name in (("iPad", "iPad"), ("iPhone", "iPhone"), ("Android", "Android"), ("Macintosh", "Mac"),
                           ("Windows", "Windows"), ("Linux", "Linux")):
            if word in agent:
                return name
        return "?"

    def paired(self):
        """Notes a device that shows the token for the first time."""
        if not self.this_computer():
            self.server.watch.events.device("%s %s" % (self.client_address[0], self.device_name()), self.device_name())

    def this_computer(self):
        """A browser on the test computer itself (own_machine)."""
        return own_machine(self.client_address[0], self.connection.getsockname()[0], self.headers.get("Host"),
                           self.headers.get("X-Forwarded-For") or self.headers.get("Forwarded"))

    def own_page(self):
        """A change sent by our own page in a browser on this computer, which needs no token (ME-879).
        Another web site open in that browser can also send to this server, but the browser names that site
        as Origin and does not let it send JSON without asking first, which is never granted."""
        return (self.this_computer() and self.headers.get("Origin") == "http://" + (self.headers.get("Host") or "")
                and (self.headers.get("Content-Type") or "").split(";")[0].strip() == "application/json"
                and self.headers.get("Sec-Fetch-Site", "same-origin") == "same-origin")

    def pair(self, show):
        """The link with the token as a QR code: for the browser on this computer, and for a device that
        has the token already (ME-875)."""
        control = self.server.watch.control
        if not control:
            return self.send_error(403)
        token = self.headers.get("X-BenchLab-Token")
        if not (token and control.allowed(token)):
            if token:
                time.sleep(1)  # slows down guessing
            if not self.this_computer():
                return self.send_error(403)
        else:
            self.paired()
        address = link.address()
        out = {"possible": bool(address), "local": self.this_computer()}
        if show and address:
            url = "http://%s:%d/#token=%s" % (address, self.server.server_port, quote(control.token, safe=""))
            try:
                out.update(link=url, svg=qr.svg(url))
            except ValueError:  # a very long token of one's own
                out.update(link=url)
        self.reply(json.dumps(out).encode(), "application/json")

    def form_options(self):
        """What the form "New tournament" offers (SPEC FORM-1): only with control, to someone with the
        token or in a browser on this computer."""
        watch = self.server.watch
        if not watch.control:
            return self.send_error(403)
        token = self.headers.get("X-BenchLab-Token")
        if not (token and watch.control.allowed(token)):
            if token:
                time.sleep(1)  # slows down guessing
            if not self.this_computer():
                return self.send_error(401)
        self.reply(json.dumps(newrun.options(watch.root, watch.config)).encode(), "application/json")

    def do_POST(self):
        # a refused request leaves its body unread: nothing else may follow on this connection
        self.close_connection = True
        """Only /api/control and /api/newtournament, with the token or from our own page on this computer.
        Neither the token header nor JSON can be sent by another web site without permission."""
        control = self.server.watch.control
        if not local(self.client_address[0]) or not control:
            return self.send_error(403)
        path = urlsplit(self.path).path
        if path not in ("/api/control", "/api/newtournament"):
            return self.send_error(404)
        if not (control.allowed(self.headers.get("X-BenchLab-Token")) or self.own_page()):
            time.sleep(1)  # slows down guessing
            return self.send_error(401)
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= (65536 if path == "/api/newtournament" else 4096):
                raise ValueError
            data = json.loads(self.rfile.read(length))
            if path == "/api/newtournament":
                return self.new_tournament(data)
            action, run = data["action"], str(data.get("run", ""))
        except (ValueError, KeyError, TypeError):
            return self.send_error(400)
        if control.allowed(self.headers.get("X-BenchLab-Token")):
            self.paired()
        if action == "list":
            out = {"runs": control.runs()}
        elif action in ("up", "down", "top", "bottom", "pause", "continue"):
            done, message = self.server.watch.change_queue(action, run)
            out = {"done": done, "message": message}
        elif action in ("launch", "reset", "delete"):
            done, message = self.server.watch.manage(action, run)
            out = {"done": done, "message": message}
        else:
            done, message = control.act(action, run)
            out = {"done": done, "message": message}
        if action != "list" and out.get("done"):
            self.server.watch.events.acted(action, run, self.device_name())
        self.reply(json.dumps(out).encode(), "application/json")

    def new_tournament(self, data):
        """A tournament from the form of the page (SPEC FORM-1 to 6): started now or left in the queue."""
        watch = self.server.watch
        if not isinstance(data, dict):
            return self.send_error(400)
        start = data.get("start") is True
        if watch.control.allowed(self.headers.get("X-BenchLab-Token")):
            self.paired()
        with watch.starting:  # one at a time: two quick clicks must not start two matches
            out = newrun.create(watch.root, watch.config, watch.control.config, data, start)
        if out["done"]:
            watch.events.acted("launch" if start else "new", out["run"], self.device_name())
        self.reply(json.dumps(out).encode(), "application/json")

    def reply(self, body, kind, download=None, etag=None, saved_at=None):
        """etag: the browser keeps this file and asks whether it still holds."""
        keep, self.keep = getattr(self, "keep", None), None
        if keep:
            self.server.watch.answers.put(keep, body)
        if etag and self.headers.get("If-None-Match") == etag:
            self.send_response(304)
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            return
        # ME-1071: text shrinks to a quarter, which counts over Wi-Fi
        packed = len(body) > 1000 and not kind.startswith("image/p") and kind != "image/x-icon" \
            and re.search(r"\bgzip\b(?!\s*;\s*q=0(\.0*)?(?![.\d]))", self.headers.get("Accept-Encoding") or "")
        if packed:
            body = gzip.compress(body, 5)
        self.send_response(200)
        if download:
            self.send_header("Content-Disposition", 'attachment; filename="%s"' % download)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if packed:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Vary", "Accept-Encoding")
        if etag:
            self.send_header("ETag", etag)
        if saved_at:
            self.send_header("X-BenchLab-Saved", str(int(saved_at)))
        if self.close_connection:
            self.send_header("Connection", "close")
        self.send_header("Cache-Control", "no-cache" if etag else "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Server(ThreadingHTTPServer):
    def server_bind(self):
        # HTTPServer looks up the computer's name here: on macOS that takes about 35 seconds and asks
        # for access to the local network. The name is not used.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def keep_warm(watch, pause=30):
    """Builds the state now and then without a visitor (ME-856): the first look after a restart or a quiet
    hour otherwise waits half a minute while the test folder is read from a busy disk. Not during a speed
    measurement."""
    while True:
        try:
            if not machine.measuring(machine.processes()):
                watch.state(watch.language)
        except Exception as e:  # the page must go on even if one look fails
            print("WARNING: the state could not be built: %s" % e, flush=True)
        time.sleep(pause)


def show_link(port):
    data = link.saved(port)
    if not data or not link.running(data):
        print("No server with --allow-control is running on port %d for this user." % port, file=sys.stderr)
        return 2
    print("\n".join(link.links(port, data["token"])))
    return 0


def main():
    p = argparse.ArgumentParser(description="Spectator page for engine tests (home network only).")
    p.add_argument("--root", help="test folder with the match folders and lichess/")
    p.add_argument("--config", help="default: benchlab.ini in --root")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--queue", help="JSON file with the planned tests, see queue.example.json")
    p.add_argument("--cache", help="file that keeps the figures of old matches for the archive")
    p.add_argument("--ogs", help="default: [ogs] games or ogs/games below --root")
    p.add_argument("--bot-log", help="default: the lichess-bot debug log below --root")
    p.add_argument("--bot-pgn", help="default: the bot's collected games below --root")
    p.add_argument("--ordo", help="Ordo program for the rating list; default: PATH, then tools/Ordo below --root")
    p.add_argument("--events", help="file that keeps the messages; default: beside --cache")
    p.add_argument("--allow-control", action="store_true",
                   help="let the page stop and continue runs and reorder the queue; needs the token printed at the start")
    p.add_argument("--keep-token", action="store_true",
                   help="with --allow-control: use the same token again after a restart")
    p.add_argument("--autostart", action="store_true",
                   help="with --queue: also start the prepared tests in the order of the queue (queuerun.py)")
    p.add_argument("--autostart-interval", type=float, default=30, help="seconds between two looks of --autostart")
    p.add_argument("--open", action="store_true", help="open the page in the browser of this computer")
    p.add_argument("--link", action="store_true", help="only show the link with the token of the server on --port")
    a = p.parse_args()
    if a.link:
        return show_link(a.port)
    if not a.root:
        p.error("the following arguments are required: --root")
    if a.autostart and not a.queue:
        p.error("--autostart needs --queue")
    kept = link.saved(a.port) if a.keep_token and a.allow_control else None
    a.token = os.environ.get("BENCHLAB_TOKEN") or (kept and kept["token"])
    server = Server(("0.0.0.0", a.port), Handler)
    try:
        server.watch = Watch(a, benchlab_config.load(a.config, a.root))
    except ValueError as e:
        sys.exit("ERROR: %s" % e)
    server.watch.events.tidy()
    server.watch.events.version(benchlab_config.VERSION)
    server.watch.events.start()
    server.watch.goeval.start()
    threading.Thread(target=keep_warm, args=(server.watch,), daemon=True).start()
    print("http://localhost:%d/" % a.port, flush=True)
    if server.watch.control:
        token = server.watch.control.token
        print("Token for stopping and continuing runs and reordering the queue (keep it private): " + token)
        print("Open with the token already entered (do not pass these links on):")
        for line in link.links(a.port, token):
            print("  " + line)
        try:
            link.save(a.port, token)
            print("Shown again with: python3 %s --link --port %d" % (os.path.relpath(__file__), a.port), flush=True)
        except OSError as e:
            print("WARNING: the link could not be kept: %s" % e, flush=True)
    for name in ("SIGTERM", "SIGHUP"):
        if hasattr(signal, name) and signal.getsignal(getattr(signal, name)) != signal.SIG_IGN:
            signal.signal(getattr(signal, name), lambda *_: sys.exit(0))
    if a.open:  # the socket listens already, so the browser gets an answer
        url = "http://localhost:%d/" % a.port
        if server.watch.control:
            url = link.links(a.port, server.watch.control.token)[0].split(": ", 1)[1]
        threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
    starter = None
    if a.autostart:
        starter = subprocess.Popen([sys.executable, os.path.join(HERE, "queuerun.py"), "--root", a.root,
                                    "--queue", a.queue, "--interval", str(a.autostart_interval)]
                                   + (["--config", a.config] if a.config else []))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if starter:  # the runs it has started go on
            starter.terminate()
            starter.wait()
        server.watch.ratings.stop()
        server.watch.go_ratings.stop()
        server.watch.goeval.stop()


if __name__ == "__main__":
    sys.exit(main())
