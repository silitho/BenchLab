#!/usr/bin/env python3
"""MCP server: lets an AI assistant ask for the state of the tests, read the results and, if allowed,
start, stop and continue matches. Talks JSON-RPC over standard input and output, standard library only.

  python3 mcp/benchlab_mcp.py --root <test folder> [--allow-control] [--engines <folder>]

It speaks the current protocol (2026-07-28, no handshake) and the older ones with "initialize"."""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
sys.path[:0] = [TOP, os.path.join(TOP, "watch")]
import bayesview  # noqa: E402
import benchlab_config  # noqa: E402
import gorun  # noqa: E402
import machine  # noqa: E402
import queueplan  # noqa: E402
import queuerun  # noqa: E402
import server  # noqa: E402
import sources  # noqa: E402
import tuning  # noqa: E402

SPRT = os.path.join(TOP, "sprt", "sprt.py")
CURRENT = "2026-07-28"
LEGACY = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
INFO = {"name": "benchlab", "version": benchlab_config.VERSION}
INSTRUCTIONS = ("Tests of UCI chess engines. An SPRT decides whether a change gains strength; only its verdict "
                "counts, not the Elo of a few games. Matches run for hours: start one, then ask later.")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
PGN = ("games.pgn", "match.pgn")
# The page speaks German inside; its "en" has no words for these keys of the queue.
STATES = {"läuft": "running", "geplant": "planned", "angehalten": "stopped", "erledigt": "done",
          "vermutlich erledigt": "probably done", "running": "running", "planned": "planned",
          "stopped": "stopped", "done": "done", "probably done": "probably done"}
CONFIRM = "An optimization only proposes values; confirm them with an SPRT."
VERDICTS = {0: "passed or complete", 1: "failed", 2: "not usable or error", 3: "no decision yet"}


class Refused(Exception):
    """Told to the assistant as the result of the tool, so that it can correct itself."""


def text(kind="string", note="", **more):
    return dict(type=kind, description=note, **more)


RUN = {"run": text(note="name of the match as given by list_runs")}


def tool(name, description, properties, required=(), writes=False, destroys=False):
    return {"name": name, "description": description,
            "inputSchema": {"type": "object", "properties": properties, "required": list(required),
                            "additionalProperties": False},
            "annotations": {"readOnlyHint": not writes, "destructiveHint": destroys, "openWorldHint": False}}


READING = [
    tool("current_tests", "Everything that is running now: matches, Bayesian and SPSA optimizations, Go "
         "matches, with their progress. Ask this first when the question is what runs.", {}),
    tool("list_runs", "All stored matches, newest first, and whether each one is running.", {}),
    tool("run_status", "Games, LLR, verdict and warnings of one match.", RUN, ["run"]),
    tool("tuning_status", "Without a name: all optimizations (Bayes and SPSA). With a name: progress and the "
         "best values so far of that one.", {"name": text(note="name as given by tuning_status or current_tests")}),
    tool("queue", "The queued tests in order, with state and estimated times; what comes next.", {}),
    tool("results", "Figures over all tests: verdicts and Elo of the SPRTs, speed, depth and failures per test, "
         "results against other engines, SPSA tuning, test suites and versions.",
         {"part": text(note="which figures", enum=["progress", "health", "opponents", "tuning", "epd", "versions"])},
         ["part"]),
    tool("preview_sprt", "Chance to pass, expected games and hours of an SPRT before starting it.",
         {"test": text(enum=["gain", "small", "noloss"]), "tc": text(note="seconds+increment, e.g. 6+0.06"),
          "concurrency": text("integer", "games at the same time", minimum=1)}),
]
CONTROL = [
    tool("start_test", "Starts an SPRT of 'new' against 'base', or with 'games' a match of fixed length, also "
         "against other engines. Programs must lie inside the folders the server was allowed to use.",
         {"new": text(note="program with the change"), "base": text(note="program without the change"),
          "opponents": text("array", "other engines instead of base; needs games", items={"type": "string"}),
          "games": text("integer", "fixed number of games instead of an SPRT", minimum=2),
          "round_robin": text("boolean", "everyone plays everyone; needs two or more opponents and games"),
          "test": text(enum=["gain", "small", "noloss"]), "tc": text(note="seconds+increment"),
          "name": text(note="name of the run folder"), "title": text(), "text": text(note="what is tested"),
          "concurrency": text("integer", minimum=1),
          "prepare_only": text("boolean", "create the run but do not play")}, ["new"], writes=True),
    tool("stop_test", "Stops a running match; its games are kept.", RUN, ["run"], writes=True, destroys=True),
    tool("resume_test", "Continues a stopped or prepared match.", RUN, ["run"], writes=True),
]


