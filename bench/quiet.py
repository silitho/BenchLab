#!/usr/bin/env python3
"""Runs a speed measurement on a quiet machine: frees the computer, measures, restores it.

    python3 bench/quiet.py --root <test folder> -- ./engine bench

The three commands come from [bot] in benchlab.ini:
  idle_command     exit code 0 means "nothing is playing right now"; asked until it says so
  quiet_command    stops or slows down whatever else computes (a playing bot, for example)
  restore_command  brings it back; runs even if the measurement fails or is interrupted
The exit code is that of the measurement; 2 if it could not be started or nothing was restored."""

import argparse
import os
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import benchlab_config  # noqa: E402


def fail(text):
    print("ERROR: " + text, file=sys.stderr)
    return 2


def shell(command, folder):
    return subprocess.run(command, shell=True, cwd=folder).returncode


def interrupted(number, frame):
    raise KeyboardInterrupt


def main():
    p = argparse.ArgumentParser(description="Speed measurement on a quiet machine.")
    p.add_argument("--root", default=".", help="test folder with benchlab.ini")
    p.add_argument("--config")
    p.add_argument("--max-wait", type=float, default=30, help="minutes to wait for idle_command (default 30)")
    p.add_argument("--poll", type=float, default=10, help="seconds between two asks of idle_command")
    p.add_argument("command", nargs=argparse.REMAINDER, help="-- followed by the measurement")
    a = p.parse_args()
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not command:
        return fail("no measurement given")
    try:
        config = benchlab_config.load(a.config, a.root)
    except ValueError as e:
        return fail(str(e))
    idle, quiet, restore = (config.get("bot", k) for k in ("idle_command", "quiet_command", "restore_command"))
    if bool(quiet) != bool(restore):
        return fail("quiet_command and restore_command belong together")
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    code, restored = 2, True
    try:
        deadline = time.monotonic() + 60 * a.max_wait
        while idle and shell(idle, config.folder) != 0:
            if time.monotonic() >= deadline:
                return fail("still busy after %g minutes, nothing was changed" % a.max_wait)
            time.sleep(a.poll)
        try:
            if quiet and shell(quiet, config.folder) != 0:
                fail("quiet_command failed, nothing was measured")
            else:
                try:
                    code = subprocess.run(command).returncode
                except OSError as e:
                    fail(str(e))
        finally:
            if restore:
                # A second Ctrl+C must not leave the machine slowed down.
                signal.signal(signal.SIGINT, signal.SIG_IGN)
                restored = shell(restore, config.folder) == 0
    except KeyboardInterrupt:
        fail("interrupted")
        code = 2
    if not restored:
        return fail("restore_command failed, please check by hand: " + restore)
    return code


if __name__ == "__main__":
    sys.exit(main())
