#!/usr/bin/env python3
"""Plays a knockout or Swiss tournament (SPEC KO, SWISS): cupplan.py says who meets whom, fastchess
plays each game on its own. Started by sprt.py, not by hand:

    cup.py run <run folder>/state.json

The state file is the last argument so that sprt.running_pid finds this process like a fastchess. All
finished games go to games.pgn of the run (Round "round.match.game"), so that stop and resume simply
read what is there. SIGINT ends the games and keeps what is finished."""

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cupplan  # noqa: E402

RESULTS = ("1-0", "0-1", "1/2-1/2")
ROUND = re.compile(r'^\[Round "(\d+)\.(\d+)\.(\d+)"\]', re.M)
TAG = re.compile(r'^\[(White|Black|Result) "(.*)"\]', re.M)
ENDED = re.compile(r"^Finished game \d+ \(\S+ vs \S+\): \S+( \{.*\})?", re.M)


def games_of(text):
    """The games of a PGN text, each with its tags and moves."""
    return [g for g in re.split(r"(?m)^(?=\[Event )", text) if g.strip()]


def read_results(path):
    """{(round, match, game): (white, black, result)} of the finished games of a run."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return {}
    out = {}
    for game in games_of(text):
        where, tags = ROUND.search(game), dict(TAG.findall(game))
        if where and tags.get("Result") in RESULTS:
            out[tuple(map(int, where.groups()))] = (tags.get("White"), tags.get("Black"), tags["Result"])
    return out


def read_openings(path):
    """The start positions of the run's opening file: EPD lines or whole PGN games."""
    with open(path, encoding="utf-8", errors="replace") as f:
        if path.lower().endswith(".pgn"):
            return games_of(f.read())
        return [line for line in f if line.strip()]


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


class Game:
    """One running fastchess process in its own folder below <run>/.games."""

    def __init__(self, run, key, number, white, black, opening):
        self.key, self.number, self.white, self.black = key, number, white, black
        self.dir = os.path.join(run.out, ".games", str(number))
        shutil.rmtree(self.dir, ignore_errors=True)
        os.makedirs(self.dir)
        book = os.path.join(self.dir, "opening" + os.path.splitext(run.cfg["cup"]["openings"])[1])
        with open(book, "w", encoding="utf-8") as f:
            f.write(run.openings[opening % len(run.openings)].rstrip("\n") + "\n")
        cfg = json.loads(json.dumps(run.cfg))
        engines = {e["name"]: e for e in cfg["engines"]}
        state = os.path.join(self.dir, "state.json")
        cfg.update(engines=[engines[white], engines[black]], games=1, rounds=1, concurrency=1, type=0,
                   config_name=state, stats={})
        cfg["sprt"]["enabled"] = False
        cfg["opening"].update(file=book, order=0, start=1)
        cfg["pgn"]["file"] = os.path.join(self.dir, "game.pgn")
        cfg["log"]["engine_coms"] = False
        write_json(state, cfg)
        cmd = [run.info["fastchess"], "-config", "file=" + state, "outname=" + state]
        self.events = None
        if run.info.get("events"):
            self.events = os.path.join(self.dir, "events.ndjson")
            cmd += ["-events", "file=" + self.events, "info=true", "interval=500"]
        self.seen = 0
        self.output = os.path.join(self.dir, "output.txt")
        with open(self.output, "wb") as log:
            self.process = subprocess.Popen(cmd, cwd=run.out, stdin=subprocess.DEVNULL, stdout=log,
                                            stderr=subprocess.STDOUT)

    def new_events(self):
        """The events since the last call, numbered as the game of the tournament."""
        if not self.events or not os.path.isfile(self.events):
            return []
        with open(self.events, "rb") as f:
            f.seek(self.seen)
            data = f.read()
        data = data[:data.rfind(b"\n") + 1]
        self.seen += len(data)
        out = []
        for line in data.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("event", "").startswith("tournament"):
                continue
            event["game"] = self.number
            out.append(json.dumps(event))
        return out