class BenchLab:
    def __init__(self, a):
        self.root = os.path.realpath(a.root)
        self.control = a.allow_control
        self.allowed = [self.root] + [os.path.realpath(f) for f in a.engines]
        self.config = benchlab_config.load(a.config, self.root)
        self.runs = self.config.get("paths", "runs") or os.path.join(self.root, "runs")
        self.config_file = a.config and os.path.abspath(a.config)
        self.queue_file = a.queue and os.path.join(self.root, a.queue)
        self.watch = None
        machine.Patterns.measure = self.config.get("engine", "measure_pattern")

    def tools(self):
        return READING + (CONTROL if self.control else [])

    def sprt(self, *args, timeout=60):
        config = ["--config", self.config_file] if self.config_file else []
        done = subprocess.run([sys.executable, SPRT, *config, *args], cwd=self.root, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=timeout)
        return done.returncode, (done.stdout + done.stderr).strip()

    def folder(self, run):
        """The folder of a match: a name in the runs folder, or a path from the test folder."""
        if not isinstance(run, str) or not all(NAME.match(part) for part in run.split("/")):
            raise Refused("run must be a name from list_runs")
        for base in (self.runs, self.root):
            out = os.path.join(base, run)
            # A path may not lead out through a link; a single folder of the runs folder may be one.
            if base == self.runs and "/" not in run or \
                    os.path.realpath(out).startswith(os.path.realpath(base) + os.sep):
                if any(os.path.isfile(os.path.join(out, n)) for n in ("run.json", *PGN)):
                    return out
        raise Refused("no run called " + run)

    def own(self, run):
        """A match that may be stopped and resumed: only one of the runs folder."""
        out = self.folder(run)
        if "/" in run or os.path.dirname(out) != self.runs:
            raise Refused("only matches in the runs folder can be stopped or resumed")
        return out

    def matches(self):
        """{name: folder} of every match in the runs folder and below the test folder."""
        found = {}

        def add(folder, name):
            if os.path.realpath(folder) not in seen:
                seen.add(os.path.realpath(folder))
                found[name] = folder

        def walk(folder, depth):
            try:
                entries = list(os.scandir(folder))
            except OSError:
                return
            names = {e.name for e in entries}
            if folder != self.root and names & {"run.json", *PGN}:
                add(folder, os.path.relpath(folder, self.root))
            for e in entries:
                if depth and e.is_dir(follow_symlinks=False) and not e.name.startswith(".") \
                        and e.name not in sources.SKIP:
                    walk(e.path, depth - 1)

        seen = set()
        for name in os.listdir(self.runs) if os.path.isdir(self.runs) else []:
            folder = os.path.join(self.runs, name)
            if any(os.path.isfile(os.path.join(folder, n)) for n in ("run.json", *PGN)):
                add(folder, name)
        walk(self.root, 4)
        return found

    def program(self, path):
        if not isinstance(path, str) or not path:
            raise Refused("a program is a path")
        real = os.path.realpath(os.path.join(self.root, path))
        if not any(real.startswith(folder.rstrip(os.sep) + os.sep) for folder in self.allowed):
            raise Refused("%s is outside the allowed folders: %s" % (path, ", ".join(self.allowed)))
        if not os.path.isfile(real) or not os.access(real, os.X_OK):
            raise Refused("%s is not a program" % path)
        return real

    def processes(self):
        return subprocess.run(["ps", "-axww", "-o", "etime=,command="], capture_output=True, text=True).stdout

    def current_tests(self):
        processes = self.processes()
        out = []
        for folder, age in sources.fastchess_processes(processes).items():
            if not folder.startswith(self.root + os.sep) and not folder.startswith(os.path.realpath(self.runs) + os.sep):
                continue
            runs = os.path.realpath(self.runs)
            name = os.path.relpath(folder, runs if os.path.dirname(folder) == runs else self.root)
            entry = {"kind": "match", "name": name, "running_minutes": round(age / 60)}
            match = sources.Matches(self.root).make(folder, True)
            if match:  # none before fastchess has created the game file
                match.update()
                data = match.summary(age)
                entry.update(figures(data), title=data.get("title"),
                             remaining_minutes=data["pace"].get("remaining_minutes"))
            out.append(entry)
        views = bayesview.Views(self.root)
        views.scan()
        for b in views.runs(processes):
            if b["running"]:
                left = b["elapsed"] / b["iteration"] * max(0, b["total"] - b["iteration"]) if b["iteration"] else None
                out.append({"kind": "bayes", "name": b["id"], "iteration": b["iteration"],
                            "of_iterations": b["total"], "games": b["games"], "of_games": b["total_games"],
                            "running_minutes": round(b["elapsed"] / 60),
                            "remaining_minutes": None if left is None else round(left / 60)})
        for t in tuning.Tunings(self.root).state():
            if t["running"]:
                out.append({"kind": "spsa", "name": t["id"], "iteration": t["iteration"],
                            "of_iterations": t["total"], "remaining_minutes": t["remaining_minutes"]})
        go = gorun.GoMatches(self.root)
        for key in sorted(go.running(processes)):
            data = go.get(key).summary(True)
            out.append({"kind": "go", "name": key, "title": data["title"], "games": data["played"],
                        "of_games": data.get("total"), "llr": (data.get("duel") or {}).get("llr")})
        return json.dumps({"running": out, "speed_measurement": machine.measuring(machine.processes())})

    def list_runs(self):
        running = sources.fastchess_processes(self.processes())
        rows = []
        for name, folder in self.matches().items():
            try:
                with open(os.path.join(folder, "run.json"), encoding="utf-8") as f:
                    info = json.load(f)
            except (OSError, ValueError):
                info = {}
            stamps = [os.path.getmtime(p) for p in (os.path.join(folder, n) for n in ("run.json", *PGN))
                      if os.path.isfile(p)]
            rows.append((max(stamps), {
                "run": name, "title": info.get("title"), "new": info.get("new"), "base": info.get("base"),
                "tc": info.get("tc"), "running": os.path.realpath(folder) in running}))
        return json.dumps([row for _, row in sorted(rows, key=lambda r: -r[0])])

    def run_status(self, run):
        folder = self.folder(run)
        if all(os.path.isfile(os.path.join(folder, n)) for n in ("run.json", "state.json")):
            code, out = self.sprt("status", folder)
            return "%s\nResult: %s" % (out, VERDICTS.get(code, code))
        match = sources.Matches(self.root).make(folder, True)  # a match not set up by sprt.py
        if not match:
            raise Refused("no games yet in " + run)
        match.update()
        age = sources.fastchess_processes(self.processes()).get(os.path.realpath(folder))
        data = match.summary(age)
        return json.dumps({"run": run, "running": data["running"], "engines": data["engines"], **figures(data),
                           "warnings": data["problems"]["list"]})

    def tuning_status(self, name=None):
        views = bayesview.Views(self.root)
        views.scan()
        optimizing = views.runs(self.processes())
        spsa = tuning.Tunings(self.root).state()
        if name is None:
            return json.dumps([{"name": b["id"], "kind": "bayes", "running": b["running"], "games": b["games"]}
                               for b in optimizing] +
                              [{"name": t["id"], "kind": "spsa", "running": t["running"],
                                "iteration": t["iteration"], "of_iterations": t["total"]} for t in spsa])
        for t in spsa:
            if t["id"] == name:
                return json.dumps({"name": name, "kind": "spsa", "running": t["running"],
                                   "iteration": t["iteration"], "of_iterations": t["total"],
                                   "remaining_minutes": t["remaining_minutes"], "note": CONFIRM,
                                   "params": [{k: p[k] for k in ("name", "start", "now")} for p in t["params"]]})
        for b in optimizing:
            if b["id"] != name:
                continue
            # The name is one that was found, so it cannot lead anywhere else.
            data = bayesview.read(os.path.join(self.root, name))
            if not data:
                raise Refused("no iteration has finished yet")
            view = bayesview.view(*data)
            out = {"name": name, "kind": "bayes", "running": b["running"], "iterations": view["iterations"],
                   "games": b["games"], "note": CONFIRM,
                   "params": [{k: p[k] for k in ("name", "start", "best", "share")} for p in view["params"]]}
            if b["running"]:
                out["of_iterations"] = b["total"]
                out["remaining_minutes"] = round(b["elapsed"] / b["iteration"] *
                                                 max(0, b["total"] - b["iteration"]) / 60)
            return json.dumps(out)
        raise Refused("no optimization called " + name)

    def page(self):
        if not self.watch:
            args = SimpleNamespace(root=self.root, cache=None, ordo=None, bot_log=None, bot_pgn=None,
                                   queue=self.queue_file)
            self.watch = server.Watch(args, self.config)
        return json.loads(self.watch.state("en"))

    def queue(self):
        if not self.queue_file:
            raise Refused("the server was started without --queue <file>")
        queuerun.read(self.queue_file)  # a broken file is an error, not an empty queue
        data = self.page()["queue"] or {"items": []}
        items = []
        for item in data["items"]:
            entry = {k: item[k] for k in ("title", "text", "folder", "note", "remaining_minutes", "basis")
                     if item.get(k) is not None}
            if "remaining_minutes" not in entry:
                entry.pop("basis", None)  # nothing measured yet
            entry["state"] = STATES.get(item["state"], item["state"])
            for key in ("start", "end"):
                if item.get(key):
                    entry[key] = time.strftime("%Y-%m-%d %H:%M", time.localtime(item[key]))
            if item.get("next"):
                entry["starts_next"] = True
            items.append(entry)
        auto = data.get("auto") or {}
        return json.dumps({"items": items, "automatic_start": bool(auto.get("active")),
                           "paused": bool(auto.get("paused"))})

    def results(self, part):
        spec = next(t for t in READING if t["name"] == "results")
        if part not in spec["inputSchema"]["properties"]["part"]["enum"]:
            raise Refused("unknown part")
        return json.dumps(self.page()[part])

    def preview_sprt(self, test="gain", tc="6+0.06", concurrency=None):
        args = ["preview", "--test=%s" % test, "--tc=%s" % tc]
        if concurrency:
            args.append("--concurrency=%d" % concurrency)
        return self.checked(*args)

    def checked(self, *args, timeout=60):
        code, out = self.sprt(*args, timeout=timeout)
        if code:
            raise Refused(out)
        return out

    def start_test(self, new, base=None, opponents=(), games=None, test=None, tc=None, name=None, title=None,
                   text=None, concurrency=None, prepare_only=False, round_robin=False):
        # "--x=value" throughout, so that no value can be read as an option of its own.
        args = ["start", "--new=" + self.program(new)]
        if base:
            args.append("--base=" + self.program(base))
        args += ["--opponent=" + self.program(p) for p in opponents]
        if name is not None:
            if not NAME.match(name):
                raise Refused("name may hold letters, digits, dot, dash and underscore")
            args.append("--name=" + name)
        if concurrency is not None:
            if concurrency > (os.cpu_count() or 1):
                raise Refused("this computer has %d cores" % os.cpu_count())
            args.append("--concurrency=%d" % concurrency)
        for option, value in (("games", games), ("test", test), ("tc", tc), ("title", title), ("text", text)):
            if value is not None:
                args.append("--%s=%s" % (option, value))
        if round_robin:
            args.append("--round-robin")
        if prepare_only:
            args.append("--dry-run")
        return self.checked(*args, timeout=900)

    def stop_test(self, run):
        return self.checked("stop", self.own(run)) or "stopped"

    def resume_test(self, run):
        return self.checked("resume", self.own(run))

    def call(self, name, arguments):
        spec = next((t for t in self.tools() if t["name"] == name), None)
        if not spec:
            raise KeyError(name)
        schema = spec["inputSchema"]
        kinds = {"string": str, "integer": int, "boolean": bool, "array": list}
        try:
            for key, value in arguments.items():
                if key not in schema["properties"]:
                    raise Refused("unknown argument " + key)
                if type(value) is not kinds[schema["properties"][key]["type"]]:
                    raise Refused("%s must be of type %s" % (key, schema["properties"][key]["type"]))
            missing = [key for key in schema["required"] if key not in arguments]
            if missing:
                raise Refused("missing: " + ", ".join(missing))
            return getattr(self, name)(**arguments), False
        except Refused as e:
            return str(e), True
        except (OSError, ValueError, subprocess.TimeoutExpired) as e:
            return "%s: %s" % (type(e).__name__, e), True


