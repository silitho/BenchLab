"""Stopping and continuing tests from the web page. Off unless the server runs with --allow-control.

Only runs that already exist below the test folder can be touched (prepared with "sprt.py start
--dry-run", or stopped ones), and only with "sprt.py resume" and "sprt.py stop". The page cannot start
other programs. Every request needs the token that the server printed when it started."""

import hmac
import os
import secrets
import subprocess
import sys

SPRT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sprt", "sprt.py")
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
        import sprt
        state = "running" if sprt.running_pid(folder) else \
            "stopped" if os.path.isfile(os.path.join(folder, "output.txt")) else "prepared"
        return {"id": os.path.relpath(folder, self.root), "state": state,
                "changed": os.path.getmtime(os.path.join(folder, "run.json"))}

    def act(self, action, key):
        """(done, message)"""
        folder = os.path.realpath(os.path.join(self.root, key))
        if action not in ACTIONS:
            return False, "unknown action"
        if not folder.startswith(self.root + os.sep) or not os.path.isfile(os.path.join(folder, "run.json")):
            return False, "no such run"
        command = [sys.executable, SPRT] + (["--config", self.config] if self.config else []) + [action, folder]
        try:
            p = subprocess.run(command, cwd=self.root, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                               timeout=90)
        except (OSError, subprocess.TimeoutExpired) as e:
            return False, str(e)
        return p.returncode != 2, (p.stdout + p.stderr).strip()[-2000:]
