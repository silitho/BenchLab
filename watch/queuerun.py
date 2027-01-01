#!/usr/bin/env python3
"""Starts the prepared runs in the order of the queue, one after the other.

    python3 watch/queuerun.py --root <test folder> --queue queue.json

It only starts runs that are prepared with "sprt.py start --dry-run" or
"gomatch.py prepare" (Go), only when nothing else is
testing or measuring on this computer, and never stops or restarts anything. Start it without
"nice": the matches inherit its priority. The spectator page (server.py --allow-control) reorders
the queue and pauses the automatic start; both are kept in the queue file.
"""

import argparse
import fcntl
import json
import os
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "sprt")]

import benchlab_config  # noqa: E402
import control  # noqa: E402
import gomatch  # noqa: E402
import machine  # noqa: E402
import queueplan  # noqa: E402
import sources  # noqa: E402

# Python programs that test or measure; "sprt.py" is busy unless it only looks.
TOOLS = ("spsa.py", "gotune.py", "bayes.py", "datagen.py", "speed.py", "depth.py", "parallel.py", "quiet.py", "epd.py", "check.py",
         "history.py")
# These only name a program in their arguments; what they start shows up as a process of its own.
ONLOOKERS = ("sh", "bash", "zsh", "dash", "grep", "pgrep", "tail", "less", "vim", "nano", "man", "ssh")
MATCH = re.compile(r"(^|[\s/])(fastchess|cutechess-cli|" + machine.SIGO_MATCH + r")(\s|$)")


