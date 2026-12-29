#!/usr/bin/env python3
"""Go matches of sigo-match (the program of SiGo) for the queue: prepare them, start and stop them.

    python3 sprt/gomatch.py prepare --name change -- /path/sigo-match --new ./new --base ./base --games 200
    python3 sprt/gomatch.py resume runs/change_20261229_120000
    python3 sprt/gomatch.py stop runs/change_20261229_120000

"prepare" writes run.json into a new folder and starts nothing; queuerun.py and the page start such a
run in the order of the queue. "resume" adds --state and --events, so that a stopped match goes on
where it was. Relative paths in the command are meant from the folder "prepare" was called in."""

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import jsonout  # noqa: E402

OWN = ("--state", "--events")  # "resume" sets these itself


def plan(command):
    """What the options of a sigo-match command say beforehand, with the defaults of sigo-match:
    {games (the most that can be played), concurrency, size, sprt, time: (main, period, stones) or None}."""
    value, engines = {}, 0
    for i, word in enumerate(command[1:], 1):
        if word == "--engine":
            engines += 1
        elif word == "--no-sprt":
            value[word] = True
        elif word.startswith("--") and i + 1 < len(command):
            value[word] = command[i + 1]

    def number(name, default):
        try:
            return max(1, int(value.get(name, default)))
        except ValueError:
            return default
    kind = value.get("--tournament") or ("roundrobin" if engines > 2 else None)
    if kind:
        n = max(engines, 2)
        seeds = min(number("--seeds", 1), n - 1)
        pairings = seeds * (n - seeds) if kind == "gauntlet" else n * (n - 1) // 2
        games = 2 * number("--rounds", 10) * pairings
    else:
        games = number("--games", 40000)
    try:
        clock = tuple(int(x) for x in value["--time"].split(","))
        clock = clock if len(clock) == 3 else None
    except (KeyError, ValueError):
        clock = None
    return {"games": games, "concurrency": number("--concurrency", max(1, (os.cpu_count() or 2) // 2)),
            "size": number("--size", 9), "sprt": not kind and "--no-sprt" not in value, "time": clock}


def read(folder):
    """run.json of a Go run, or None if the folder is none."""
    try:
        with open(os.path.join(folder, "run.json"), encoding="utf-8") as f:
            info = json.load(f)
        command = info["sigo"]
        return info if command and all(isinstance(w, str) for w in command) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def running_pid(folder):
    """Process id of the sigo-match of this run, or None. Checks that the id was not reused."""
    try:
        with open(os.path.join(folder, "pid"), encoding="ascii") as f:
            pid = int(f.read())
    except (OSError, ValueError):
        return None
    ps = subprocess.run(["ps", "-ww", "-o", "stat=,command=", "-p", str(pid)], capture_output=True, text=True).stdout
    events = os.path.join(os.path.realpath(folder), "events.ndjson")
    return pid if events in ps and not ps.startswith("Z") else None


def pairs_played(folder):
    """Finished game pairs in the state file (one line each after the line of the settings)."""
    try:
        with open(os.path.join(folder, "state.txt"), "rb") as f:
            return max(0, f.read().count(b"\n") - 1)
    except OSError:
        return 0


def write(folder, info):
    temp = os.path.join(folder, "run.json.tmp")
    with open(temp, "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(temp, os.path.join(folder, "run.json"))


def prepare(a):
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not command:
        raise ValueError("give the sigo-match command after --")
    if any(w.split("=")[0] in OWN for w in command):
        raise ValueError("leave out --state and --events; they are set when the run starts")
    if not re.fullmatch(r"[\w.-]+", a.name):
        raise ValueError("--name may contain letters, digits, '.', '_' and '-' only")
    program = shutil.which(command[0])
    if not program:
        raise ValueError("cannot be run: " + command[0])
    folder = os.path.abspath(os.path.join(a.runs, "%s_%s" % (a.name, time.strftime("%Y%m%d_%H%M%S"))))
    os.makedirs(folder)
    write(folder, {"title": a.title or a.name, "text": a.text, "cwd": os.getcwd(),
                   "sigo": [os.path.abspath(program)] + command[1:]})
    print("prepared: " + os.path.relpath(folder))
    jsonout.add(folder=folder)
    return 0


def resume(a):
    folder = os.path.realpath(a.folder)
    info = read(folder)
    if not info:
        raise ValueError("not a Go run: " + a.folder)
    if running_pid(folder):
        raise ValueError("already running: " + a.folder)
    info.update(started=time.time(), games_before=2 * pairs_played(folder))
    write(folder, info)
    command = info["sigo"] + ["--state", os.path.join(folder, "state.txt"),
                              "--events", os.path.join(folder, "events.ndjson")]
    output = os.path.join(folder, "output.txt")
    with open(output, "ab") as out:
        at = out.tell()
        p = subprocess.Popen(command, cwd=info.get("cwd") or None, stdin=subprocess.DEVNULL, stdout=out,
                             stderr=subprocess.STDOUT, start_new_session=True)
    with open(os.path.join(folder, "pid"), "w", encoding="ascii") as f:
        f.write(str(p.pid))
    try:
        code = p.wait(a.settle)
    except subprocess.TimeoutExpired:
        code = None
    if code:
        with open(output, "rb") as f:
            f.seek(at)
            raise ValueError("sigo-match ended at once:\n" + f.read().decode("utf-8", "replace")[-2000:])
    print("started: " + os.path.relpath(folder) if code is None else "finished: " + os.path.relpath(folder))
    return 0


def stop(a):
    folder = os.path.realpath(a.folder)
    pid = running_pid(folder)
    if not pid:
        print("not running")
        return 0
    os.kill(pid, signal.SIGTERM)  # finished pairs are in the state file already
    for _ in range(300):
        if not running_pid(folder):
            print("stopped: " + os.path.relpath(folder))
            return 0
        time.sleep(0.1)
    raise ValueError("sigo-match (process %d) did not end within 30 s" % pid)


def main():
    p = argparse.ArgumentParser(description="Prepare, start and stop Go matches of sigo-match.")
    sub = p.add_subparsers(dest="action", required=True)
    s = sub.add_parser("prepare", help="set up a run without starting it")
    s.add_argument("--name", default="go", help="name of the run folder")
    s.add_argument("--title", help="shown on the pages; default: the name")
    s.add_argument("--text", help="what is being tested")
    s.add_argument("--runs", default="runs", help="folder of the runs")
    s.add_argument("command", nargs=argparse.REMAINDER, help="-- sigo-match and its options")
    for name, text in (("resume", "start or continue a run"), ("stop", "stop a running run")):
        s = sub.add_parser(name, help=text)
        s.add_argument("folder")
        if name == "resume":
            s.add_argument("--settle", type=float, default=2, help="seconds to wait for an error at the start")
    a = p.parse_args()
    return {"prepare": prepare, "resume": resume, "stop": stop}[a.action](a)


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
