"""Stopping and continuing tests from the web page. Off unless the server runs with --allow-control.

Only runs that already exist below the test folder can be touched (prepared with "sprt.py start
--dry-run" or "gomatch.py prepare", or stopped ones), and only with "resume" and "stop" of the tool
that made them. The page cannot start other programs. Every request needs the token that the server printed when it started."""

import hmac
import os
import secrets
import subprocess
import sys

SPRT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sprt", "sprt.py")
GOMATCH = os.path.join(os.path.dirname(SPRT), "gomatch.py")
ACTIONS = ("resume", "stop")


class Control:
    def __init__(self, root, config=None, token=None):
        self.root = os.path.realpath(root)
        self.config = config
        self.token = token or os.environ.get("BENCHLAB_TOKEN") or secrets.token_urlsafe(12)

    def allowed(self, token):
        return bool(token) and hmac.compare_digest(token.encode(), self.token.encode())

    def runs(self):
        """[{"id", "state": "running" | "prepared" | "stopped", "changed"}] of every run of sprt.py."""
        out = []

        def walk(folder, depth):
            try:
                entries = list(os.scandir(folder))
            except OSError:
                return
            if any(e.name == "run.json" for e in entries):
                out.append(self.describe(folder))
                return
            for e in entries:
                if depth and e.is_dir(follow_symlinks=False) and not e.name.startswith("."):
                    walk(e.path, depth - 1)
        walk(self.root, 4)
        return sorted(out, key=lambda r: -r["changed"])[:30]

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