def figures(data):
    """The numbers of a match summary that an assistant needs."""
    stats, sprt = data["stats"], data.get("sprt")
    out = {"games": stats["games"], "of_games": data.get("total"),
           **{k: stats[k] for k in ("wins", "draws", "losses", "elo", "error") if k in stats}}
    if sprt:
        out["sprt"] = {k: sprt[k] for k in ("llr", "lower", "upper", "elo0", "elo1")}
    return out


def error(number, message, data=None):
    out = {"code": number, "message": message}
    if data:
        out["data"] = data
    return {"error": out}


def answer(lab, message):
    """The reply to one message without its id, or None for a notification."""
    if not isinstance(message, dict) or not isinstance(message.get("method"), str):
        return error(-32600, "Invalid request")
    if "id" not in message:
        return None
    method, params = message["method"], message.get("params") or {}
    meta = params.get("_meta") or {}
    version = meta.get("io.modelcontextprotocol/protocolVersion")
    modern = version is not None or method == "server/discover"
    if version is not None and version != CURRENT:
        return error(-32022, "Unsupported protocol version",
                     {"supported": [CURRENT, *LEGACY], "requested": version})
    capabilities = {"tools": {}}
    cache = {"ttlMs": 3600000, "cacheScope": "private"} if modern else {}
    if method == "initialize":
        wanted = params.get("protocolVersion")
        result = {"protocolVersion": wanted if wanted in LEGACY else LEGACY[0], "capabilities": capabilities,
                  "serverInfo": INFO, "instructions": INSTRUCTIONS}
    elif method == "server/discover":
        result = {"supportedVersions": [CURRENT], "capabilities": capabilities, "instructions": INSTRUCTIONS,
                  "_meta": {"io.modelcontextprotocol/serverInfo": INFO}, **cache}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": lab.tools(), **cache}
    elif method == "tools/call":
        arguments = params.get("arguments") or {}
        try:
            if not isinstance(arguments, dict):
                raise KeyError
            out, failed = lab.call(params.get("name"), arguments)
        except KeyError:
            return error(-32602, "Unknown tool or wrong arguments")
        result = {"content": [{"type": "text", "text": out}], "isError": failed}
    else:
        return error(-32601, "Method not found")
    if modern:
        result["resultType"] = "complete"
    return {"result": result}


def main():
    p = argparse.ArgumentParser(description="MCP server of BenchLab.")
    p.add_argument("--root", default=".", help="test folder (default: the current one)")
    p.add_argument("--config", help="default: benchlab.ini in the test folder")
    p.add_argument("--queue", metavar="FILE", help="queue file of the test folder, for the tool queue")
    p.add_argument("--allow-control", action="store_true", help="also offer to start, stop and resume matches")
    p.add_argument("--engines", action="append", default=[], metavar="FOLDER",
                   help="further folder whose programs may be tested; may be repeated")
    lab = BenchLab(p.parse_args())
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except ValueError:
            message, reply = {}, error(-32700, "Parse error")
        else:
            try:
                reply = answer(lab, message)
            except Exception as e:  # one broken request must not end the server
                reply = error(-32603, "%s: %s" % (type(e).__name__, e))
        if reply is not None:
            number = message.get("id") if isinstance(message, dict) else None
            print(json.dumps({"jsonrpc": "2.0", "id": number, **reply}), flush=True)


if __name__ == "__main__":
    main()
