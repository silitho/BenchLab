"""Win rates for finished Go games (ME-869). sigo-match records moves and times only, so a GTP engine
goes through the stored moves afterwards ("lz-analyze", as SiGo, Leela Zero and KataGo know it). It does
so by itself, one game after the other, and never while a test or a speed measurement runs."""

import hashlib
import json
import os
import queue
import re
import shlex
import shutil
import subprocess
import threading
import time

import machine

# the first candidate of an info line is the best one; its win rate is that of the side to move
WINRATE = re.compile(r"info move \S+ visits \d+(?: \S+ [^ ]+)*? winrate (\d+(?:\.\d+)?)")


class Failed(Exception):
    pass


class Engine:
    def __init__(self, command):
        # low priority: the page and whatever else the computer does go first
        nice = ["nice", "-n", "10"] if shutil.which("nice") else []
        if not shutil.which(command[0]):
            raise Failed("cannot be run: " + command[0])
        self.process = subprocess.Popen(nice + command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.lines = queue.Queue()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.process.stdout:
            self.lines.put(line.strip())
        self.lines.put(None)

    def _write(self, text):
        try:
            self.process.stdin.write(text + "\n")
            self.process.stdin.flush()
        except (OSError, ValueError):
            raise Failed("the engine has ended")

    def _line(self, timeout=60):
        try:
            line = self.lines.get(timeout=timeout)
        except queue.Empty:
            raise Failed("the engine does not answer")
        if line is None:
            raise Failed("the engine has ended")
        return line

    def _response(self):
        """The next answer, up to its empty line."""
        first = ""
        while not first:
            first = self._line()
        while self._line():
            pass
        return first

    def send(self, command):
        self._write(command)
        answer = self._response()
        if not answer.startswith("="):
            raise Failed("%s: %s" % (command, answer))

    def winrate(self, colour, seconds):
        """Win rate in percent of the colour to move, None if the engine says nothing about it."""
        self._write("lz-analyze %s 10" % colour)
        answer = self._line()
        if answer.startswith("?"):
            self._line()
            raise Failed("the engine does not know lz-analyze")
        found, end = WINRATE.search(answer), time.time() + seconds
        while time.time() < end or not found and time.time() < end + 2:
            try:
                line = self.lines.get(timeout=0.05)
            except queue.Empty:
                continue
            if line is None:
                raise Failed("the engine has ended")
            found = WINRATE.search(line) or found
        self._write("name")  # any input stops the analysis
        while True:
            line = self._line()
            if not line:
                break
            found = WINRATE.search(line) or found
        self._response()
        return min(100.0, float(found[1]) / 100) if found else None

    def close(self):
        try:
            self._write("quit")
            self.process.wait(5)
        except (Failed, subprocess.TimeoutExpired):
            self.process.kill()
            self.process.wait()
        self.process.stdin.close()
        self.process.stdout.close()


class Evaluations:
    def __init__(self, command, seconds, folder, go, lock, say=print):
        """command: the engine with its arguments, "" for none; folder: where results are kept, None
        keeps them in memory only; go: gorun.GoMatches, only read with the lock held."""
        self.command, self.seconds = shlex.split(command), seconds
        if self.command:
            self.command[0] = os.path.expanduser(self.command[0])
        self.folder, self.go, self.lock, self.say = folder, go, lock, say
        self.memory, self.wanted, self.wake = {}, [], threading.Event()
        self.engine = None

    def _name(self, key, number):
        return hashlib.sha1(("%s|%d" % (key, number)).encode()).hexdigest() + ".json"

    def load(self, key, number):
        name = self._name(key, number)
        if name not in self.memory and self.folder:
            try:
                with open(os.path.join(self.folder, name), encoding="utf-8") as f:
                    self.memory[name] = json.load(f)
            except (OSError, ValueError):
                pass
        return self.memory.get(name)

    def keep(self, key, number, entry):
        name = self._name(key, number)
        self.memory[name] = entry
        if self.folder:
            os.makedirs(self.folder, exist_ok=True)
            path = os.path.join(self.folder, name)
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                json.dump(entry, f)
            os.replace(path + ".tmp", path)

    def add(self, key, number, data):
        """Puts the win rates of Black into the plies of a replay; says "done", "waiting" or "off"."""
        entry = self.load(key, number)
        if entry and entry["moves"] == moves_of(data):
            for ply, value in zip(data["plies"], entry["winrate"]):
                if value is not None:
                    ply["winrate"] = value
            return "done"
        if not self.command:
            return "off"
        if (key, number) not in self.wanted:  # the game somebody looks at comes first
            self.wanted.insert(0, (key, number))
            del self.wanted[20:]
            self.wake.set()
        return "waiting"

    def busy(self):
        processes = machine.processes()
        if machine.measuring(processes):
            return True
        if any(re.search(machine.Patterns.test, command.split(" ")[0]) or
               re.search(r"(^|/)" + machine.SIGO_MATCH + "$", command.split(" ")[0]) for _, _, command in processes):
            return True
        # gorun reads the command lines as "ps" prints them
        text = "".join("0 %s\n" % command for _, _, command in processes)
        with self.lock:
            return bool(self.go.running(text))

    def next(self):
        """(key, number) of the next game without win rates: a wanted one, else of the newest match."""
        while self.wanted:
            key, number = self.wanted[0]
            if not self.load(key, number):
                return key, number
            self.wanted.pop(0)
        with self.lock:
            found = sorted(self.go.find().items(), key=lambda kv: -kv[1][2])
        for key, _ in found:
            if "fehlstart" in key.lower():
                continue
            with self.lock:
                run = self.go.get(key)
                numbers = sorted(run.games) if run else []
            for number in numbers:
                if not self.load(key, number):
                    return key, number
        return None

    def one(self):
        """Evaluates one game. False: nothing to do or a test runs."""
        if not self.command or self.busy():
            return False
        job = self.next()
        if not job:
            return False
        key, number = job
        with self.lock:
            run = self.go.get(key)
            data = run.replay(number) if run else None
            komi = run.start.get("komi", 7.5) if run else None
        if data:
            moves = moves_of(data)
            values = self.evaluate(data["size"], komi, moves)
            if values is None:  # a test has started; the game is done again later
                return False
            self.keep(key, number, {"moves": moves, "winrate": values})
        else:
            self.keep(key, number, {"moves": [], "winrate": []})
        if job in self.wanted:
            self.wanted.remove(job)
        return True

    def evaluate(self, size, komi, moves):
        """Win rate of Black before the first and after every move; None if a test came in between."""
        if not self.engine:
            self.engine = Engine(self.command)
        engine = self.engine
        engine.send("boardsize %d" % size)
        engine.send("komi %s" % komi)
        engine.send("clear_board")
        values, mover = [], moves[0][0] if moves else "b"
        for i in range(len(moves) + 1):
            if i:
                colour, vertex = moves[i - 1]
                if vertex.lower() != "resign":
                    engine.send("play %s %s" % (colour, vertex))
                mover = "w" if colour == "b" else "b"
            if i % 5 == 4 and self.busy():
                return None
            value = engine.winrate(mover, self.seconds)
            values.append(None if value is None else round(value if mover == "b" else 100 - value, 1))
        return values

    def stop(self):
        engine, self.engine = self.engine, None
        if engine:
            engine.close()

    def run(self, pause=30):
        said = None
        while True:
            try:
                while self.one():
                    pass
                wait = pause
            except Exception as e:  # the page must go on; try again later
                if str(e) != said:
                    said = str(e)
                    self.say("Go evaluation: %s" % e)
                self.wanted = self.wanted[1:]
                wait = 600
            self.stop()
            self.wake.wait(wait)
            self.wake.clear()

    def start(self):
        if self.command:
            threading.Thread(target=self.run, daemon=True).start()


def moves_of(data):
    return [[p["last"]["color"], p["last"]["move"]] for p in data["plies"][1:]]