def read(path):
    """The queue file; empty if there is none yet. A broken file raises ValueError."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {"items": []}
    if not isinstance(data, dict) or not isinstance(data.get("items", []), list) \
            or not all(isinstance(e, dict) for e in data.get("items", [])):
        raise ValueError("%s is not a queue file" % path)
    data.setdefault("items", [])
    return data


def write(path, data):
    """Replaces the file in one step, so that no reader sees half of it."""
    target = os.path.realpath(path)
    handle, temp = tempfile.mkstemp(dir=os.path.dirname(target), suffix=".tmp")
    with os.fdopen(handle, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.chmod(temp, os.stat(target).st_mode & 0o777 if os.path.exists(target) else 0o644)
    os.replace(temp, target)


def startable(root, folder):
    """Is `folder` below `root` a run that is prepared and was never started?"""
    if not folder:
        return False
    root = os.path.realpath(root)
    path = os.path.realpath(os.path.join(root, folder))
    needed = ("run.json",) if gomatch.read(path) else ("run.json", "state.json")
    return path.startswith(root + os.sep) and all(os.path.isfile(os.path.join(path, n)) for n in needed) \
        and not any(os.path.exists(os.path.join(path, n)) for n in ("output.txt", "events.ndjson"))


def following(entries, root):
    """The first entry that can be started, or None. `entries` are in the order of the queue."""
    for entry in entries:
        if not (entry.get("done") or entry.get("hold") or entry.get("not_before") or (entry.get("plan") or {}).get("kind") == "bench") \
                and startable(root, entry.get("folder")):
            return entry
    return None


def upcoming(data, root):
    """The entry that starts next, ordered as on the spectator page."""
    matches = sources.Matches(root)
    matches.find()
    return following(queueplan.automatic(data["items"], {}, matches.waiting), root)


def busy(root, found=None):
    """Why nothing may be started now, or None."""
    found = machine.processes() if found is None else found
    for run in control.Control(root).runs():
        if run["state"] == "running":
            return "running: " + run["id"]
    for pid, _, command in found:
        if pid == os.getpid():
            continue
        words = command.split()
        names = [os.path.basename(w) for w in words]
        if words and names[0].lstrip("-") in ONLOOKERS:
            continue
        if MATCH.search(command):
            return "a match is running"
        if words and names[0].lower().startswith("python"):
            if "cup.py" in names or "gocup.py" in names:
                return "a match is running"
            if any(n in TOOLS for n in names[1:]):
                return "a test or measurement is running"
            if "sprt.py" in names and not {"status", "monitor", "preview", "stop"} & set(words):
                return "sprt.py is at work"
    if machine.measuring(found):
        return "a speed measurement is running"
    return None


def start(root, folder, config=None):
    """(done, message) of "resume" for a prepared run."""
    command = control.Control.command(os.path.join(os.path.realpath(root), folder), "resume", config)
    p = subprocess.run(command, cwd=root, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return p.returncode != 2, (p.stdout + p.stderr).strip()[-2000:]


def step(root, path, config=None):
    """Starts the next run if the computer is free. Returns a line about it, or None."""
    data = read(path)
    if data.get("paused") or busy(root):
        return None
    entry = upcoming(data, root)
    if not entry:
        return None
    done, message = start(root, entry["folder"], config)
    if done:
        return "started " + entry["folder"]
    # Something is wrong; going on would use up the whole queue.
    data = read(path)
    data.update(paused=True, error="%s: %s" % (entry["folder"], message[-500:]))
    write(path, data)
    return "could not start %s, paused:\n%s" % (entry["folder"], message)


def lock(path):
    """Holds the lock of the queue file, or None if another queuerun has it."""
    handle = open(path + ".lock", "a")
    for _ in range(5):  # running() takes it for a moment
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return handle
        except OSError:
            time.sleep(0.2)
    handle.close()
    return None


def running(path):
    """Is a queuerun at work for this queue file?"""
    try:
        with open(path + ".lock") as handle:
            fcntl.flock(handle, fcntl.LOCK_SH | fcntl.LOCK_NB)
        return False
    except FileNotFoundError:
        return False
    except OSError:
        return True


def main():
    p = argparse.ArgumentParser(description="Starts prepared runs in the order of the queue.")
    p.add_argument("--root", required=True, help="test folder, as for server.py")
    p.add_argument("--queue", required=True, help="the queue file of server.py")
    p.add_argument("--config", help="default: benchlab.ini in --root")
    p.add_argument("--interval", type=float, default=30, help="seconds between two looks")
    p.add_argument("--once", action="store_true", help="look once, start at most one run and end")
    p.add_argument("--list", action="store_true", help="only say what would start next")
    a = p.parse_args()
    root, path = os.path.realpath(a.root), os.path.abspath(a.queue)
    config = os.path.abspath(a.config) if a.config else None
    try:
        settings = benchlab_config.load(config, root)
        if not config and os.path.isfile(os.path.join(root, "benchlab.ini")):
            config = os.path.join(root, "benchlab.ini")
        queueplan.TICKET = settings.get("project", "ticket_pattern")
        machine.Patterns.measure = settings.get("engine", "measure_pattern")
        data = read(path)
    except (OSError, ValueError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 2
    if a.list:
        entry = upcoming(data, root)
        print("next: %s" % (entry["folder"] if entry else "nothing prepared"))
        print("now: %s" % ("paused" if data.get("paused") else busy(root) or "free"))
        return 0
    held = lock(path)
    if not held:
        print("ERROR: another queuerun.py works on %s" % path, file=sys.stderr)
        return 2
    if os.nice(0) > 0:
        print("WARNING: running with a lower priority (nice); the matches inherit it", flush=True)
    if data.get("paused"):
        print("The automatic start is paused (spectator page, or \"paused\" in the queue file).", flush=True)
    if a.once:
        line = step(root, path, config)
        print(line or "nothing started")
        return 0 if not line or line.startswith("started") else 2
    free = 0
    try:
        while True:
            try:
                # Free twice in a row: between two matches of one script there is a short gap.
                free = 0 if busy(root) else free + 1
                line = step(root, path, config) if free >= 2 else None
                if line:
                    free = 0
                    print(time.strftime("%Y-%m-%d %H:%M ") + line, flush=True)
            except (OSError, ValueError) as e:  # a file that is being edited by hand
                print("ERROR: %s" % e, flush=True)
            time.sleep(a.interval)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
