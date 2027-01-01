"""Stopping and continuing tests from the web page. Off unless the server runs with --allow-control.

Only runs that already exist below the test folder can be touched (prepared with "sprt.py start
--dry-run" or "gomatch.py prepare", or stopped ones), and only with "resume" and "stop" of the tool
that made them. The page cannot start other programs. Every request needs the token that the server printed when it started."""

import hmac
import json
import os
import secrets
import shutil
import subprocess
import sys
import time

SPRT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sprt", "sprt.py")
GOMATCH = os.path.join(os.path.dirname(SPRT), "gomatch.py")
ACTIONS = ("resume", "stop")
TRASH = ".geloescht"  # hidden, so that no page lists what is in it
# What a run has written; everything else in its folder is what it needs to start again.
RESULTS = {"sprt": ("output.txt", "games.pgn", "fastchess.log", "events.ndjson", "monitor.log", "confirm.log",
                    "summary.txt", "pid", "state.json",
                    ".games"),
           "go": ("output.txt", "events.ndjson", "state.txt", "pid", "results.ndjson", "sgf", ".pairs")}


class Control:
    def __init__(self, root, config=None, token=None):
        self.root = os.path.realpath(root)
        self.config = config
        self.token = token or os.environ.get("BENCHLAB_TOKEN") or secrets.token_urlsafe(12)

    def allowed(self, token):
        return bool(token) and hmac.compare_digest(token.encode(), self.token.encode())

    def runs(self):
        """[{"id", "state": "running" | "prepared" | "stopped", "changed"}] of every run of sprt.py."""
        return sorted((self.describe(f) for f in self.folders()), key=lambda r: -r["changed"])[:30]

    def folders(self):
        """The folders below the test folder that hold a run."""
        out = []

        def walk(folder, depth):
            try:
                entries = list(os.scandir(folder))
            except OSError:
                return
            if any(e.name == "run.json" for e in entries):
                out.append(folder)
                return
            for e in entries:
                if depth and e.is_dir(follow_symlinks=False) and not e.name.startswith("."):
                    walk(e.path, depth - 1)
        walk(self.root, 4)
        return out

    def describe(self, folder):
        sys.path.append(os.path.dirname(SPRT))
        import gomatch
        import sprt
        running = gomatch.running_pid(folder) if gomatch.read(folder) else sprt.running_pid(folder)
        state = "running" if running else \
            "stopped" if os.path.isfile(os.path.join(folder, "output.txt")) else "prepared"
        return {"id": os.path.relpath(folder, self.root), "state": state,
                "changed": os.path.getmtime(os.path.join(folder, "run.json"))}

    @staticmethod
    def command(folder, action, config=None):
        """The call of the tool that made the run."""
        sys.path.append(os.path.dirname(SPRT))
        import gomatch
        if gomatch.read(folder):
            return [sys.executable, GOMATCH, action, folder]
        return [sys.executable, SPRT] + (["--config", config] if config else []) + [action, folder]

    def folder(self, key):
        """The folder of a run that these tools made, or None."""
        folder = os.path.realpath(os.path.join(self.root, key or ""))
        ok = folder.startswith(self.root + os.sep) and os.path.isfile(os.path.join(folder, "run.json")) \
            and TRASH not in os.path.relpath(folder, self.root).split(os.sep)
        return folder if ok else None

    def _trash(self, key):
        """A new, empty folder for what is taken away. Nothing is erased: a wrong click can be undone."""
        name = "%s_%s" % (time.strftime("%Y%m%d_%H%M%S"), key.strip("/").replace(os.sep, "_"))
        base = target = os.path.join(self.root, TRASH, name)
        n = 1
        while os.path.exists(target):
            n += 1
            target = "%s_%d" % (base, n)
        os.makedirs(target)
        return target

    def halt(self, key):
        """(done, message): the run does not run any more."""
        folder = self.folder(key)
        if not folder:
            return False, "no such run"
        if self.describe(folder)["state"] != "running":
            return True, ""
        done, message = self.act("stop", key)
        if done and self.describe(folder)["state"] != "running":
            return True, ""
        return False, message

    def reset(self, key):
        """(done, message): stops the run and puts it back to "prepared"; its results go to the trash."""
        done, message = self.halt(key)
        if not done:
            return done, message
        folder = self.folder(key)
        sys.path.append(os.path.dirname(SPRT))
        import gomatch
        go = gomatch.read(folder)
        try:
            config = None
            if not go:
                first = os.path.join(folder, "initial.json")  # as "start" wrote it
                with open(first if os.path.isfile(first) else os.path.join(folder, "state.json"),
                          encoding="utf-8") as f:
                    config = json.load(f)
                config["stats"] = {}
            trash = self._trash(key)
            for name in RESULTS["go" if go else "sprt"]:
                if os.path.exists(os.path.join(folder, name)):
                    os.rename(os.path.join(folder, name), os.path.join(trash, name))
            if go:
                shutil.copy2(os.path.join(folder, "run.json"), trash)
                go.pop("started", None)
                go.pop("games_before", None)
                gomatch.write(folder, go)
            else:
                with open(os.path.join(folder, "state.json"), "w", encoding="utf-8") as f:
                    json.dump(config, f, indent=2)
        except (OSError, ValueError) as e:
            return False, str(e)
        return True, ""

    def delete(self, key):
        """(done, message): stops the run and moves its whole folder to the trash."""
        done, message = self.halt(key)
        if not done:
            return done, message
        folder = self.folder(key)
        try:
            trash = self._trash(key)
            os.rmdir(trash)
            os.rename(folder, trash)
        except OSError as e:
            return False, str(e)
        return True, ""

    def act(self, action, key):
        """(done, message)"""
        folder = os.path.realpath(os.path.join(self.root, key))
        if action not in ACTIONS:
            return False, "unknown action"
        if not folder.startswith(self.root + os.sep) or not os.path.isfile(os.path.join(folder, "run.json")):
            return False, "no such run"
        command = self.command(folder, action, self.config)
        try:
            p = subprocess.run(command, cwd=self.root, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                               timeout=90)
        except (OSError, subprocess.TimeoutExpired) as e:
            return False, str(e)
        return p.returncode != 2, (p.stdout + p.stderr).strip()[-2000:]
