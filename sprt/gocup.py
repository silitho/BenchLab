#!/usr/bin/env python3
"""Plays a knockout or Swiss tournament of Go (SPEC GOCUP): cupplan.py says who meets whom, and every
pair of games (one opening, both colours) is played by its own sigo-match. Started by gomatch.py:

    gocup.py run <run folder>/events.ndjson

The events file is the last argument so that gomatch.running_pid finds this process. It holds the
events of all games with the numbers of the tournament; results.ndjson holds one line per finished
game, so that stop and resume simply read what is there. In cupplan's words "white" is the first
mover; here that is Black."""

import json
import math
import os
import shutil
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cupplan  # noqa: E402

RESULTS = "results.ndjson"


def read_results(folder):
    """{(round, match, game): (first mover, second mover, "1-0"|"0-1"|"1/2-1/2", number, Go result)}."""
    out = {}
    try:
        with open(os.path.join(folder, RESULTS), encoding="utf-8") as f:
            for line in f:
                try:
                    g = json.loads(line)
                    out[g["r"], g["m"], g["g"]] = (g["black"], g["white"], g["result"], g["n"], g["score"])
                except (ValueError, KeyError, TypeError):
                    pass  # a line cut off
    except OSError:
        pass
    return out


def progress(plan, results):
    return cupplan.progress(plan, {k: v[:3] for k, v in results.items()})


def clock(value):
    """The "time" entry of sigo-match's start event for a --time or tc= value."""
    if not value:
        return None
    system, _, numbers = value.rpartition(":")
    n = [int(x) for x in numbers.split(",")]
    if system == "byoyomi":
        return {"system": system, "main": n[0], "period": n[1], "stones": 0, "periods": n[2]}
    if system == "fischer":
        return {"system": system, "main": n[0], "period": 0, "stones": 0, "increment": n[1]}
    return {"main": n[0], "period": n[1], "stones": n[2]}


def option(words, name, default=None):
    return words[words.index(name) + 1] if name in words[:-1] else default


def start_event(info, resumed):
    plan, options = info["cup"], info["options"]
    names = plan["seeds"]
    times = []
    for name in names:
        own = next((w[3:] for w in info["engines"][name] if w.startswith("tc=")), None)
        times.append(clock(own or option(options, "--time")))
    return {"type": "start", "engines": names, "size": int(option(options, "--size", 9)),
            "komi": float(option(options, "--komi", 7.5)), "rules": option(options, "--rules", "chinese"),
            "resumed_pairs": resumed, "tournament": plan["kind"], "seeds": None, "rounds": plan["rounds"] or None,
            "games": cupplan.planned_games(plan), "time": times, "sprt": None, "referee": None}


def stats_event(results, first, second):
    """The figures of a pairing so far, in the form of sigo-match, without an SPRT."""
    wins = draws = losses = 0
    for black, white, result, _, _ in results.values():
        if {black, white} == {first, second}:
            if result == "1/2-1/2":
                draws += 1
            elif (result == "1-0") == (black == first):
                wins += 1
            else:
                losses += 1
    games = wins + draws + losses
    p = (wins + draws / 2) / games if games else 0.5
    elo = margin = 0.0
    if 0 < p < 1:
        elo = -400 * math.log10(1 / p - 1)
        deviation = math.sqrt((wins * (1 - p) ** 2 + draws * (0.5 - p) ** 2 + losses * p * p) / games / games)
        margin = 1.96 * deviation * 400 / (math.log(10) * p * (1 - p))
    return {"type": "stats", "first": first, "second": second, "games": games, "wins": wins, "losses": losses,
            "draws": draws, "elo": round(elo, 2), "margin": round(margin, 2), "llr": 0}


class Pair:
    """One sigo-match process that plays both colours of one opening."""

    def __init__(self, cup, where, first, second, opening, number):
        self.where, self.number, self.players = where, number, (first, second)
        self.dir = os.path.join(cup.out, ".pairs", "%d.%d.%d" % (where[0], where[1], opening))
        shutil.rmtree(self.dir, ignore_errors=True)
        os.makedirs(self.dir)
        self.events = os.path.join(self.dir, "events.ndjson")
        self.output = os.path.join(self.dir, "output.txt")
        cmd = [cup.info["sigo"][0]]
        for name in self.players:  # the first named has Black in the first game
            cmd += ["--engine"] + cup.info["engines"][name]
        cmd += cup.info["options"] + ["--games", "2", "--no-sprt", "--concurrency", "1",
                                      "--opening-start", str(opening + 1),
                                      "--events", self.events, "--sgf", os.path.join(self.dir, "sgf")]
        with open(self.output, "wb") as log:
            self.process = subprocess.Popen(cmd, cwd=cup.info.get("cwd") or None, stdin=subprocess.DEVNULL,
                                            stdout=log, stderr=subprocess.STDOUT)
        self.seen, self.games, self.finished = 0, {}, []  # its game number -> key; [(its number, ours)]

    def new_events(self):
        try:
            with open(self.events, "rb") as f:
                f.seek(self.seen)
                data = f.read()
        except OSError:
            return []
        data = data[:data.rfind(b"\n") + 1]
        self.seen += len(data)
        out = []
        for line in data.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") in ("game_start", "move", "game_end"):
                out.append(event)
        return out


