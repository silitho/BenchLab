"""Messages when a test ends or goes wrong: shown on the page and on this computer.

A thread of the server looks once a minute. It reads what the page reads anyway and starts no engine."""

import json
import os
import re
import subprocess
import sys
import threading
import time

import analysis
import bayesview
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


class Events:
    def __init__(self, matches, tunings, state_file=None, title="BenchLab", notify=True):
        self.matches, self.tunings = matches, tunings
        self.heading, self.notify = title, notify
        self.bayes = bayesview.Views(matches.root)
        self.state_file = state_file
        self.names = dict  # {folder below the test folder: title of its queue entry}
        self.lock = threading.Lock()
        self.data = {"running": {}, "missing": [], "told": [], "messages": [], "planned": {}}
        if state_file:
            try:
                with open(state_file, encoding="utf-8") as f:
                    self.data.update(json.load(f))
            except (OSError, ValueError):
                pass

    def messages(self):
        with self.lock:
            kept = list(self.data["messages"])
        names = self.names()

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
        return {"bayes:" + b["id"]: b["total"] for b in self.bayes.runs(processes) if b["running"]}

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
        before = self.data["running"]
        missing = []
        for key, folder in before.items():
            if key in now:
                continue
            if key not in self.data["missing"]:  # once more in a minute: a resume takes a moment
                now[key] = folder
                missing.append(key)
            elif key.startswith("bayes:"):
                of_go += [len(out)] if key in go else []
                out.append(self.searched(key, planned[key]))
            elif folder:
                out.append(Msg("„%s“ %s", self.title(key, folder), self.outcome(folder)))
            else:
                of_go += [len(out)] if key in go else []
                out.append(Msg("Die Parameter-Abstimmung (%s) läuft nicht mehr.", key[5:]))
        words = {"crash": Msg("Abstürze"), "stall": Msg("Hänger"), "illegal": Msg("illegale Züge"),
                 "time": Msg("Zeitüberschreitungen")}
        for key, folder in now.items():
            if folder:
                for kind in sorted(self.problems(folder)):
                    if [key, kind] not in self.data["told"]:
                        self.data["told"].append([key, kind])
                        out.append(Msg("Achtung, „%s“ meldet %s.", self.title(key, folder), words[kind]))
        with self.lock:
            self.data["running"], self.data["missing"] = now, missing
            self.data["planned"] = {k: v for k, v in planned.items() if k in now}
            self.data["told"] = self.data["told"][-100:]
            self.data["messages"] = ([{"time": time.time(), "text": t, "en": t.english(), "game": "go" if i in of_go else "chess"}
                                      for i, t in enumerate(out)]
                                     + self.data["messages"])[:10]
        if self.state_file:
            try:
                with open(self.state_file, "w", encoding="utf-8") as f:
                    json.dump(self.data, f)
            except OSError:
                pass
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
