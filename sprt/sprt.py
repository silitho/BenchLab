#!/usr/bin/env python3
"""SPRT and fixed-length matches between builds of a UCI chess engine.

A sequential probability ratio test plays until the result is clear instead of playing a
fixed number of games. fastchess plays the games and does the statistics; this script writes
its configuration, keeps the match running in the background and reads the result.

    python3 sprt/sprt.py start --new build/engine --base build-old/engine --name lmr
    python3 sprt/sprt.py status            # latest run, or: status sprt/<run>
    python3 sprt/sprt.py stop
    python3 sprt/sprt.py resume
    python3 sprt/sprt.py start --new build/engine --opponent /opt/other --games 400    # match, gauntlet
    python3 sprt/sprt.py preview --test small --tc 10+0.1                             # how long will it take?
    python3 sprt/sprt.py tournament build/engine /opt/a /opt/b                       # everyone against everyone
    python3 sprt/sprt.py tournament build/engine /opt/a /opt/b /opt/c --knockout     # or --swiss 3
    python3 sprt/sprt.py start --new build/engine --base build-old/engine --chess960   # Chess960
    python3 sprt/sprt.py nps --engine build/engine                                    # speed of this computer
    python3 sprt/sprt.py start --new a --base b --tc 6+0.06 --new-tc 12+0.12          # one side gets more time
    python3 sprt/sprt.py start --new a --base b --tc st=0.5                           # fixed time per move
    python3 sprt/sprt.py adjudication runs/<run> --resign 3,400                       # would that rule be safe?

The match runs detached from the terminal and survives closing it. Every run has its own
folder runs/<name>_<time>/ below the current folder with copies of both programs, so the engine
can be rebuilt meanwhile. Settings come from benchlab.ini, see benchlab.ini.example.

Exit code of status and of start/resume --wait: 0 = the new build passed (H1), 1 = it did not
(H0), 2 = the run is not usable, 3 = no decision (yet).
"""

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "watch"))
sys.path.insert(2, os.path.join(os.path.dirname(HERE), "bench"))
sys.path.insert(3, HERE)
import adjudication  # noqa: E402
import analysis  # noqa: E402
import benchlab_config  # noqa: E402
import cup  # noqa: E402
import cupplan  # noqa: E402
import jsonout  # noqa: E402
import load as machine_load  # noqa: E402
import polyglot  # noqa: E402
import sources  # noqa: E402
import speed  # noqa: E402
import tournament  # noqa: E402
from uciproc import Engine, Gone  # noqa: E402

CONFIG = benchlab_config.load(folder=os.getcwd()) if __name__ != "__main__" else None


def runs_folder():
    return CONFIG.get("paths", "runs") or os.path.abspath("runs")


# Bounds in normalized Elo: H0 "the difference is elo0", H1 "the difference is elo1".
TESTS = {"gain": (0.0, 10.0), "small": (0.0, 5.0), "noloss": (-10.0, 0.0)}
BAD_ENDINGS = ("disconnect", "stall", "illegal")
GAMES_PER_PAIRING = 100  # of "tournament" without --games

FINISHED = re.compile(r"^Finished game \d+ \((\S+) vs (\S+)\): \S+ \{(.*)\}")
LLR = re.compile(r"^LLR: (\S+) \((\S+)%\)")


def fail(text):
    print("ERROR: " + text, file=sys.stderr)
    sys.exit(2)


def find_fastchess(path):
    path = path or CONFIG.get("paths", "fastchess") or benchlab_config.which("fastchess")
    if not path or not os.access(path, os.X_OK):
        fail("fastchess not found (%s); use --fastchess" % path)
    return os.path.abspath(path)


