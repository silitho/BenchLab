#!/usr/bin/env python3
"""Go matches of sigo-match (the program of SiGo) for the queue: prepare them, start and stop them.

    python3 sprt/gomatch.py prepare --name change -- /path/sigo-match --new ./new --base ./base --games 200
    python3 sprt/gomatch.py resume runs/change_20261229_120000
    python3 sprt/gomatch.py stop runs/change_20261229_120000

    python3 sprt/gomatch.py tournament engines/go/a engines/go/b engines/go/c --knockout   # or --swiss 3

"tournament" needs only the engines (round robin; --gauntlet, --knockout, --swiss ROUNDS) and starts at
once, with --dry-run it only prepares. "prepare" writes run.json into a new folder and starts nothing; queuerun.py and the page start such a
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

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import benchlab_config  # noqa: E402
import cupplan  # noqa: E402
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


def planned(info):
    """plan() of a run: a knockout or Swiss tournament has its own number of games."""
    out = plan(info["sigo"])
    if info.get("cup"):
        out.update(games=cupplan.planned_games(info["cup"]), concurrency=info.get("concurrency") or 1, sprt=False)
    return out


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


def games_played(folder, info):
    if not info.get("cup"):
        return 2 * pairs_played(folder)
    try:
        with open(os.path.join(folder, "results.ndjson"), "rb") as f:
            return f.read().count(b"\n")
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
    info.update(started=time.time(), games_before=games_played(folder, info))
    write(folder, info)
    events = os.path.join(folder, "events.ndjson")
    if info.get("cup"):
        command = [sys.executable, os.path.join(HERE, "gocup.py"), "run", events]
    else:
        command = info["sigo"] + ([] if "--sgf" in info["sigo"] else ["--sgf", os.path.join(folder, "sgf")]) \
            + ["--state", os.path.join(folder, "state.txt"), "--events", events]
    # GTP does not pass the rules on, so the engines' start scripts read them here (SPEC GOCUP-6)
    words = info["sigo"]
    rules = words[words.index("--rules") + 1] if "--rules" in words[:-1] else "chinese"
    output = os.path.join(folder, "output.txt")
    with open(output, "ab") as out:
        at = out.tell()
        p = subprocess.Popen(command, cwd=info.get("cwd") or None, stdin=subprocess.DEVNULL, stdout=out,
                             stderr=subprocess.STDOUT, start_new_session=True,
                             env=dict(os.environ, BENCHLAB_GO_RULES=rules))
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


def time_value(value):
    """The --time of sigo-match for "st=S", "G+B" (Fischer), "G,P,S" or "byoyomi:G,P,N"; whole seconds."""
    n = r"\d{1,6}"
    m = re.fullmatch(r"st=(%s)" % n, value)
    if m and int(m.group(1)):
        return "0,%d,1" % int(m.group(1))
    m = re.fullmatch(r"(%s)\+(%s)" % (n, n), value)
    if m and int(m.group(1)):
        return "fischer:%s,%s" % m.groups()
    if re.fullmatch(r"(byoyomi:)?%s,%s,%s" % (n, n, n), value):
        return value
    raise ValueError("--time wants st=SECONDS, MAIN+INCREMENT, MAIN,PERIOD,STONES or byoyomi:MAIN,PERIOD,N "
                     "in whole seconds, not " + value)


# The rules sigo-match can count, each with its usual komi (SPEC GOCUP-6).
RULES = {"chinese": 7.5, "japanese": 6.5, "korean": 6.5, "aga": 7.5, "new-zealand": 7.0, "tromp-taylor": 7.5}


def tournament(a):
    config = benchlab_config.load(a.config)
    program = a.sigo_match or config.get("paths", "sigo_match") or benchlab_config.which("sigo-match")
    program = program and shutil.which(program)
    if not program:
        raise ValueError("sigo-match not found; set [paths] sigo_match in benchlab.ini or use --sigo-match")
    paths = [os.path.abspath(shutil.which(e) or e) for e in a.engines]
    for path in paths:
        if not os.access(path, os.X_OK) or not os.path.isfile(path):
            raise ValueError("cannot be run: " + path)
        if re.search(r"\s", path):
            raise ValueError("sigo-match takes no path with spaces: " + path)
    names = [os.path.basename(p) for p in paths]
    if len(names) < 3:
        raise ValueError("a tournament needs three or more engines")
    if len(set(names)) != len(names):
        raise ValueError("two engines have the same file name")
    kind = "knockout" if a.knockout else "swiss" if a.swiss is not None else "gauntlet" if a.gauntlet else "roundrobin"
    games = a.games if a.games is not None else 4 if kind == "knockout" else 2
    if games < 2 or games % 2:
        raise ValueError("--games is the number of games per pairing or match: even and at least 2")
    if kind == "knockout" and len(names) > 64:
        raise ValueError("a knockout has 3 to 64 engines")
    if kind == "swiss" and not 1 <= a.swiss <= cupplan.swiss_rounds_limit(len(names)):
        raise ValueError("--swiss wants 1 to %d rounds for %d engines" % (len(names) - 1, len(names)))
    if not re.fullmatch(r"[\w.-]+", a.name):
        raise ValueError("--name may contain letters, digits, '.', '_' and '-' only")
    engines = {n: ["name=" + n, "cmd=" + p] for n, p in zip(names, paths)}
    for setting in a.set or ():
        path, _, value = setting.rpartition(":tc=")
        name = os.path.basename(path)
        if name not in engines:
            raise ValueError("--set wants ENGINE:tc=TIME for an engine of the tournament, not " + setting)
        engines[name].append("tc=" + time_value(value))
    komi = RULES[a.rules] if a.komi is None else a.komi
    options = ["--size", str(a.size), "--komi", "%g" % komi, "--rules", a.rules, "--time", time_value(a.time)]
    if a.openings:
        if not os.path.exists(a.openings):
            raise ValueError("no such openings: " + a.openings)
        options += ["--openings", os.path.abspath(a.openings)]
        if a.opening_plies:
            options += ["--opening-plies", str(a.opening_plies)]
    concurrency = a.concurrency or max(1, (os.cpu_count() or 2) // 2)
    command = [os.path.abspath(program)]
    for name in names:
        command += ["--engine"] + engines[name]
    command += options
    info = {"title": a.title or a.name, "text": a.text, "cwd": os.getcwd()}
    if kind in ("knockout", "swiss"):
        # seeded by the ratings of [reference]; the others follow in the order named (SPEC KO-2)
        rating = config.ratings()
        seeds = sorted(names, key=lambda n: (-rating.get(n.lower(), float("-inf")), names.index(n)))
        info.update(cup={"kind": kind, "seeds": seeds, "games": games, "rounds": a.swiss or 0},
                    engines=engines, options=options, concurrency=concurrency)
        command += ["--concurrency", str(concurrency)]
    else:
        command += ["--tournament", kind, "--rounds", str(games // 2), "--concurrency", str(concurrency)]
    info["sigo"] = command
    folder = os.path.abspath(os.path.join(a.runs, "%s_%s" % (a.name, time.strftime("%Y%m%d_%H%M%S"))))
    os.makedirs(folder)
    write(folder, info)
    print("Folder: " + os.path.relpath(folder))
    jsonout.add(folder=folder)
    if a.dry_run:
        return 0
    return resume(argparse.Namespace(folder=folder, settle=2))


def main():
    p = argparse.ArgumentParser(description="Prepare, start and stop Go matches of sigo-match.")
    sub = p.add_subparsers(dest="action", required=True)
    s = sub.add_parser("prepare", help="set up a run without starting it")
    s.add_argument("--name", default="go", help="name of the run folder")
    s.add_argument("--title", help="shown on the pages; default: the name")
    s.add_argument("--text", help="what is being tested")
    s.add_argument("--runs", default="runs", help="folder of the runs")
    s.add_argument("command", nargs=argparse.REMAINDER, help="-- sigo-match and its options")
    s = sub.add_parser("tournament", help="a tournament of three or more engines")
    s.add_argument("engines", nargs="+", help="programs that speak GTP; the first is the engine under test")
    kind = s.add_mutually_exclusive_group()
    kind.add_argument("--gauntlet", action="store_true", help="the first engine against all others")
    kind.add_argument("--knockout", action="store_true", help="matches in rounds, the loser is out")
    kind.add_argument("--swiss", type=int, metavar="ROUNDS", help="Swiss system over this many rounds")
    s.add_argument("--games", type=int, help="games per pairing or match, even (2, knockout 4)")
    s.add_argument("--size", type=int, choices=(9, 13, 19), default=9)
    s.add_argument("--rules", choices=list(RULES), default="chinese", help="the engines get them as BENCHLAB_GO_RULES")
    s.add_argument("--komi", type=float, help="default: the usual one of the rules")
    s.add_argument("--time", default="st=1", help="st=S, MAIN+INCREMENT, MAIN,PERIOD,STONES, byoyomi:MAIN,PERIOD,N")
    s.add_argument("--set", action="append", metavar="ENGINE:tc=TIME", help="own time control of one engine")
    s.add_argument("--openings", help="text file, SGF file or folder of SGF files")
    s.add_argument("--opening-plies", type=int)
    s.add_argument("--concurrency", type=int, help="games at the same time (half the cores)")
    s.add_argument("--sigo-match", help="default: benchlab.ini, then PATH")
    s.add_argument("--config", help="benchlab.ini to read")
    s.add_argument("--name", default="tournament", help="name of the run folder")
    s.add_argument("--title", help="shown on the pages; default: the name")
    s.add_argument("--text", help="what is being tested")
    s.add_argument("--runs", default="runs", help="folder of the runs")
    s.add_argument("--dry-run", action="store_true", help="prepare only")
    for name, text in (("resume", "start or continue a run"), ("stop", "stop a running run")):
        s = sub.add_parser(name, help=text)
        s.add_argument("folder")
        if name == "resume":
            s.add_argument("--settle", type=float, default=2, help="seconds to wait for an error at the start")
    a = p.parse_args()
    return {"prepare": prepare, "tournament": tournament, "resume": resume, "stop": stop}[a.action](a)


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