class Cup:
    def __init__(self, events):
        self.events = os.path.abspath(events)
        self.out = os.path.dirname(self.events)
        with open(os.path.join(self.out, "run.json"), encoding="utf-8") as f:
            self.info = json.load(f)
        self.plan = self.info["cup"]
        self.results = read_results(self.out)
        self.number = max([v[3] for v in self.results.values()], default=0)
        self.running, self.stopping, self.failed = {}, False, False

    def stop(self, *unused):
        self.stopping = True
        for pair in self.running.values():
            if pair.process.poll() is None:
                pair.process.terminate()

    def write(self, event):
        with open(self.events, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, separators=(",", ":")) + "\n")

    def forward(self, pair):
        """Takes what the pair's sigo-match wrote: moves to the run's events, finished games also to the
        results. A game that is there already (after a stop) is played again and left out."""
        for event in pair.new_events():
            local = event.get("game")
            if event["type"] == "game_start":
                black, white = event["black"], event["white"]
                r, m, opening = pair.where
                for key, want in pair.wanted.items():
                    if want == (black, white) and key not in self.results:
                        pair.games[local] = key
            if local not in pair.games:
                continue
            number = pair.number + local
            event["game"] = number
            if event["type"] == "game_end":
                key = pair.games.pop(local)
                result = {"b": "1-0", "w": "0-1"}.get(event["winner"], "1/2-1/2")
                self.results[key] = (event["black"], event["white"], result, number, event["result"])
                with open(os.path.join(self.out, RESULTS), "a", encoding="utf-8") as f:
                    f.write(json.dumps({"r": key[0], "m": key[1], "g": key[2], "black": event["black"],
                                        "white": event["white"], "result": result, "n": number,
                                        "score": event["result"]}) + "\n")
                pair.finished.append((local, number))
                print("Finished game %d (%s vs %s): %s" % (number, event["black"], event["white"], event["result"]),
                      flush=True)
            self.write(event)

    def finish(self, pair):
        self.forward(pair)
        for local, number in pair.finished:
            source = os.path.join(pair.dir, "sgf", "%06d.sgf" % local)
            if os.path.isfile(source):
                os.makedirs(os.path.join(self.out, "sgf"), exist_ok=True)
                shutil.copy(source, os.path.join(self.out, "sgf", "%06d.sgf" % number))
        if pair.finished:
            self.write(stats_event(self.results, *sorted(pair.players, key=self.plan["seeds"].index)))
        if not self.stopping and any(key not in self.results for key in pair.wanted):
            self.failed = True
            with open(pair.output, encoding="utf-8", errors="replace") as f:
                print("Error: sigo-match gave no result (%s vs %s):\n%s" % (pair.players + (f.read()[-2000:],)),
                      flush=True)
            self.stop()
            return
        if not self.stopping:
            shutil.rmtree(pair.dir, ignore_errors=True)

    def play(self):
        signal.signal(signal.SIGINT, self.stop)
        signal.signal(signal.SIGTERM, self.stop)
        state = progress(self.plan, self.results)
        if not state["done"]:
            self.write(start_event(self.info, len(self.results) // 2))
        changed = False
        while True:
            if changed:
                state, changed = progress(self.plan, self.results), False
            if not self.stopping:
                wanted = {}
                for r, m, g, first, second, opening in state["pending"]:
                    wanted.setdefault((r, m, opening), {})[r, m, g] = (first, second)
                for where, games in wanted.items():
                    if len(self.running) >= self.info["concurrency"]:
                        break
                    if where not in self.running:
                        first, second = games[min(games)]
                        pair = Pair(self, where, first, second, where[2], self.number)
                        pair.wanted = games
                        self.number += 2
                        self.running[where] = pair
                        print("Started %s vs %s" % (first, second), flush=True)
            if not self.running:
                break
            time.sleep(0.1)
            for where, pair in list(self.running.items()):
                if pair.process.poll() is None:
                    self.forward(pair)
                else:
                    del self.running[where]
                    self.finish(pair)
                    changed = True
        if self.failed:
            return 2
        if state["early"]:
            print(state["early"], flush=True)
        if state["done"]:
            self.write({"type": "finished", "verdict": "none"})
            shutil.rmtree(os.path.join(self.out, ".pairs"), ignore_errors=True)
            print("Tournament finished, winner: %s" % state["winner"], flush=True)
            return 0
        return 3


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "run":
        sys.exit(__doc__)
    try:
        sys.exit(Cup(sys.argv[2]).play())
    except (OSError, ValueError, KeyError) as e:
        print("Error: %s: %s" % (type(e).__name__, e), flush=True)
        sys.exit(2)