def fast_cores():
    """Number of fast cores; slow cores would distort the time control."""
    try:
        out = subprocess.run(["sysctl", "-n", "hw.perflevel0.physicalcpu"], capture_output=True, text=True)
        return max(1, int(out.stdout))
    except (OSError, ValueError):
        return max(1, (os.cpu_count() or 2) // 2)


def writes_events(fastchess):
    """True if this fastchess knows -events (from version 1.8 on)."""
    try:
        with open(fastchess, "rb") as f:
            return b"tournament_started" in f.read()
    except OSError:
        return False


def uci_name(path, args=None, chess960=False):
    try:
        out = subprocess.run([path, *(CONFIG.engine_args() if args is None else args)], input="uci\nquit\n", capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        fail("engine does not answer: %s (%s)" % (path, e))
    m = re.search(r"^id name (.+)$", out, re.M)
    if not m:
        fail("engine sent no 'id name': " + path)
    if chess960 and not re.search(r"^option name UCI_Chess960 ", out, re.M):
        fail("engine has no option UCI_Chess960, it cannot play Chess960: " + path)
    return m.group(1).strip()


# "Nodes: 1", "Nodes searched  : 1" (Stockfish, on stderr) or "1 nodes 2 nps" (OpenBench style)
BENCH = re.compile(r"^\s*(?:Nodes(?: searched)?\s*:\s*(\d+)|(\d+) nodes \d+ nps)", re.M | re.I)


def bench(path):
    """Node count of '<engine> bench', or None if the program prints none."""
    try:
        p = subprocess.run([path, *CONFIG.engine_args(), "bench"], input="quit\n", capture_output=True,
                           text=True, errors="replace", timeout=300)
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = BENCH.findall(p.stdout + "\n" + p.stderr)
    return int(found[-1][0] or found[-1][1]) if found else None


def check_bench(a):
    """Bench numbers of both programs; stops if one does not match the expected number."""
    if a.no_bench:
        if a.new_bench is not None or a.base_bench is not None:
            fail("--no-bench excludes --new-bench and --base-bench")
        return None, None
    result = []
    if a.base_bench is not None and not a.base:
        fail("--base-bench needs --base")
    for side, path, expected in (("new", a.new, a.new_bench), ("base", a.base, a.base_bench)):
        nodes = bench(os.path.abspath(path)) if path else None
        if expected is not None and nodes != expected:
            fail("bench of --%s is %s, expected %d; is this the right program?"
                 % (side, "missing" if nodes is None else nodes, expected))
        result.append(nodes)
    new, base = result
    if new is not None or base is not None:
        print("Bench: new %s, base %s" % (new or "-", base or "-"))
    if new is not None and new == base and a.new_option == a.base_option:
        print("Note: both programs have the same bench number; the change does not affect the search")
    return new, base


MOVETIME_MARGIN = 50  # ms


def parse_tc(text):
    """(base, increment, fixed time per move) in milliseconds."""
    m = re.fullmatch(r"st=(\d+(?:\.\d+)?)", text)
    if m and float(m.group(1)) > 0:
        return 0, 0, round(float(m.group(1)) * 1000)
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\+(\d+(?:\.\d+)?)", text)
    if not m or float(m.group(1)) <= 0:
        fail("a time control is seconds+increment, for example 6+0.06, or st=seconds per move: " + text)
    return round(float(m.group(1)) * 1000), round(float(m.group(2)) * 1000), 0


def machine_speed(path, instances, nodes=1000000, hash_mb=16, options=()):
    """Nodes per second of one thread while `instances` copies of the engine search at the same time,
    so that the figure belongs to the computer as loaded as during a match."""
    instances = max(1, min(instances, os.cpu_count() or 1))
    positions = [fen for _, fen, _ in speed.PERFT[:4]]
    engines = []
    try:
        for _ in range(instances):
            e = Engine(os.path.abspath(path), CONFIG.engine_args())
            engines.append(e)
            for name, value in [("Hash", hash_mb), *options, ("Threads", 1)]:
                if name in e.options:
                    e.send("setoption name %s value %s" % (name, value))
        with ThreadPoolExecutor(instances) as pool:
            found = list(pool.map(lambda e: speed.speed(e, nodes, positions), engines))
    finally:
        for e in engines:
            e.close()
    return round(sum(found) / len(found))


def time_scale(a):
    """(factor for the time control, measured nodes per second, reference), or (None, None, None)."""
    reference = a.reference_nps or int(CONFIG.get("engine", "reference_nps") or 0)
    if a.no_scale or not reference or not a.tc:
        return None, None, None
    if reference < 0 or a.speed_nodes < 1:
        fail("--reference-nps and --speed-nodes must be at least 1")
    if not a.no_load_check:
        total, used = machine_load.sample(2)
        if total >= machine_load.LIMIT:
            print("WARNING: other programs use %d %% of a core (%s); the speed measurement may suffer"
                  % (total, machine_load.describe(used)))
    path = a.base or a.new
    options = parse_options(a.option + (a.base_option if a.base else a.new_option))
    measured = machine_speed(path, a.concurrency * a.threads, a.speed_nodes, a.hash, options)
    factor = reference / measured
    print("Speed: %d nodes per second, reference %d; time control x %.3f" % (measured, reference, factor))
    if not 0.5 <= factor <= 2:
        print("Note: this is far from the reference; check reference_nps and what else is running")
    return factor, measured, reference


def scaled_tc(text, factor):
    """The time control as fastchess wants it (milliseconds), multiplied by the factor of this computer.
    "st=0.5" is a fixed time per move."""
    base, inc, fixed = parse_tc(text)
    f = factor or 1
    return {"time": max(1, round(base * f)) if base else 0, "increment": round(inc * f),
            "fixed_time": max(1, round(fixed * f)) if fixed else 0, "moves": 0,
            # An engine needs a little longer than the time it is given to stop and answer.
            "timemargin": MOVETIME_MARGIN if fixed else 0}


def tc_text(limit):
    """The time control of a fastchess engine entry as text, in seconds."""
    if limit.get("fixed_time"):
        return "%g s per move" % (limit["fixed_time"] / 1000)
    return "%g+%g s" % (limit["time"] / 1000, limit["increment"] / 1000)


def nps(a):
    """Speed of this computer, for reference_nps."""
    if a.nodes < 1 or a.concurrency < 1:
        fail("--nodes and --concurrency must be at least 1")
    if not os.path.isfile(a.engine):
        fail("file not found: " + a.engine)
    found = machine_speed(a.engine, a.concurrency, a.nodes, a.hash)
    jsonout.add(nps=found)
    print("%d nodes per second (%d searches at the same time)" % (found, min(a.concurrency, os.cpu_count() or 1)))
    print("reference_nps = %d" % found)
    return 0


def parse_options(texts):
    result = []
    for t in texts:
        name, sep, value = t.partition("=")
        if not sep or not name.strip():
            fail("an engine option must be name=value, got " + t)
        result.append([name.strip(), value.strip()])
    return result


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def revision(program):
    """Commit of the checkout the program was built in, for the link to the tested code; None outside one."""
    def git(*args):
        try:
            p = subprocess.run(["git", "-C", os.path.dirname(os.path.realpath(program)), *args],
                               capture_output=True, text=True, timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return p.stdout.strip() if p.returncode == 0 else None
    commit = git("rev-parse", "HEAD")
    return commit and {"commit": commit, "dirty": bool(git("status", "--porcelain", "--untracked-files=no"))}


def count_openings(path):
    """(number of start positions, fastchess format number) of an EPD or PGN file."""
    pgn = path.lower().endswith(".pgn")
    with open(path, encoding="utf-8", errors="replace") as f:
        n = sum(1 for line in f if (line.startswith("[Event ") if pgn else line.strip()))
    if not n:
        fail("no positions in " + path)
    return n, int(pgn)


SETTINGS = ("threads", "hash", "tc", "nodes", "depth", "book")
BOOK_OPTIONS = ("BookFile", "MainBookFile")  # the name of the file option differs between engines


def uci_options(path, args=None):
    """{option: (smallest, largest) or (None, None)} of an engine."""
    try:
        out = subprocess.run([path, *(CONFIG.engine_args() if args is None else args)], input="uci\nquit\n",
                             capture_output=True, text=True, errors="replace", timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        fail("engine does not answer: %s (%s)" % (path, e))
    found = {}
    for line in out.splitlines():
        m = re.match(r"option name (.+?) type \w+(.*)$", line.strip())
        if m:
            low, high = re.search(r"\bmin (-?\d+)", m.group(2)), re.search(r"\bmax (-?\d+)", m.group(2))
            found[m.group(1)] = (low and int(low.group(1)), high and int(high.group(1)))
    return found


def engine_settings(a, names):
    """--set "ENGINE:key=value,..." as [{key: value}], one per engine (the engine under test first).
    ENGINE is the program as named, its file name or its UCI name."""
    programs = [a.new] + a.opponent
    result = [{} for _ in programs]
    for text in a.sets:
        m = re.match(r"(.+?):((?:%s)=.*)$" % "|".join(SETTINGS), text)
        if not m:
            fail('--set wants "ENGINE:key=value,..." with %s: %s' % (", ".join(SETTINGS), text))
        wanted = m.group(1)
        for match in (lambda p, n: p == wanted or os.path.abspath(p) == os.path.abspath(wanted),
                      lambda p, n: os.path.basename(p) == wanted,
                      lambda p, n: n.lower() == wanted.lower()):
            found = [i for i, (p, n) in enumerate(zip(programs, names)) if match(p, n)]
            if found:
                break
        if not found:
            fail("--set: no engine %s in this tournament" % wanted)
        if len(found) > 1:
            fail("--set: %s names more than one engine; give its path" % wanted)
        i = found[0]
        if result[i]:
            fail("--set: %s is set twice" % wanted)
        options = None
        for part in m.group(2).split(","):
            key, _, value = part.partition("=")
            key, value = key.strip(), value.strip()
            if key not in SETTINGS or not value or key in result[i]:
                fail("--set %s: unknown or repeated setting %s" % (wanted, part))
            if options is None:
                options = uci_options(os.path.abspath(programs[i]), None if i == 0 else [])
            if key in ("threads", "hash", "nodes", "depth"):
                if not re.fullmatch(r"\d{1,12}", value) or int(value) < 1:
                    fail("--set %s: %s must be a whole number of at least 1" % (wanted, key))
                value = int(value)
                option = {"threads": "Threads", "hash": "Hash"}.get(key)
                if option:
                    low, high = options.get(option, (None, None))
                    if option not in options and value != 1:
                        fail("--set %s: the engine has no option %s" % (wanted, option))
                    if low is not None and value < low or high is not None and value > high:
                        fail("--set %s: %s must be from %s to %s for this engine" % (wanted, key, low, high))
            elif key == "tc":
                parse_tc(value)
            else:
                book = [o for o in BOOK_OPTIONS if o in options]
                if "OwnBook" not in options or not book:
                    fail("--set %s: the engine has no options OwnBook and BookFile for a book of its own" % wanted)
                if not os.path.isfile(value):
                    fail("--set %s: file not found: %s" % (wanted, value))
                value = os.path.abspath(value)
                result[i]["book_option"] = book[0]
            result[i][key] = value
    return result


def settings_text(a, own):
    """The settings of an engine that differ from those of the tournament (SPEC SET-4)."""
    usual = {"threads": a.threads, "hash": a.hash, "tc": a.tc, "nodes": a.nodes, "depth": a.depth}
    return ", ".join("%s=%s" % (k, os.path.basename(own[k]) if k == "book" else own[k])
                     for k in SETTINGS if k in own and own[k] != usual.get(k))


def seeding(ids, names):
    """Player ids, best seed first: by rating in [reference], the others follow in the order named."""
    reference = CONFIG.ratings()
    return [i for _, i in sorted(((-reference.get(n.lower(), float("-inf")), n_), i)
                                 for n_, (i, n) in enumerate(zip(ids, names)))]


def openings_needed(a):
    """How many different start positions the tournament can use at most."""
    n = len(a.opponent) + 1
    if a.cup == "knockout":
        return (n - 1) * (a.games // 2 + cupplan.EXTRA)
    if a.cup == "swiss":
        return a.swiss * (n // 2) * ((a.games + 1) // 2)
    return max(1, a.games // 2) if a.games else 1000


def engine_entry(name, cmd, folder, args, options, a, tc=None, own=None):
    own = own or {}
    options = dict(options)
    if "threads" in own:
        options["Threads"] = str(own["threads"])
    if "hash" in own:
        options["Hash"] = str(own["hash"])
    if "book" in own:
        options.update({"OwnBook": "true", own["book_option"]: own["book"]})
    tc = own.get("tc") or tc or a.tc
    clock = scaled_tc(tc, a.scale) if tc else {"time": 0, "increment": 0, "fixed_time": 0, "moves": 0, "timemargin": 0}
    return {"name": name, "dir": folder, "cmd": cmd, "args": args, "restart": False,
            "options": [[k, v] for k, v in options.items()], "variant": int(a.chess960),
            "limit": {"tc": clock,
                      "nodes": own.get("nodes") or a.nodes or 0, "plies": own.get("depth") or a.depth or 0}}


def pairings(engines, round_robin):
    """Who meets whom: everyone everyone, or the first engine each other one."""
    return engines * (engines - 1) // 2 if round_robin else engines - 1


def write_config(a, out):
    positions, book_format = count_openings(a.openings)

    def options(extra):
        result = {"Hash": str(a.hash), "Threads": str(a.threads)}
        result.update(parse_options(a.option + extra))
        return result

    own = lambda name, extra: engine_entry(name, os.path.join(out, "engine-" + name), out,
                                           CONFIG.get("engine", "args"), options(extra), a,
                                           a.new_tc if name == "new" else a.base_tc,
                                           a.settings[0] if name == "new" and a.settings else None)
    engines = [own("new", a.new_option)]
    if a.base:
        engines.append(own("base", a.base_option))
    # Other people's engines stay where they are (they may need their files there) and get no [engine] args.
    for i, path in enumerate(a.opponent, 1):
        path = os.path.abspath(path)
        level = {"UCI_LimitStrength": "true", "UCI_Elo": str(a.levels[i - 1])} if a.levels else {}
        engines.append(engine_entry("opp%d" % i, path, os.path.dirname(path), "", {**options([]), **level}, a,
                                    own=a.settings[i] if a.settings else None))
    n = pairings(len(engines), a.round_robin)
    games = a.games or a.max_games
    rounds = 1 if a.cup else max(1, games // 2 // n)
    resign, draw = a.resign_rule, a.draw_rule
    cfg = {
        "resign": {"enabled": bool(resign), "move_count": (resign or adjudication.RESIGN)[0],
                   "score": (resign or adjudication.RESIGN)[1], "twosided": True},
        "draw": {"enabled": bool(draw), "move_number": (draw or adjudication.DRAW)[0],
                 "move_count": (draw or adjudication.DRAW)[1], "score": (draw or adjudication.DRAW)[2]},
        "maxmoves": {"enabled": False, "move_count": 1},
        "tb_adjudication": {"enabled": bool(a.tb), "syzygy_dirs": os.path.abspath(a.tb) if a.tb else "",
                            "max_pieces": a.tb_pieces, "ignore_50_move_rule": False},
        "opening": {"file": os.path.abspath(a.openings), "format": book_format, "order": 0, "plies": a.plies,
                    "start": 1},
        "pgn": {"additional_lines_rgx": [], "event_name": ("Match " if a.games else "SPRT ") + a.name, "site": "?",
                "file": os.path.join(out, "games.pgn"), "notation": 0, "append_file": True,
                "track_nodes": False, "track_seldepth": False, "track_nps": True, "track_hashfull": False,
                "track_tbhits": False, "track_timeleft": True, "track_latency": True, "track_pv": False,
                "min": False, "crc": False},
        "epd": {"file": "", "append_file": True},
        "sprt": {"enabled": not a.games, "alpha": a.alpha, "beta": a.beta,
                 "elo0": a.elo0 if not a.games else 0, "elo1": a.elo1 if not a.games else 10,
                 "model": "normalized"},
        "config_name": os.path.join(out, "state.json"), "output": 0, "seed": time.time_ns() % 2 ** 63,
        "variant": int(a.chess960), "type": int(len(engines) > 2 and not a.round_robin), "gauntlet_seeds": 1, "ratinginterval": 10, "scoreinterval": 1,
        "wait": 0, "autosaveinterval": 20, "games": 2, "rounds": rounds, "concurrency": a.concurrency,
        "force_concurrency": False, "recover": True, "noswap": False, "reverse": False, "report_penta": True,
        "affinity": False, "check_mate_pvs": False, "show_latency": False,
        # Live boards of the spectator page (tools/watch) need the engine communication: fastchess's
        # level 1 is "trace", 2 is "info". About 1 MB per game.
        "log": {"file": os.path.join(out, "fastchess.log"), "level": 2 if a.no_live else 1, "append_file": True,
                "compress": False, "realtime": True, "engine_coms": not (a.no_live or a.events)},
        "engines": engines, "stats": {}}
    if a.cup:
        cfg["cup"] = dict(a.plan, total=cupplan.planned_games(a.plan))
    for name in ("state.json", "initial.json"):  # initial.json: start of a confirmation run
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    if not a.cup and 2 * rounds * n > 4 * positions:
        print("Note: %d games with only %d positions, each one will be used several times"
              % (2 * rounds * n, positions))


def run_folder(path):
    if path:
        out = os.path.abspath(path)
    else:
        root = runs_folder()
        runs = [os.path.join(root, d) for d in os.listdir(root)] if os.path.isdir(root) else []
        runs = [r for r in runs if os.path.isfile(os.path.join(r, "run.json"))]
        if not runs:
            fail("no run found in " + root)
        out = max(runs, key=lambda r: os.path.getmtime(os.path.join(r, "run.json")))
    if not os.path.isfile(os.path.join(out, "run.json")):
        fail("not a run folder: " + out)
    return out


def load(out, name):
    with open(os.path.join(out, name), encoding="utf-8") as f:
        return json.load(f)


def running_pid(out):
    """Process id of the fastchess of this run, or None. Checks that the id was not reused."""
    try:
        with open(os.path.join(out, "pid"), encoding="ascii") as f:
            pid = int(f.read())
    except (OSError, ValueError):
        return None
    ps = subprocess.run(["ps", "-ww", "-o", "stat=,command=", "-p", str(pid)], capture_output=True, text=True).stdout
    return pid if os.path.join(out, "state.json") in ps and not ps.startswith("Z") else None


def check_started(out, start_of_run, failed=False):
    """Stops with the message of fastchess if this run of it ended with an error before any game."""
    with open(os.path.join(out, "output.txt"), "rb") as f:
        f.seek(start_of_run)
        new = f.read().decode("utf-8", "replace")
    error = re.search(r"(?m)^(Error|Fatal)\b", new)
    if "Finished game " not in new and (failed or error):
        fail("fastchess ended at once:\n" + new[-2000:])


def launch(out, wait):
    """Starts fastchess in its own session, so that closing the terminal does not end it."""
    info = load(out, "run.json")
    if info.get("load_check"):
        total, used = machine_load.sample(2)
        if total >= machine_load.LIMIT:
            print("WARNING: other programs use %d %% of a core (%s); the result may suffer" % (total, machine_load.describe(used)))
    cmd = [info["fastchess"], "-config", "file=" + os.path.join(out, "state.json"),
           "outname=" + os.path.join(out, "state.json")]
    if info.get("cup"):  # cup.py lets fastchess play the games one by one
        cmd = [sys.executable, os.path.join(HERE, "cup.py"), "run", os.path.join(out, "state.json")]
    elif info.get("events"):  # moves and evaluations for the spectator page
        cmd += ["-events", "file=" + os.path.join(out, "events.ndjson"), "info=true", "interval=500"]
    with open(os.path.join(out, "output.txt"), "ab") as log:
        start_of_run = log.tell()
        p = subprocess.Popen(cmd, cwd=out, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                             start_new_session=True)
    with open(os.path.join(out, "pid"), "w", encoding="ascii") as f:
        f.write(str(p.pid))
    if sys.platform == "darwin":  # no idle sleep while the match runs
        subprocess.Popen(["caffeinate", "-i", "-w", str(p.pid)], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    if info.get("load_check"):  # a second process watches the load until fastchess ends
        with open(os.path.join(out, "monitor.log"), "ab") as log:
            subprocess.Popen([sys.executable, os.path.abspath(__file__), "monitor", out], stdin=subprocess.DEVNULL,
                             stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    if wait:
        try:
            p.wait()
        except KeyboardInterrupt:
            os.kill(p.pid, signal.SIGINT)
            p.wait()
        check_started(out, start_of_run)
        code = report(out)
        if code == 0 and info.get("ltc"):
            return launch(prepare_confirmation(out), True)
        return code
    time.sleep(2)
    if p.poll() is not None:
        check_started(out, start_of_run, p.returncode != 0)
    if info.get("ltc"):  # a second process waits for the end and starts the long time control
        with open(os.path.join(out, "confirm.log"), "ab") as log:
            subprocess.Popen([sys.executable, os.path.abspath(__file__), "confirm", out], stdin=subprocess.DEVNULL,
                             stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    print("Running in the background. Result: python3 %s status %s" % (os.path.relpath(__file__), os.path.relpath(out)))
    return 0


def monitor(a):
    """Samples the load of other programs while the run goes on and keeps the figures in load.json."""
    out = run_folder(a.run)
    path = os.path.join(out, "load.json")
    try:
        figures = load(out, "load.json")
    except (OSError, ValueError):
        figures = {"samples": 0, "busy": 0, "most": 0, "programs": {}}
    pid, before, since = running_pid(out), None, 0.0
    while pid:
        now = machine_load.snapshot()
        if before:
            total, used = machine_load.foreign(before, now, time.monotonic() - since, [pid])
            figures["samples"] += 1
            if total >= machine_load.LIMIT:
                figures["busy"] += 1
                figures["most"] = max(figures["most"], total)
                for percent, name in used[:3]:
                    figures["programs"][name] = max(figures["programs"].get(name, 0), percent)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(figures, f)
        before, since = now, time.monotonic()
        for _ in range(30):
            time.sleep(1)
            if not running_pid(out):
                return 0
    return 0


def load_lines(out):
    try:
        f = load(out, "load.json")
    except (OSError, ValueError):
        return []
    if not f.get("busy"):
        return []
    programs = sorted(((v, k) for k, v in f["programs"].items()), reverse=True)
    return ["WARNING: foreign load in %d of %d samples, up to %d %% of a core (%s)"
            % (f["busy"], f["samples"], f["most"], machine_load.describe(programs))]


def levels_estimate(tally, levels):
    """(rating, 95 % error) of an engine from its results against opponents of known rating, or None."""
    rows = [(levels[side], w + d + l, w + d / 2) for side, (w, d, l) in tally.items() if side in levels and w + d + l]
    games, points = sum(r[1] for r in rows), sum(r[2] for r in rows)
    if not rows or points <= 0 or points >= games:
        return None
    share = lambda rating, other: 1 / (1 + 10 ** ((other - rating) / 400))
    low, high = -2000.0, 8000.0
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (mid, high) if sum(n * share(mid, level) for level, n, _ in rows) < points else (low, mid)
    spread = sum(n * share(low, level) * (1 - share(low, level)) for level, n, _ in rows)
    return round(low), round(1.959964 * 400 / math.log(10) / math.sqrt(spread))


def prepare_confirmation(out):
    """Run folder of the same test at the long time control named in out/run.json."""
    info, cfg = load(out, "run.json"), load(out, "initial.json")
    name = os.path.basename(out).rsplit("_", 2)[0]
    next_out = os.path.join(os.path.dirname(out), "%s-ltc_%s" % (name, time.strftime("%Y%m%d_%H%M%S")))
    os.makedirs(next_out)
    for side in ("new", "base"):
        shutil.copy2(os.path.join(out, "engine-" + side), os.path.join(next_out, "engine-" + side))
    # The folder as the config names it: out may reach it through a link, or the folder was moved.
    old = cfg["engines"][0]["dir"]
    cfg = json.loads(json.dumps(cfg).replace(json.dumps(old)[1:-1], json.dumps(next_out)[1:-1]))
    clock = scaled_tc(info["ltc"], info.get("scale"))
    for engine in cfg["engines"]:
        engine["limit"]["tc"].update(clock)
        engine["limit"].update(nodes=0, plies=0)
    cfg["seed"] = time.time_ns() % 2 ** 63
    for file in ("state.json", "initial.json"):
        with open(os.path.join(next_out, file), "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    info.update(tc=info["ltc"], ltc=None, title=(info.get("title") or name) + " (LTC)",
                confirms=os.path.basename(out))
    with open(os.path.join(next_out, "run.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2)
    with open(os.path.join(out, "confirmation.txt"), "w", encoding="utf-8") as f:
        f.write(next_out + "\n")
    print("Confirmation run: " + os.path.relpath(next_out))
    return next_out


def confirm(a):
    """Waits for the short run and, if it passed, starts the long one."""
    out = run_folder(a.run)
    lock = os.path.join(out, "confirm.pid")
    try:
        with open(lock, encoding="ascii") as f:
            other = int(f.read())
        if other != os.getpid():
            os.kill(other, 0)
            return 0  # another process is already waiting
    except (OSError, ValueError):
        pass
    with open(lock, "w", encoding="ascii") as f:
        f.write(str(os.getpid()))
    while running_pid(out):
        time.sleep(5)
    if report(out) != 0 or os.path.exists(os.path.join(out, "confirmation.txt")):
        return 0
    return launch(prepare_confirmation(out), False)


def match_tally(lines):
    """{opponent: [wins, draws, losses]} of "new", and the set of finished games."""
    tally, done = {}, set()
    for line in lines:
        m = FINISHED.match(line)
        if not m:
            continue
        number, white, black = line.split()[2], m.group(1), m.group(2)
        result = line[m.start(2):].split(": ", 1)[1].split()[0]
        points = analysis.POINTS.get(result)
        if points is None:
            continue
        done.add((number, white, black))
        if "new" not in (white, black):
            continue
        other = black if white == "new" else white
        kind = points if white == "new" else 1 - points
        tally.setdefault(other, [0, 0, 0])[0 if kind == 1 else 1 if kind == 0.5 else 2] += 1
    return tally, done


def match_lines(lines, info, total):
    """Result of a fixed number of games per opponent, from the finished games."""
    tally, done = match_tally(lines)
    names = info.get("opponents") or {"base": info.get("base")}
    text = []
    for other, (w, d, l) in sorted(tally.items()):
        n = w + d + l
        score = (w + d / 2) / n
        line = "new vs %s: %d games, +%d =%d -%d, %.1f %%" % (names.get(other, other), n, w, d, l, 100 * score)
        if 0 < score < 1 and n > 1:
            spread = 1.959964 * math.sqrt(max(0.0, (w + d / 4) / n - score * score) / n)
            line += ", Elo %+.0f +/- %.0f" % (analysis.elo(score),
                                              (analysis.elo(score + spread) - analysis.elo(score - spread)) / 2)
        text.append(line)
    return text, len(done) >= total


def standing_lines(lines, info):
    """The table of a round robin, from the finished games."""
    games = {}
    for line in lines:
        m = FINISHED.match(line)
        if m:
            result = line[m.start(2):].split(": ", 1)[1].split()[0]
            games[line.split()[2], m.group(1), m.group(2)] = result
    names = dict(info.get("opponents") or {}, new=info.get("new"))
    rows = tournament.table([(w, b, r) for (_, w, b), r in games.items()], list(names))["players"]
    return ["%2d. %s: %g points from %d games, +%d =%d -%d, %s"
            % (i, names.get(p["id"], p["id"]), p["points"], p["games"], p["wins"], p["draws"], p["losses"],
               "-" if p["score"] is None else "%.1f %%" % p["score"]) for i, p in enumerate(rows, 1)]


def clock_lines(out):
    """Latency and the smallest time left of each program, from the PGN."""
    path = os.path.join(out, "games.pgn")
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8", errors="replace") as f:
        figures = analysis.clock_figures(f.read())
    text = []
    for name, v in sorted(figures.items()):
        left = "" if v["time_left"] is None else ", smallest time left %.2f s" % v["time_left"]
        text.append("%s: latency %.0f ms on average, %.0f ms at most%s" % (name, v["latency_ms"], v["max_latency_ms"], left))
        if v["time_left"] is not None and v["time_left"] < 0.05:
            text.append("WARNING: %s nearly ran out of time" % name)
    return text


def cup_lines(state, names):
    """The rounds of a knockout or Swiss tournament as text."""
    def who(i):
        return names.get(i, i) if i else "?"

    text = []
    for r in state["rounds"]:
        text.append(r["name"] + ":")
        for m in r["matches"]:
            if m["by"] == "bye":
                text.append("  %s has a bye" % who(m["winner"]))
                continue
            line = "  %s - %s" % (who(m["a"]), who(m["b"]))
            if any(g["result"] for g in m["games"]):
                line += "  %g : %g" % tuple(m["score"])
            if m["by"] == "seed":
                line += "  (still level after %d games, %s advances as the higher seed)" % (len(m["games"]), who(m["winner"]))
            elif m["by"] == "tiebreak":
                line += "  (%s advances after a tie-break)" % who(m["winner"])
            elif m["winner"]:
                line += "  (%s advances)" % who(m["winner"])
            text.append(line)
        if r.get("bye"):
            text.append("  %s sits out and gets the points of a won pairing" % who(r["bye"]))
    for i, row in enumerate(state["table"], 1):
        if i == 1:
            text.append("Standings (points, Buchholz, Sonneborn-Berger):")
        text.append("%2d. %s: %g points from %d games, +%d =%d -%d, %g, %g"
                    % (i, who(row["id"]), row["points"], row["games"], row["wins"], row["draws"], row["losses"],
                       row["buchholz"], row["sb"]))
    return text


def cup_report(out, info, cfg):
    plan, running = cfg["cup"], running_pid(out) is not None
    results = cup.read_results(os.path.join(out, "games.pgn"))
    state = cupplan.progress(plan, results)
    names = plan["names"]
    total = max(cupplan.planned_games(plan), len(results) + len(state["pending"]))
    kind = "knockout" if plan["kind"] == "knockout" else "Swiss tournament over %d rounds" % plan["rounds"]
    text = ["%s: %s of %d engines, %d games per %s, engine under test: %s"
            % (os.path.basename(out), kind, len(plan["seeds"]), plan["games"],
               "match" if plan["kind"] == "knockout" else "pairing", info["new"]),
            "%s, %d of %d games played" % (info["tc"], len(results), total)]
    if info.get("scale"):
        text.append("Time control scaled by %.3f for this computer (%d nodes per second, reference %d)"
                    % (info["scale"], info["measured_nps"], info["reference_nps"]))
    text += cup_lines(state, names)
    bad = 0
    try:
        with open(os.path.join(out, "output.txt"), encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError:
        lines = []
    for line in lines:
        m = FINISHED.match(line)
        if m:
            reason = m.group(3).lower()
            side = m.group(1) if reason.startswith("white") else m.group(2)
            if side == "new" and "on time" not in reason and any(b in reason for b in BAD_ENDINGS):
                bad += 1
    text += clock_lines(out)
    text += load_lines(out)
    if state["early"]:
        text.append(state["early"])
    if bad:
        code = 2
        text.append("NOT USABLE: %d games ended by a crash, a hang or an illegal move of the engine under test" % bad)
    elif state["done"]:
        code = 0
        text.append("FINISHED: winner %s" % names.get(state["winner"], state["winner"]))
    else:
        code = 3
        text.append("NO DECISION: " + ("still running" if running else "stopped; continue with resume"))
    jsonout.add(run=out, code=code, running=running, winner=names.get(state["winner"]) if state["done"] else None,
                games=len(results))
    text = "\n".join(text)
    if not running:
        with open(os.path.join(out, "summary.txt"), "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text)
    return code


def report(out):
    info, cfg = load(out, "run.json"), load(out, "state.json")
    if info.get("cup"):
        return cup_report(out, info, cfg)
    sprt, running = cfg["sprt"], running_pid(out) is not None
    block, llr, percent, completed = [], None, 0.0, False
    fixed = not sprt["enabled"]
    bad, late = {"new": 0, "base": 0}, {"new": 0, "base": 0}
    path = os.path.join(out, "output.txt")
    lines = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    for i, line in enumerate(lines):
        m = FINISHED.match(line)
        if m:
            reason = m.group(3).lower()
            side = m.group(1) if reason.startswith("white") else m.group(2)
            if "on time" in reason:
                late[side] = late.get(side, 0) + 1
            elif any(b in reason for b in BAD_ENDINGS):
                bad[side] = bad.get(side, 0) + 1
            continue
        m = LLR.match(line)
        if m:
            llr, percent = m.group(1), float(m.group(2))
            block = [x for x in lines[max(0, i - 5):i] if re.match(r"(Elo|LOS|Games|Ptnml)", x)]
        elif line.startswith("SPRT (") and " completed - " in line:
            completed = True

    total = analysis.planned_games(cfg)
    round_robin = cfg.get("type") == 0 and len(cfg["engines"]) > 2
    against = ", ".join(info["opponents"].values()) if info.get("opponents") else info.get("base")
    text = ["%s: new = %s, %s = %s" % (os.path.basename(out), info["new"],
                                       "against" if info.get("opponents") else "base", against),
            "%s, match of %d games" % (info["tc"], total) if fixed else
            "%s s, SPRT [%g, %g] normalized Elo, alpha %g, beta %g, at most %d games"
            % (info["tc"], sprt["elo0"], sprt["elo1"], sprt["alpha"], sprt["beta"], total)]
    if info.get("chess960"):
        text.append("Chess960")
    if info.get("scale"):
        clocks = [tc_text(e["limit"]["tc"]) for e in cfg["engines"][:2]]
        text.append("Time control scaled by %.3f for this computer (%d nodes per second, reference %d): %s"
                    % (info["scale"], info["measured_nps"], info["reference_nps"],
                       clocks[0] if len(set(clocks)) == 1 else "new %s, other %s" % tuple(clocks)))
    if info.get("new_bench") or info.get("base_bench"):
        text.append("Bench: new %s, base %s" % (info.get("new_bench") or "-", info.get("base_bench") or "-"))
    text += block
    if llr is not None and "nan" in llr:
        llr = None
        text.append("LLR: not computable, every game pair ended the same way; check the bounds and both programs")
    if llr is not None:
        text.append("LLR: %s (%.1f %% of the way to %s)" % (llr, abs(percent), "H0" if llr.startswith("-") else "H1"))
    for side in ("new", "base"):
        if late.get(side):
            text.append("Lost on time: %s, %d games" % (side, late[side]))
    complete = False
    if fixed:
        results, complete = match_lines(lines, info, total)
        text += standing_lines(lines, info) if round_robin else results
    text += clock_lines(out)
    text += load_lines(out)
    verdict = None
    if info.get("levels"):
        estimate = levels_estimate(match_tally(lines)[0], info["levels"])
        if estimate:
            text.append("Estimated rating against these levels: %d +/- %d (a rough guide, not a rating list)" % estimate)
            jsonout.add(rating=estimate[0], rating_error=estimate[1])
        elif complete:
            text.append("No rating estimate: every point or none was scored; use other levels")
    if info.get("calibrate") and complete:
        w, d, lost = match_tally(lines)[0].get("base", [0, 0, 0])
        n = w + d + lost
        score = (w + d / 2) / max(n, 1)
        spread = 1.959964 * math.sqrt(max(0.0, (w + d / 4) / max(n, 1) - score * score) / max(n, 1))
        verdict = 0 if abs(score - 0.5) <= spread else 1
    # In a match against other engines only our own failures make the result useless.
    if info.get("opponents"):
        for side in [s for s in bad if s != "new"]:
            if bad[side]:
                text.append("%s: %d games ended by a crash, a hang or an illegal move"
                            % (info["opponents"].get(side, side), bad.pop(side)))
    # fastchess names H1 also when it only ran out of games, so the ratio itself decides.
    if sum(bad.values()):
        code = 2
        text.append("NOT USABLE: games ended by a crash, a hang or an illegal move: "
                    + ", ".join("%s %d" % kv for kv in sorted(bad.items())))
    elif verdict is not None:
        code = verdict
        text.append("CALIBRATION OK: the same program against itself is within the noise" if not verdict else
                    "CALIBRATION SUSPICIOUS: the same program against itself is off zero (by chance 1 time in 20); "
                    "repeat it, then look at the setup")
    elif fixed and complete:
        code = 0
        text.append("FINISHED: all %d games played" % total)
    elif completed and llr is not None and abs(percent) >= 100:
        code = 1 if llr.startswith("-") else 0
        text.append("FAILED: H0 accepted, no sign of %+g Elo" % sprt["elo1"] if code else
                    "PASSED: H1 accepted, better than %+g Elo" % sprt["elo0"])
    else:
        code = 3
        text.append("NO DECISION: " + ("still running" if running else
                    "stopped; continue with resume (--max-games if the limit was reached)"))
    jsonout.add(run=out, code=code, running=running, llr=None if llr is None else float(llr),
                results={k: dict(zip(("wins", "draws", "losses"), v)) for k, v in match_tally(lines)[0].items()})
    text = "\n".join(text)
    if not running:
        with open(os.path.join(out, "summary.txt"), "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text)
    return code


def prepare_arguments(a):
    if a.calibrate:
        if a.base or a.opponent:
            fail("--calibrate plays --new against itself; leave out --base and --opponent")
        a.base, a.games = a.new, a.games or 1000
    if a.levels:
        if len(a.opponent) != 1 or not a.games:
            fail("--levels needs exactly one --opponent (for example Stockfish) and --games")
        try:
            a.levels = [int(x) for x in a.levels.split(",")]
        except ValueError:
            fail("--levels are numbers, for example 1500,1800,2100")
        a.opponent = a.opponent * len(a.levels)
    if bool(a.base) == bool(a.opponent):
        fail("give either --base (your earlier version) or --opponent (other engines)")
    if a.round_robin and (len(a.opponent) < 2 or a.levels):
        fail("--round-robin needs at least two --opponent and no --levels")
    if a.opponent and not a.games:
        fail("--opponent needs --games; an SPRT compares two versions")
    if not a.cup and a.games is not None and (
            a.games < 2 or a.games // 2 < max(1, pairings(len(a.opponent) + 1, a.round_robin))):
        fail("--games must allow one game pair per pairing")
    if a.games and (a.elo0 is not None or a.elo1 is not None or a.ltc):
        fail("--games plays a fixed number; --elo0, --elo1 and --ltc belong to an SPRT")
    for name in ("nodes", "depth"):
        if getattr(a, name) is not None and getattr(a, name) < 1:
            fail("--%s must be at least 1" % name)
    if a.tc is None and not (a.nodes or a.depth):
        a.tc = "6+0.06"
    if a.tb and not os.path.isdir(a.tb):
        fail("no folder: " + a.tb)
    if (a.new_tc or a.base_tc) and a.ltc:
        fail("--ltc repeats the test with one time control; leave out --new-tc and --base-tc")
    if a.base_tc and not a.base:
        fail("--base-tc needs --base")
    if a.no_adjudication and (a.resign or a.draw):
        fail("--no-adjudication excludes --resign and --draw")
    a.resign_rule, a.draw_rule = (None, None) if a.no_adjudication else rules(a)
    for text in (a.tc, a.new_tc, a.base_tc, a.ltc):
        if text:
            parse_tc(text)


def rules(a):
    try:
        return (adjudication.rule(a.resign, 2, adjudication.RESIGN), adjudication.rule(a.draw, 3, adjudication.DRAW))
    except ValueError as e:
        fail("--resign and --draw: %s" % e)


def adjudication_check(a):
    """What rules for resignation and draw would have done with games that were played to their end."""
    path = a.run if a.run and a.run.lower().endswith(".pgn") else os.path.join(run_folder(a.run), "games.pgn")
    if not os.path.isfile(path):
        fail("file not found: " + path)
    source = sources.PgnFile(path)
    source.update()
    resign, draw = rules(a)
    found = adjudication.replay(source.games, resign, draw)
    if not found["games"]:
        fail("no game that was played to its end in %s; play with --no-adjudication" % path)
    print("Rules: " + adjudication.describe(resign, draw))
    print("%d games played to the end%s" % (found["games"], ", %d left out (ended early or unreadable)"
                                            % found["skipped"] if found["skipped"] else ""))
    print("The rules would have ended %d of them and saved %.1f %% of all moves"
          % (found["ended"], 100 * found["saved"] / max(1, found["plies"])))
    print("Another result than the game really had: %d" % found["wrong"])
    for line in found["examples"][:20]:
        print("  " + line)
    jsonout.add(**{k: found[k] for k in ("games", "skipped", "ended", "wrong", "plies", "saved")})
    return 1 if found["wrong"] else 0


def tournament_match(a):
    """"start" for a tournament: only the engines have to be named."""
    if len(a.engines) < 3:
        fail("a tournament needs three or more engines; for two use start")
    engines = [e if os.path.isfile(e) else shutil.which(e) or e for e in a.engines]
    a.cup = "knockout" if a.knockout else "swiss" if a.swiss is not None else None
    a.new, a.opponent, a.round_robin = engines[0], engines[1:], not (a.gauntlet or a.cup)
    if a.cup == "knockout":
        if len(engines) > 64:
            fail("a knockout has 3 to 64 engines")
        a.games = 4 if a.games is None else a.games
        if a.games < 2 or a.games % 2:
            fail("--games of a knockout is the number of games per match: even and at least 2")
    elif a.cup == "swiss":
        if not 1 <= a.swiss <= cupplan.swiss_rounds_limit(len(engines)):
            fail("--swiss wants 1 to %d rounds for %d engines" % (len(engines) - 1, len(engines)))
        a.games = 2 if a.games is None else a.games
        if a.games < 1:
            fail("--games of a Swiss tournament is the number of games per pairing: at least 1")
    elif a.games is None:
        a.games = GAMES_PER_PAIRING * pairings(len(engines), a.round_robin)
    return start(a)


def limit_text(a):
    parts = ([a.tc] if a.tc else []) + (["nodes=%d" % a.nodes] if a.nodes else [])
    sides = ["%s %s" % (name, tc) for name, tc in (("new", a.new_tc), ("base", a.base_tc)) if tc]
    parts += ["depth=%d" % a.depth] if a.depth else []
    return " ".join(parts) + (" (%s)" % ", ".join(sides) if sides else "")


def start(a):
    prepare_arguments(a)
    if a.elo0 is None and a.elo1 is None:
        a.elo0, a.elo1 = TESTS[a.test]
    if a.elo0 is None or a.elo1 is None or a.elo0 >= a.elo1:
        fail("--elo0 and --elo1 belong together, and elo0 must be the smaller one")
    if not (0 < a.alpha < 0.5 and 0 < a.beta < 0.5):
        fail("--alpha and --beta must be between 0 and 0.5")
    if a.max_games < 2 or a.concurrency < 1:
        fail("--max-games must be at least 2 and --concurrency at least 1")
    if not re.fullmatch(r"[\w.-]+", a.name):
        fail("--name may contain letters, digits, '.', '_' and '-' only")
    fastchess = find_fastchess(a.fastchess)
    a.events = not a.no_live and writes_events(fastchess)
    book = a.openings.lower().endswith(".bin")
    if book and not a.tournament:
        fail("a Polyglot book (.bin) is for tournaments; give an EPD or PGN file")
    if book and a.chess960:
        fail("a Polyglot book cannot be used with --chess960")
    if a.book_depth < 1 or a.book_depth > 200:
        fail("--book-depth must be from 1 to 200")
    for path in [a.new, a.openings] + ([a.base] if a.base else []) + a.opponent:
        if not os.path.isfile(path):
            fail("file not found: " + path)
    if a.base:
        names = tuple(uci_name(os.path.abspath(x), chess960=a.chess960) for x in (a.new, a.base))
    else:
        names = uci_name(os.path.abspath(a.new), chess960=a.chess960), None
    others = {"opp%d" % i: uci_name(os.path.abspath(x), [], a.chess960) for i, x in enumerate(a.opponent, 1)}
    levels = {"opp%d" % i: level for i, level in enumerate(a.levels or [], 1)}
    uci_names = [names[0], *others.values()]
    a.settings = engine_settings(a, uci_names) if a.sets else []
    if a.settings:
        most = max(own.get("threads", a.threads) for own in a.settings)
        if a.concurrency * most > (os.cpu_count() or 1):
            print("WARNING: %d games at a time with up to %d threads are more than the %d cores of this computer"
                  % (a.concurrency, most, os.cpu_count() or 1))
    others = {k: "%s @ %d" % (v, levels[k]) if k in levels else v for k, v in others.items()}
    if a.base and not a.calibrate and digest(a.new) == digest(a.base) and a.new_option == a.base_option:
        print("Note: both programs are the same file with the same options")
    positions, seed = None, None
    if book:
        seed = a.seed if a.seed is not None else time.time_ns() % 2 ** 63
        needed = openings_needed(a)
        positions = polyglot.positions(a.openings, needed, a.book_depth, seed)
        if len(positions) < needed:
            print("Note: the book gives only %d different positions for %d, they will repeat"
                  % (len(positions), needed))
    benches = check_bench(a)
    a.scale, measured, reference = time_scale(a)
    out = os.path.join(runs_folder(), "%s_%s" % (a.name, time.strftime("%Y%m%d_%H%M%S")))
    os.makedirs(out)
    for source, name in [(a.new, "new")] + ([(a.base, "base")] if a.base else []):
        target = os.path.join(out, "engine-" + name)
        shutil.copy2(source, target)
        os.chmod(target, 0o755)
    source = a.openings
    if positions:
        a.openings = os.path.join(out, "openings.epd")
        with open(a.openings, "w", encoding="utf-8") as f:
            f.write("".join(p + "\n" for p in positions))
    ids = ["new", *others]
    shown = dict(zip(ids, uci_names))
    shown["new"] = " ".join([names[0]] + a.new_option)
    set_texts = {i: settings_text(a, own) for i, own in zip(ids, a.settings) if settings_text(a, own)}
    for i, text in set_texts.items():
        shown[i] += " [%s]" % text
    if a.cup:
        kind = ".pgn" if a.openings.lower().endswith(".pgn") else ".epd"
        if not positions:
            shutil.copyfile(a.openings, os.path.join(out, "openings" + kind))
            a.openings = os.path.join(out, "openings" + kind)
        # two programs with the same name are told apart by their file in the tournament
        programs = dict(zip(ids, [a.new] + a.opponent))
        told = {i: n if list(shown.values()).count(n) == 1 else "%s (%s)" % (n, os.path.basename(programs[i]))
                for i, n in shown.items()}
        seen = {}
        for i, n in told.items():  # the same file twice
            seen[n] = seen.get(n, 0) + 1
            if seen[n] > 1:
                told[i] = "%s #%d" % (n, seen[n])
        a.plan = {"kind": a.cup, "seeds": seeding(ids, uci_names), "games": a.games,
                  "rounds": a.swiss or 0, "openings": "openings" + kind, "names": told}
    write_config(a, out)
    others = {k: shown[k] for k in others}
    with open(os.path.join(out, "run.json"), "w", encoding="utf-8") as f:
        json.dump({"fastchess": fastchess, "events": a.events, "tc": limit_text(a), "ltc": a.ltc, "opponents": others or None,
                   "new": shown["new"],
                   "base": " ".join([names[1]] + a.base_option) if a.base else ", ".join(others.values()),
                   "new_sha256": digest(a.new), "base_sha256": digest(a.base) if a.base else None,
                   "new_bench": benches[0], "base_bench": benches[1],
                   "new_rev": {"commit": a.new_rev} if a.new_rev else revision(a.new),
                   "base_rev": {"commit": a.base_rev} if a.base_rev else a.base and revision(a.base),
                   "title": a.title, "text": a.text, "calibrate": a.calibrate, "levels": levels or None,
                   "load_check": not a.no_load_check, "chess960": a.chess960,
                   "scale": a.scale, "measured_nps": measured, "reference_nps": reference,
                   "cup": a.cup, "settings": set_texts or None,
                   "handicap": bool(a.settings and set(a.settings[0]) & {"tc", "nodes", "depth"}),
                   "book": os.path.abspath(source) if book else None, "seed": seed,
                   "book_depth": a.book_depth if book else None}, f, indent=2)
    jsonout.add(run=out, scale=a.scale, measured_nps=measured)
    print("Folder: " + os.path.relpath(out))
    return 0 if a.dry_run else launch(out, a.wait)


def resume(a):
    out = run_folder(a.run)
    if running_pid(out):
        fail("this run is still running")
    if a.max_games and load(out, "run.json").get("cup"):
        fail("a knockout or Swiss tournament has no --max-games")
    if a.concurrency and load(out, "run.json").get("cup"):
        cfg = load(out, "state.json")
        cfg["concurrency"] = a.concurrency
        with open(os.path.join(out, "state.json"), "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    elif a.max_games or a.concurrency:
        cfg = load(out, "state.json")
        n = pairings(len(cfg["engines"]), cfg.get("type") == 0 and len(cfg["engines"]) > 2)
        cfg["rounds"] = a.max_games // 2 // n if a.max_games else cfg["rounds"]
        cfg["concurrency"] = a.concurrency or cfg["concurrency"]
        with open(os.path.join(out, "state.json"), "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    print("Folder: " + os.path.relpath(out))
    return launch(out, a.wait)


def stop(a):
    out = run_folder(a.run)
    pid = running_pid(out)
    if not pid:
        fail("this run is not running")
    os.kill(pid, signal.SIGINT)  # fastchess saves the results and ends
    for _ in range(60):
        if not running_pid(out):
            report(out)
            return 0
        time.sleep(0.5)
    fail("fastchess (process %d) did not end within 30 s" % pid)


def expected(elo0, elo1, alpha, beta, nelo):
    """(chance to pass, expected games) of an SPRT if the true difference is nelo normalized Elo.
    Wald's approximation: the LLR as a random walk with drift per game."""
    scale = math.log(10) / 800
    t0, t1, t = elo0 * scale, elo1 * scale, nelo * scale
    low, high = math.log(beta / (1 - alpha)), math.log((1 - beta) / alpha)
    drift, variance = (t1 - t0) * (t - (t0 + t1) / 2), (t1 - t0) ** 2
    if abs(drift) < 1e-12:
        return -low / (high - low), -low * high / variance
    h = -2 * drift / variance
    passed = (1 - math.exp(h * low)) / (math.exp(h * high) - math.exp(h * low))
    return passed, (passed * high + (1 - passed) * low) / drift


def preview(a):
    elo0, elo1 = TESTS[a.test]
    elo0, elo1 = a.elo0 if a.elo0 is not None else elo0, a.elo1 if a.elo1 is not None else elo1
    if elo0 >= elo1 or not (0 < a.alpha < 0.5 and 0 < a.beta < 0.5) or a.concurrency < 1:
        fail("bounds must be ordered, alpha and beta between 0 and 0.5, concurrency at least 1")
    base, inc, fixed = parse_tc(a.tc)
    # A game lasts about as long as both clocks together: 60 moves each.
    seconds = a.seconds_per_game or 2 * (base + 60 * (inc + fixed)) / 1000
    print("SPRT [%g, %g] normalized Elo, alpha %g, beta %g, %s s, %d games at a time, %.0f s per game (estimate)"
          % (elo0, elo1, a.alpha, a.beta, a.tc, a.concurrency, seconds))
    print("%10s %8s %10s %10s" % ("true nElo", "passes", "games", "hours"))
    for nelo in a.nelo or sorted({elo0 - 5, elo0, (elo0 + elo1) / 2, elo1, elo1 + 5, elo1 + 10}):
        passed, games = expected(elo0, elo1, a.alpha, a.beta, nelo)
        print("%10g %7.0f%% %10.0f %10.1f" % (nelo, 100 * passed, games, games * seconds / a.concurrency / 3600))
    print("Averages; a single test can take several times as long.")
    return 0


def rule_options(s):
    s.add_argument("--resign", metavar="MOVES,SCORE",
                   help="resign after MOVES moves beyond SCORE centipawns for both (default 3,600), or off")
    s.add_argument("--draw", metavar="FROM,MOVES,SCORE",
                   help="draw from move FROM after MOVES moves within SCORE centipawns (default 40,8,10), or off")


def match_options(s):
    """The options that "start" and "tournament" share."""
    s.add_argument("--games", type=int, help="play this many games instead of an SPRT")
    s.add_argument("--name", default="sprt", help="name of the run folder")
    s.add_argument("--tc", help="seconds per game + increment (default 6+0.06), or st=seconds per move")
    s.add_argument("--reference-nps", type=int, metavar="NPS",
                   help="scale the time control to the speed of this computer (default: benchlab.ini)")
    s.add_argument("--no-scale", action="store_true", help="use the time control as given")
    s.add_argument("--speed-nodes", type=int, default=1000000, help="nodes per position of the speed measurement")
    s.add_argument("--nodes", type=int, help="fixed nodes per move; says nothing about speed")
    s.add_argument("--depth", type=int, help="fixed depth per move")
    s.add_argument("--concurrency", type=int, default=fast_cores(), help="default: number of fast cores")
    s.add_argument("--hash", type=int, default=16)
    s.add_argument("--threads", type=int, default=1)
    s.add_argument("--option", action="append", default=[], metavar="NAME=VALUE", help="UCI option for both")
    s.add_argument("--openings", help="EPD or PGN file, for a tournament also a Polyglot book (.bin); "
                                     "default: sprt/openings.epd")
    s.add_argument("--chess960", action="store_true",
                   help="play Chess960; default openings: the 960 start positions in sprt/chess960.epd")
    s.add_argument("--plies", type=int, default=-1, help="moves of a PGN opening, in half moves (default: all)")
    s.add_argument("--tb", metavar="FOLDER", help="Syzygy tables: end games by their result")
    s.add_argument("--tb-pieces", type=int, default=0, help="only up to this many pieces (0: all found)")
    s.add_argument("--no-adjudication", action="store_true", help="play every game to its end")
    rule_options(s)
    s.add_argument("--title", help="name of the test on the spectator page")
    s.add_argument("--text", help="what is tested, for the spectator page")
    s.add_argument("--no-load-check", action="store_true", help="do not watch what else uses the processor")
    s.add_argument("--no-live", action="store_true", help="do not log the engines for the spectator page")
    s.add_argument("--fastchess", help="default: benchlab.ini, then PATH")
    s.add_argument("--wait", action="store_true", help="stay in the foreground until the end")
    s.add_argument("--dry-run", action="store_true", help="only prepare the run folder")


def main():
    p = argparse.ArgumentParser(description="SPRT matches between two builds of a UCI engine.")
    p.add_argument("--config", help="default: benchlab.ini in the current folder")
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("start", help="start a match in the background")
    s.add_argument("--new", required=True, help="program with the change")
    s.add_argument("--base", help="program without the change")
    s.add_argument("--opponent", action="append", default=[], metavar="PROGRAM",
                   help="other engine instead of --base; repeat for a gauntlet")
    s.add_argument("--round-robin", action="store_true",
                   help="everyone plays everyone: --new and two or more --opponent, needs --games")
    s.add_argument("--calibrate", action="store_true",
                   help="--new against itself (default 1000 games); the result must be about zero")
    s.add_argument("--levels", metavar="ELO,ELO",
                   help="play --opponent limited to these UCI_Elo ratings and estimate the rating")
    s.add_argument("--test", choices=sorted(TESTS), default="gain",
                   help="gain = [0, 10] (default), small = [0, 5], noloss = [-10, 0]")
    s.add_argument("--elo0", type=float, help="own lower bound (normalized Elo)")
    s.add_argument("--elo1", type=float, help="own upper bound (normalized Elo)")
    s.add_argument("--alpha", type=float, default=0.05, help="risk of accepting a useless change")
    s.add_argument("--beta", type=float, default=0.05, help="risk of rejecting a good change")
    s.add_argument("--ltc", metavar="TC", help="if the test passes, repeat it at this time control")
    s.add_argument("--max-games", type=int, default=20000)
    s.add_argument("--new-option", action="append", default=[], metavar="NAME=VALUE")
    s.add_argument("--base-option", action="append", default=[], metavar="NAME=VALUE")
    s.add_argument("--new-tc", metavar="TC", help="time control of --new, if it differs from --tc")
    s.add_argument("--base-tc", metavar="TC", help="time control of --base, if it differs from --tc")
    s.add_argument("--new-bench", type=int, metavar="NODES", help="stop unless 'bench' of --new prints this")
    s.add_argument("--base-bench", type=int, metavar="NODES", help="stop unless 'bench' of --base prints this")
    s.add_argument("--no-bench", action="store_true", help="do not run 'bench' before the match")
    s.add_argument("--new-rev", help="commit of --new (default: the checkout it was built in)")
    s.add_argument("--base-rev", help="commit of --base")
    match_options(s)
    s.set_defaults(run_command=start, tournament=False, cup=None, swiss=None, sets=[], seed=None, book_depth=16)
    t = sub.add_parser("tournament", help="three or more engines, everyone against everyone")
    t.add_argument("engines", nargs="+", metavar="ENGINE", help="the first one is the engine under test")
    kind = t.add_mutually_exclusive_group()
    kind.add_argument("--gauntlet", action="store_true", help="the first engine plays each other one")
    kind.add_argument("--knockout", action="store_true", help="matches in rounds, the loser is out")
    kind.add_argument("--swiss", type=int, metavar="ROUNDS", help="Swiss system over this many rounds")
    t.add_argument("--set", dest="sets", action="append", default=[], metavar='"ENGINE:KEY=VALUE,..."',
                   help="own threads, hash, tc, nodes, depth or book of one engine; once per engine")
    t.add_argument("--book-depth", type=int, default=16, help="half moves taken from a Polyglot book (default 16)")
    t.add_argument("--seed", type=int, help="of the draw from a Polyglot book, to repeat the positions")
    match_options(t)
    t.set_defaults(run_command=tournament_match, tournament=True, name="tournament", base=None, calibrate=False, levels=None,
                   test="gain", elo0=None, elo1=None, alpha=0.05, beta=0.05, ltc=None, max_games=20000,
                   new_option=[], base_option=[], new_bench=None, base_bench=None, new_rev=None, base_rev=None,
                   no_bench=True, new_tc=None, base_tc=None)
    r = sub.add_parser("resume", help="continue a stopped match")
    r.add_argument("run", nargs="?", help="run folder (default: the latest)")
    r.add_argument("--max-games", type=int)
    r.add_argument("--concurrency", type=int)
    r.add_argument("--wait", action="store_true")
    r.set_defaults(run_command=resume)
    d = sub.add_parser("adjudication", help="what rules for resignation and draw would have done with a run")
    d.add_argument("run", nargs="?", help="run folder or PGN file (default: the latest run)")
    rule_options(d)
    d.set_defaults(run_command=adjudication_check)
    n = sub.add_parser("nps", help="nodes per second of this computer, for reference_nps")
    n.add_argument("--engine", required=True)
    n.add_argument("--concurrency", type=int, default=fast_cores(), help="searches at the same time, as games")
    n.add_argument("--nodes", type=int, default=1000000, help="nodes per position")
    n.add_argument("--hash", type=int, default=16)
    n.set_defaults(run_command=nps)
    v = sub.add_parser("preview", help="expected games and duration of an SPRT")
    v.add_argument("--test", choices=sorted(TESTS), default="gain")
    v.add_argument("--elo0", type=float)
    v.add_argument("--elo1", type=float)
    v.add_argument("--alpha", type=float, default=0.05)
    v.add_argument("--beta", type=float, default=0.05)
    v.add_argument("--tc", default="6+0.06")
    v.add_argument("--concurrency", type=int, default=fast_cores())
    v.add_argument("--nelo", type=float, action="extend", nargs="+", help="assumed true difference; may be repeated")
    v.add_argument("--seconds-per-game", type=float, help="measured duration of one game")
    v.set_defaults(run_command=preview)
    c = sub.add_parser("confirm")  # used by --ltc
    c.add_argument("run")
    c.set_defaults(run_command=confirm)
    c = sub.add_parser("monitor")  # watches the load of other programs
    c.add_argument("run")
    c.set_defaults(run_command=monitor)
    for name, function, text in (("status", lambda a: report(run_folder(a.run)), "show the result so far"),
                                 ("stop", stop, "stop a match; resume continues it")):
        c = sub.add_parser(name, help=text)
        c.add_argument("run", nargs="?", help="run folder (default: the latest)")
        c.set_defaults(run_command=function)
    a = p.parse_args()
    global CONFIG
    CONFIG = benchlab_config.load(a.config, os.getcwd())
    if a.command in ("start", "tournament"):
        # [paths] openings holds standard positions, so Chess960 does not use it
        default = (os.path.join(HERE, "chess960.epd") if a.chess960
                   else CONFIG.get("paths", "openings") or os.path.join(HERE, "openings.epd"))
        a.openings = a.openings or default
    return a.run_command(a)


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError, KeyError, Gone) as e:
        fail("%s: %s" % (type(e).__name__, e))