class Cup:
    def __init__(self, state):
        self.out = os.path.dirname(os.path.abspath(state))
        with open(state, encoding="utf-8") as f:
            self.cfg = json.load(f)
        with open(os.path.join(self.out, "run.json"), encoding="utf-8") as f:
            self.info = json.load(f)
        self.plan = self.cfg["cup"]
        self.openings = read_openings(os.path.join(self.out, self.plan["openings"]))
        self.pgn = os.path.join(self.out, "games.pgn")
        self.events = os.path.join(self.out, "events.ndjson")
        self.results = read_results(self.pgn)
        self.running, self.stopping, self.failed = {}, False, False
        self.number = len(self.results)

    def stop(self, *unused):
        self.stopping = True
        for game in self.running.values():
            if game.process.poll() is None:
                game.process.send_signal(signal.SIGINT)

    def add_events(self, lines):
        if lines:
            with open(self.events, "a", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")

    def finish(self, game):
        self.add_events(game.new_events())
        with open(game.output, encoding="utf-8", errors="replace") as f:
            output = f.read()
        try:
            with open(os.path.join(game.dir, "game.pgn"), encoding="utf-8", errors="replace") as f:
                found = games_of(f.read())
        except OSError:
            found = []
        tags = dict(TAG.findall(found[0])) if found else {}
        result = tags.get("Result")
        ended = ENDED.search(output)
        # an interrupted game is played again
        if result not in RESULTS or self.stopping and not ended:
            if not self.stopping:
                self.failed = True
                print("Error: fastchess gave no result for game %d (%s vs %s):\n%s"
                      % (game.number, game.white, game.black, output[-2000:]), flush=True)
                self.stop()
            return
        text = re.sub(r'(?m)^\[Round ".*"\]', '[Round "%d.%d.%d"]' % game.key, found[0], count=1)
        with open(self.pgn, "a", encoding="utf-8") as f:
            f.write(text.rstrip("\n") + "\n\n")
        self.results[game.key] = (game.white, game.black, result)
        print("Finished game %d (%s vs %s): %s%s" % (game.number, game.white, game.black, result,
                                                     ended.group(1) or "" if ended else ""), flush=True)
        shutil.rmtree(game.dir, ignore_errors=True)

    def total(self, pending):
        """Games of the tournament as far as known: tie-breaks add to the planned ones."""
        return max(cupplan.planned_games(self.plan), len(self.results) + len(pending))

    def play(self):
        signal.signal(signal.SIGINT, self.stop)
        signal.signal(signal.SIGTERM, self.stop)
        if self.info.get("events"):  # this one begins with no game running
            self.add_events([json.dumps({"event": "tournament_started"})])
        state, changed = None, True
        while True:
            if changed:
                state, changed = cupplan.progress(self.plan, self.results), False
            if not self.stopping:
                for r, m, g, white, black, opening in state["pending"]:
                    if len(self.running) >= self.cfg["concurrency"]:
                        break
                    if (r, m, g) not in self.running:
                        self.number += 1
                        print("Started game %d of %d (%s vs %s)"
                              % (self.number, self.total(state["pending"]), white, black), flush=True)
                        self.running[r, m, g] = Game(self, (r, m, g), self.number, white, black, opening)
            if not self.running:
                break
            time.sleep(0.1)
            for key, game in list(self.running.items()):
                if game.process.poll() is None:
                    self.add_events(game.new_events())
                else:
                    del self.running[key]
                    self.finish(game)
                    changed = True
        if self.failed:
            return 2
        if state["early"]:
            print(state["early"], flush=True)
        if state["done"]:
            names = self.plan.get("names") or {}
            print("Tournament finished, winner: %s" % names.get(state["winner"], state["winner"]), flush=True)
            shutil.rmtree(os.path.join(self.out, ".games"), ignore_errors=True)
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
