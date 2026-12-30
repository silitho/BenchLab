"""Evaluations of single positions by a UCI engine, for the opening balance.

The engine works aside, one position after the other, with one thread and the lowest priority, so that
running tests keep their processors. What it found is kept in a file."""

import json
import os
import shutil
import subprocess
import threading

DEPTH = 18
PATIENCE = 120  # seconds for one position; a slower engine is stopped


def score(info, black_to_move):
    """{"cp": n} or {"mate": n} seen from White, out of one info line; None without an exact score."""
    words = info.split()
    if "score" not in words or "lowerbound" in words or "upperbound" in words:
        return None
    at = words.index("score")
    kind, value = words[at + 1:at + 3]
    if kind not in ("cp", "mate"):
        return None
    return {kind: -int(value) if black_to_move else int(value)}


class Evaluations:
    def __init__(self, engine, store=None, depth=DEPTH):
        self.engine, self.store, self.depth = engine, store, depth
        self.known, self.thread, self.process = {}, None, None
        self.name = None
        if store:
            try:
                with open(store, encoding="utf-8") as f:
                    kept = json.load(f)
                if (kept["engine"], kept["depth"]) == (engine, depth):
                    self.known, self.name = kept["positions"], kept["name"]
            except (OSError, ValueError, KeyError, TypeError):
                pass

    def get(self, fens, now_measuring=False):
        """{fen: evaluation} of those already known; the others are computed aside."""
        missing = [f for f in fens if f not in self.known]
        if self.engine and missing and not now_measuring and not (self.thread and self.thread.is_alive()):
            self.thread = threading.Thread(target=self.compute, args=(missing,), daemon=True)
            self.thread.start()
        return {f: self.known[f] for f in fens if f in self.known}

    def compute(self, fens):
        command = [self.engine]
        if shutil.which("nice"):
            command = ["nice", "-n", "19"] + command
        try:
            self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                            stderr=subprocess.DEVNULL, text=True, bufsize=1)
        except OSError:
            return
        try:
            self.ask("uci", "uciok")
            self.ask("setoption name Threads value 1\nsetoption name Hash value 16\nisready", "readyok")
            for fen in fens:
                found = self.ask("position fen %s\ngo depth %d" % (fen, self.depth), "bestmove",
                                 fen.split()[1] == "b")
                if found:
                    self.known[fen] = found
                    self.save()
            self.process.stdin.write("quit\n")
            self.process.stdin.flush()
            self.process.wait(timeout=10)
        except (OSError, ValueError, EOFError, subprocess.TimeoutExpired):
            pass
        finally:
            if self.process.poll() is None:
                self.process.kill()
                self.process.wait()
            self.process.stdin.close()
            self.process.stdout.close()

    def ask(self, command, answer, black_to_move=False):
        """Sends a command and reads up to the answer; returns the last exact score on the way."""
        watchdog = threading.Timer(PATIENCE, self.process.kill)
        watchdog.start()
        try:
            self.process.stdin.write(command + "\n")
            self.process.stdin.flush()
            found = None
            for line in self.process.stdout:
                if line.startswith("id name "):
                    self.name = line[8:].strip()
                if line.startswith("info "):
                    found = score(line, black_to_move) or found
                if line.startswith(answer):
                    return found
            raise EOFError("the engine ended")
        finally:
            watchdog.cancel()

    def save(self):
        if not self.store:
            return
        try:
            with open(self.store, "w", encoding="utf-8") as f:
                json.dump({"engine": self.engine, "depth": self.depth, "name": self.name, "positions": self.known}, f)
        except OSError:
            pass
