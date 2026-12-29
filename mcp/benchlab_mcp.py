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
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
sys.path[:0] = [TOP, os.path.join(TOP, "watch")]
import benchlab_config  # noqa: E402
import server  # noqa: E402
import sources  # noqa: E402

SPRT = os.path.join(TOP, "sprt", "sprt.py")
CURRENT = "2026-07-28"
LEGACY = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
INFO = {"name": "benchlab", "version": benchlab_config.VERSION}
INSTRUCTIONS = ("Tests of UCI chess engines. An SPRT decides whether a change gains strength; only its verdict "
                "counts, not the Elo of a few games. Matches run for hours: start one, then ask later.")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
VERDICTS = {0: "passed or complete", 1: "failed", 2: "not usable or error", 3: "no decision yet"}


class Refused(Exception):
    """Told to the assistant as the result of the tool, so that it can correct itself."""


def text(kind="string", note="", **more):
    return dict(type=kind, description=note, **more)


RUN = {"run": text(note="name of the run folder as given by list_runs")}


def tool(name, description, properties, required=(), writes=False, destroys=False):
    return {"name": name, "description": description,
            "inputSchema": {"type": "object", "properties": properties, "required": list(required),
                            "additionalProperties": False},
            "annotations": {"readOnlyHint": not writes, "destructiveHint": destroys, "openWorldHint": False}}


READING = [
    tool("list_runs", "All stored matches, newest first, and whether each one is running.", {}),
    tool("run_status", "Games, LLR, verdict and warnings of one match.", RUN, ["run"]),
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
        self.watch = None

    def tools(self):
        return READING + (CONTROL if self.control else [])

    def sprt(self, *args, timeout=60):
        config = ["--config", self.config_file] if self.config_file else []
        done = subprocess.run([sys.executable, SPRT, *config, *args], cwd=self.root, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=timeout)
        return done.returncode, (done.stdout + done.stderr).strip()

    def folder(self, run):
        if not isinstance(run, str) or not NAME.match(run):
            raise Refused("run must be a folder name from list_runs")
        out = os.path.join(self.runs, run)
        if not os.path.isfile(os.path.join(out, "run.json")):
            raise Refused("no run called " + run)
        return out

    def program(self, path):
        if not isinstance(path, str) or not path:
            raise Refused("a program is a path")
        real = os.path.realpath(os.path.join(self.root, path))
        if not any(real.startswith(folder.rstrip(os.sep) + os.sep) for folder in self.allowed):
            raise Refused("%s is outside the allowed folders: %s" % (path, ", ".join(self.allowed)))
        if not os.path.isfile(real) or not os.access(real, os.X_OK):
            raise Refused("%s is not a program" % path)
        return real

    def list_runs(self):
        found = subprocess.run(["ps", "-axww", "-o", "etime=,command="], capture_output=True, text=True).stdout
        running = sources.fastchess_processes(found)
        rows = []
        for name in os.listdir(self.runs) if os.path.isdir(self.runs) else []:
            path = os.path.join(self.runs, name, "run.json")
            try:
                with open(path, encoding="utf-8") as f:
                    info = json.load(f)
            except (OSError, ValueError):
                continue
            rows.append((os.path.getmtime(path), {
                "run": name, "title": info.get("title"), "new": info.get("new"), "base": info.get("base"),
                "tc": info.get("tc"), "running": os.path.realpath(os.path.dirname(path)) in running}))
        return json.dumps([row for _, row in sorted(rows, key=lambda r: -r[0])])

    def run_status(self, run):
        code, out = self.sprt("status", self.folder(run))
        return "%s\nResult: %s" % (out, VERDICTS.get(code, code))

    def results(self, part):
        if part not in READING[2]["inputSchema"]["properties"]["part"]["enum"]:
            raise Refused("unknown part")
        if not self.watch:
            args = SimpleNamespace(root=self.root, cache=None, ordo=None, bot_log=None, bot_pgn=None, queue=None)
            self.watch = server.Watch(args, self.config)
        return json.dumps(json.loads(self.watch.state("en"))[part])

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
        return self.checked("stop", self.folder(run)) or "stopped"

    def resume_test(self, run):
        return self.checked("resume", self.folder(run))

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
