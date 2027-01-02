"""Messages when a test ends or goes wrong: shown on the page and on this computer.

A thread of the server looks once a minute. It reads what the page reads anyway and starts no engine."""

import json
import os
import re
import subprocess
import sys
import threading
import time

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sprt"))

import analysis
import bayesview
import control
import gorun
import journal
import sources
from i18n import Both, Dec, Msg

# AppleScript gets the texts as arguments, so nothing in them is run as a script.
NOTIFY = ('on run argv', 'display notification (item 1 of argv) with title (item 2 of argv)', 'end run')


def show(text, title):
    """A notification on this computer's screen; elsewhere than on macOS only the page shows the message."""
    if sys.platform != "darwin":
        return
    command = ["osascript"]
    for line in NOTIFY:
        command += ["-e", line]
    try:
        subprocess.run(command + [text, title], capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        pass


ENDED = ("ist beendet: ", "has ended: ")
VERDICTS = (("angenommen. ", "accepted. ", "Test bestanden", "good"),
            ("abgelehnt. ", "rejected. ", "Test durchgefallen", "bad"),
            ("alle Partien gespielt. ", "all games played. ", "Test beendet", None))


def figures(value, start):
    value = value[len(start):] if value[:len(start)].lower() == start.lower() else value
    return value[:1].upper() + value[1:]


def ending(outcome):
    """(event, comment, tone, kind) of the log for an outcome "has ended: …" or "is no longer running …"."""
    german, english = str(outcome), outcome.english()
    if german.startswith(ENDED[0]):
        rest, other = figures(german, ENDED[0]), figures(english, ENDED[1])
        for de, en, event, tone in VERDICTS:
            if rest.lower().startswith(de):
                return Msg(event), Both(figures(rest, de), figures(other, en)), tone, "result"
        return Msg("Test beendet"), Both(rest, other), None, "result"
    rest, other = figures(german, "läuft nicht mehr, "), figures(english, "is no longer running, ")
    return Msg("Test abgebrochen"), Both(rest, other), "warn", "problem"


def go_ending(folder):
    """(event, comment, tone, kind) of the log for a Go match that no longer runs: sigo-match writes "finished"
    with its verdict at a normal end; without it the match was cut off (ME-958)."""
    run = gorun.GoRun("", folder)
    run.update()
    if run.verdict is None:
        return Msg("Test abgebrochen"), None, "warn", "problem"
    event, tone = {"H1": ("Test bestanden", "good"), "H0": ("Test durchgefallen", "bad")}.get(run.verdict, ("Test beendet", None))
    games = len(run.games)
    return Msg(event), Msg("%d %s.", games, Msg("Partie") if games == 1 else Msg("Partien")), tone, "result"


def renamed(entry, root):
    """An entry "Test läuft nicht mehr" of before 0.44.2 gets the name it would have now (ME-958)."""
    if (entry.get("event") or {}).get("de") != "Test läuft nicht mehr":
        return entry
    event, comment, tone, kind = Msg("Test abgebrochen"), None, "warn", "problem"
    if entry.get("game") == "go" and entry.get("run"):
        event, comment, tone, kind = go_ending(os.path.join(root, entry["run"]))
    return dict(entry, kind=kind, event=journal.both(event), tone=tone,
                comment=journal.both(comment) or entry.get("comment"))


def from_message(entry, titles):
    """A "Meldung" that the first version of the log took over as one text, in the columns of the log;
    None drops one about a run outside the test folder (of a test of BenchLab itself)."""
    if (entry.get("event") or {}).get("de") != "Meldung":
        return entry
    german, english = entry["comment"]["de"], entry["comment"]["en"]
    a = re.match(r"(Achtung, )?„(.*)“ (.*)$", german)
    b = re.match(r'(Attention, )?"(.*)" (.*)$', english)
    if not a or not b:
        return entry
    name = a.group(2)
    if name.startswith(".."):
        return None
    if "/" in name:
        name = next((t for n, t in titles.items() if n and t and (name == n or name.startswith(n + "/"))),
                    name.rsplit("/", 1)[-1])
    de, en = (re.sub(r"(\d)\.(\d+)(?= ±| Elo)", r"\1,\2", a.group(3)), b.group(3))
    if a.group(1):
        event, comment, tone, kind = Msg("Problem in Partien"), Both(figures(de, "meldet "), figures(en, "reports ")), "bad", "problem"
    else:
        event, comment, tone, kind = ending(Both(de, en))
    return dict(entry, kind=kind, event=journal.both(event), test=name, comment=journal.both(comment), tone=tone)


GO_MESSAGES = 30


def line(entry):
    """One message from an entry of the log: what happened, to which test, and what is to say about it."""
    text = "%s: %s" % (entry["test"], entry["event"]) if entry["test"] else entry["event"]
    return "%s. %s" % (text, entry["comment"]) if entry["comment"] else text


class Events:
    def __init__(self, matches, tunings, state_file=None, title="BenchLab", notify=True):
        self.matches, self.tunings = matches, tunings
        self.heading, self.notify = title, notify
        self.bayes = bayesview.Views(matches.root)
        self.state_file = state_file
        self.names = dict  # {folder below the test folder: title of its queue entry}
        self.lock = threading.Lock()
        self.queue = dict  # {"paused", "error"} of the automatic start
        self.data = {"running": {}, "missing": [], "told": [], "messages": [], "planned": {},
                     "known": None, "go_running": [], "stopped": {}, "paused": None, "error": None,
                     "devices": [], "version": None}
        if state_file:
            try:
                with open(state_file, encoding="utf-8") as f:
                    self.data.update(json.load(f))
            except (OSError, ValueError):
                pass
        self.log = journal.Journal(state_file and os.path.join(os.path.dirname(os.path.abspath(state_file)),
                                                               "journal.ndjson"))
        if self.log.new:  # the messages from before there was a log
            for m in reversed(self.data["messages"]):
                self.log.add("result", Msg("Meldung"), comment=Both(m["text"], m.get("en", m["text"])),
                             game=m.get("game"), when=m["time"])

    def tidy(self):
        """Once at the start of the server: the messages taken over get the columns of the log."""
        titles = self.names()
        self.log.convert(lambda e: from_message(e, titles))
        self.log.convert(lambda e: renamed(e, self.matches.root))

    def save(self):
        if self.state_file:
            try:
                with self.lock, open(self.state_file, "w", encoding="utf-8") as f:
                    json.dump(self.data, f)
            except OSError:
                pass

    def version(self, number):
        if self.data["version"] != number:
            self.log.add("system", Msg("Neue BenchLab-Version"), comment="BenchLab %s" % number)
            self.data["version"] = number
            self.save()

    def game_of(self, folder):
        import gomatch
        return "go" if folder and gomatch.read(folder) else "chess"

    def device(self, address, name):
        """A device with the token that has not been here before."""
        with self.lock:
            if address in self.data["devices"]:
                return
            self.data["devices"] = (self.data["devices"] + [address])[-200:]
        self.log.add("device", Msg("Gerät gekoppelt"), device=name)
        self.save()

    def acted(self, action, key, device):
        """Something done on the page. What the thread would see of it later is not noted twice."""
        folder = os.path.join(self.matches.root, key) if key else None
        texts = {"launch": Msg("Test gestartet"), "resume": Msg("Test gestartet"), "stop": Msg("Test angehalten"),
                 "reset": Msg("Test zurückgesetzt"), "delete": Msg("Test gelöscht"), "up": Msg("Test verschoben"),
                 "down": Msg("Test verschoben"), "top": Msg("Test verschoben"), "bottom": Msg("Test verschoben"),
                 "new": Msg("Turnier angelegt"),
                 "pause": Msg("Automatischer Start aus"), "continue": Msg("Automatischer Start ein")}
        where = {"up": Msg("nach oben"), "down": Msg("nach unten"), "top": Msg("ganz nach oben"),
                 "bottom": Msg("ganz nach unten")}
        if action not in texts:
            return
        if action in ("pause", "continue"):
            with self.lock:
                self.data["paused"], self.data["error"] = action == "pause", None
            self.log.add("system", texts[action], device=device)
        else:
            game = self.game_of(folder if action != "delete" else None)
            self.log.add("test", texts[action], self.title(key, folder), where.get(action), device, game, run=key)
            with self.lock:
                if action in ("launch", "resume"):
                    self.data["stopped"].pop(key, None)
                    if game == "go":
                        self.data["go_running"] = sorted(set(self.data["go_running"]) | {key})
                    else:
                        self.data["running"][key] = folder
                elif action in ("stop", "reset", "delete"):
                    self.data["stopped"][key] = time.time()
                    self.data["go_running"] = [k for k in self.data["go_running"] if k != key]
                    if action == "delete" and self.data["known"]:
                        self.data["known"] = [k for k in self.data["known"] if k != key]
        self.save()

    def look(self, now, before, missing):
        """Notes in the log what has changed in the test folder and in the queue since the last round."""
        import gomatch
        root = self.matches.root
        found = {os.path.relpath(f, root): f for f in control.Control(root).folders()}
        going = sorted(k for k, f in found.items() if gomatch.read(f) and gomatch.running_pid(f))
        known, was_going = self.data["known"], set(self.data["go_running"])
        first = known is None  # nothing that was there before the log is new
        if not first:
            for key in sorted(set(found) - set(known)):
                self.log.add("test", Msg("Test angelegt"), self.title(key, found[key]), game=self.game_of(found[key]), run=key)
            for key in sorted(set(known) - set(found)):
                self.log.add("test", Msg("Test gelöscht"), self.title(key, os.path.join(root, key)))
            for key in sorted(set(now) - set(before) - set(missing)):
                if key.startswith(("spsa:", "bayes:")):
                    self.log.add("test", Msg("Abstimmung gestartet"), key.split(":", 1)[1])
                else:
                    self.log.add("test", Msg("Test gestartet"), self.title(key, now[key]), game="chess", run=key)
            for key in sorted(set(going) - was_going):
                self.log.add("test", Msg("Test gestartet"), self.title(key, found[key]), game="go", run=key)
            for key in sorted(was_going - set(going)):
                if key in found and key not in self.data["stopped"]:
                    event, comment, tone, kind = go_ending(found[key])
                    self.log.add(kind, event, self.title(key, found[key]), comment, game="go", run=key, tone=tone,
                                 details=self.details(found[key], tail=tone == "warn"))
        queue = self.queue() or {}
        paused, error = bool(queue.get("paused")), queue.get("error")
        if self.data["paused"] is not None and paused != self.data["paused"]:
            self.log.add("system", Msg("Automatischer Start aus") if paused else Msg("Automatischer Start ein"))
        if error and error != self.data["error"]:
            self.log.add("problem", Msg("Automatischer Start: Fehler"), comment=str(error)[-300:], tone="bad",
                         details={"facts": [], "lines": str(error).replace(root + os.sep, "").splitlines()[-8:]})
        with self.lock:
            self.data["known"], self.data["go_running"] = sorted(found), going
            self.data["paused"], self.data["error"] = paused, error
            self.data["stopped"] = {k: t for k, t in self.data["stopped"].items() if time.time() - t < 600}

    def messages(self):
        with self.lock:
            kept = list(self.data["messages"])
        names = self.names()
        # WATCH-16: what happened to Go matches is in the log only; there it is a message too
        logged = [{"time": de["time"], "game": "go", "text": line(de), "en": line(en)}
                  for de, en in zip(self.log.entries("de"), self.log.entries("en")) if de["game"] == "go"][:GO_MESSAGES]
        if logged:
            kept = sorted([m for m in kept if m.get("game") != "go"] + logged, key=lambda m: m["time"], reverse=True)

        def named(match):
            path = match.group(2)
            title = next((t for n, t in names.items() if n and t and (path == n or path.startswith(n + "/"))), None)
            return match.group(1) + (title or path.rsplit("/", 1)[-1]) + match.group(3)

        out = []
        for m in kept:
            german = re.sub(r"(„)([^“]*/[^“]*)(“)", named, m["text"])
            german = re.sub(r"(\d)\.(\d+)(?= ±| Elo)", r"\1,\2", german)
            english = re.sub(r'(^(?:Attention, )?")([^"]*/[^"]*)(")', named, m.get("en", m["text"]))
            out.append({"time": m["time"], "text": Both(german, english), "game": m.get("game", "chess")})
        return out

    def title(self, key, folder):
        for name, title in self.names().items():
            if name and title and (key == name or key.startswith(name + os.sep)):
                return title
        try:
            with open(os.path.join(folder, "run.json"), encoding="utf-8") as f:
                return json.load(f).get("title") or key
        except (OSError, ValueError):
            return key

    def details(self, folder, problems=False, tail=False):
        """What the log keeps about a match besides its line (ME-891): the figures, and for a match that
        went wrong the games that ended badly or the last lines of its output. Kept with the entry, so that
        it is there when the folder is gone."""
        facts, lines = [], []

        def add(label, value):
            if value not in (None, ""):
                facts.append([journal.both(label), journal.both(value)])

        def number(form, value):
            return None if value is None else Both(Dec(form, value), Dec(form, value).plain)

        try:
            run = self.matches.make(folder, True)
            if run:
                run.update()
                data = run.summary(None)
                s, p = data["stats"], data["sprt"] or {}
                add(Msg("Partien"), "%d / %d" % (s["games"], data["total"]) if data.get("total") else str(s["games"]))
                if s.get("wins") is not None:
                    add(Msg("Siege"), str(s["wins"]))
                    add(Msg("Remis"), str(s["draws"]))
                    add(Msg("Niederlagen"), str(s["losses"]))
                if s.get("elo") is not None:
                    add(Msg("Elo (95 %)"), Msg("%s ± %s", number("%+.1f", s["elo"]), number("%.1f", s["error"])))
                if p.get("llr") is not None:
                    add("LLR", Msg("%s (Grenzen %s und %s)", number("%.2f", p["llr"]), number("%.2f", p["lower"]),
                                   number("%.2f", p["upper"])))
                if s.get("penta"):
                    add(Msg("Partiepaare"), "[%s]" % ", ".join(str(n) for n in s["penta"]))
        except (OSError, ValueError, KeyError, TypeError):
            pass
        try:
            with open(os.path.join(folder, "run.json"), encoding="utf-8") as f:
                info = json.load(f)
            add(Msg("Bedenkzeit"), str(info.get("tc") or ""))
            add(Msg("Neue Version"), str(info.get("new") or ""))
            against = ", ".join((info.get("opponents") or {}).values())
            add(Msg("Alte Version"), "" if against else str(info.get("base") or ""))
            add(Msg("Gegner"), against)
        except (OSError, ValueError, AttributeError, TypeError):
            pass
        if problems or tail:
            for name in ("output.txt", "match.log"):
                try:
                    with open(os.path.join(folder, name), "rb") as f:
                        f.seek(0, os.SEEK_END)
                        if tail:
                            f.seek(max(0, f.tell() - 4000))
                        else:
                            f.seek(0)
                        text = f.read().decode("utf-8", "replace").splitlines()
                except OSError:
                    continue
                if problems:
                    text = [x for x in text for m in [sources.FINISHED.match(x)] if m and analysis.problem(m.group(5))]
                lines = [x.replace(self.matches.root + os.sep, "")[:300] for x in text if x.strip()][-8:]
                break
        return {"facts": facts, "lines": lines} if facts or lines else None

    def outcome(self, folder):
        """What became of a match that no longer runs."""
        run = self.matches.make(folder, True)
        if not run:
            return Msg("läuft nicht mehr, ohne eine gespielte Partie (Absturz oder angehalten).")
        run.update()
        data = run.summary(None)
        s, p = data["stats"], data["sprt"] or {}
        figures = Msg(" %d %s%s.", s["games"], Msg("Partie") if s["games"] == 1 else Msg("Partien"),
                      "" if s.get("elo") is None else Msg(", %s ± %s Elo", Dec("%+.1f", s["elo"]), Dec("%.1f", s["error"])))
        if p.get("llr") is not None and p["llr"] >= p["upper"]:
            return Msg("%s%s", Msg("ist beendet: angenommen."), figures)
        if p.get("llr") is not None and p["llr"] <= p["lower"]:
            return Msg("%s%s", Msg("ist beendet: abgelehnt."), figures)
        if data["total"] and data["played"] >= data["total"]:
            return Msg("%s%s", Msg("ist beendet: alle Partien gespielt."), figures)
        return Msg("%s%s", Msg("läuft nicht mehr, ohne Ergebnis (abgestürzt oder angehalten)."), figures)

    def optimizations(self, processes):
        """{key: iterations asked for} of the running Bayesian optimizations."""
        self.bayes.state(time.time())  # finds the state files; a command may name one without its folder
        return {"bayes:" + b["id"]: b["total"] for b in self.bayes.runs(processes)
                if b["running"] and not b["id"].startswith("..") and not os.path.isabs(b["id"])}

    def searched(self, key, total):
        """What became of a Bayesian optimization that no longer runs."""
        name = key[6:]
        try:  # read directly: the page draws at most 3 parameters, the optimizer takes more
            with open(os.path.join(self.matches.root, name), encoding="utf-8") as f:
                done = len(json.load(f)["observations"])
        except (OSError, ValueError, KeyError, TypeError):
            done = 0  # nothing written before the first iteration ends
        title = self.title(os.path.dirname(name) or name, os.path.join(self.matches.root, os.path.dirname(name)))
        if done >= total:
            return Msg("„%s“ %s", title, Msg("ist beendet: alle %d Iterationen gerechnet.", total))
        return Msg("„%s“ %s", title, Msg(
            "läuft nicht mehr, nach %d von %d Iterationen (abgestürzt oder angehalten).", done, total))

    def problems(self, folder):
        """Kinds of games that ended badly, from the console output of a running match."""
        found = set()
        for name in ("output.txt", "match.log"):
            try:
                with open(os.path.join(folder, name), encoding="utf-8", errors="replace") as f:
                    for line in f:
                        m = sources.FINISHED.match(line.rstrip("\n"))
                        bad = m and analysis.problem(m.group(5))
                        if bad:
                            found.add(bad[0])
            except OSError:
                pass
        return found

    def check(self, processes):
        """One round; returns the new messages."""
        root = self.matches.root
        now = {os.path.relpath(f, root): f for f in sources.fastchess_processes(processes)
               if f.startswith(root + os.sep)}
        for t in self.tunings.state():
            if t["running"]:
                now["spsa:" + t["id"]] = None
        searches = self.optimizations(processes)
        # ME-866: what belongs to Go, so that a message about it is shown with Go only
        go = {"spsa:" + t["id"] for t in self.tunings.state() if t.get("go")}
        go |= {"bayes:" + b["id"] for b in self.bayes.state(time.time()) if b.get("go")}
        of_go = []
        now.update(dict.fromkeys(searches))
        planned = {**self.data["planned"], **searches}
        out = []
        before = dict(self.data["running"])
        missing = []
        self.look(now, before, self.data["missing"])
        for key, folder in before.items():
            if key in now:
                continue
            if key not in self.data["missing"]:  # once more in a minute: a resume takes a moment
                now[key] = folder
                missing.append(key)
            elif key.startswith("bayes:"):
                of_go += [len(out)] if key in go else []
                out.append(self.searched(key, planned[key]))
                self.log.add("result", Msg("Abstimmung beendet"), key[6:], comment=out[-1],
                             game="go" if key in go else "chess")
            elif folder:
                outcome = self.outcome(folder)
                out.append(Msg("„%s“ %s", self.title(key, folder), outcome))
                if key not in self.data["stopped"]:  # stopped on the page: noted there
                    event, comment, tone, kind = ending(outcome)
                    self.log.add(kind, event, self.title(key, folder), comment, game="chess", run=key, tone=tone,
                                 details=self.details(folder, tail=tone == "warn"))
            else:
                of_go += [len(out)] if key in go else []
                out.append(Msg("Die Parameter-Abstimmung (%s) läuft nicht mehr.", key[5:]))
                self.log.add("result", Msg("Abstimmung beendet"), key[5:], game="go" if key in go else "chess")
        words = {"crash": Msg("Abstürze"), "stall": Msg("Hänger"), "illegal": Msg("illegale Züge"),
                 "time": Msg("Zeitüberschreitungen")}
        for key, folder in now.items():
            if folder:
                for kind in sorted(self.problems(folder)):
                    if [key, kind] not in self.data["told"]:
                        self.data["told"].append([key, kind])
                        out.append(Msg("Achtung, „%s“ meldet %s.", self.title(key, folder), words[kind]))
                        self.log.add("problem", Msg("Problem in Partien"), self.title(key, folder), words[kind],
                                     game="chess", run=key, tone="bad",
                                     details=self.details(folder, problems=True))
        with self.lock:
            self.data["running"], self.data["missing"] = now, missing
            self.data["planned"] = {k: v for k, v in planned.items() if k in now}
            self.data["told"] = self.data["told"][-100:]
            self.data["messages"] = ([{"time": time.time(), "text": t, "en": t.english(), "game": "go" if i in of_go else "chess"}
                                      for i, t in enumerate(out)]
                                     + self.data["messages"])[:10]
        self.save()
        return out

    def watch(self, every=60):
        while True:
            try:
                processes = subprocess.run(["ps", "-axww", "-o", "etime=,command="], capture_output=True,
                                           text=True).stdout
                for text in self.check(processes):
                    if self.notify:
                        show(text, self.heading)
            except Exception as error:  # the page must live on
                print("Meldungen: %r" % error, file=sys.stderr, flush=True)
            time.sleep(every)

    def start(self):
        threading.Thread(target=self.watch, daemon=True).start()
