#!/usr/bin/env python3
"""Checks whether a UCI engine behaves: protocol, options, time handling, legal moves.

Runs fastchess --compliance and, if it is installed, qapla-engine-tester --test
(https://github.com/Mangar2/qapla-engine-tester) and keeps their output. Then it compares perft node
counts with known values (if the engine can count), stresses the engine with broken input, very
short time and the smallest hash table and, if the engine has 'eval', compares mirrored positions.
A sanitizer report anywhere in the engine's output fails the check.

    python3 check/check.py --engine build/engine
    python3 check/check.py --engine build/engine --games 40 --tc 10+0.1
    python3 check/check.py --engine build/engine --chess960

Every check has its own folder checks/<name>_<time>/ below the current folder with summary.txt and
the output of the tools and what was said to the engine. Settings come from benchlab.ini ([engine] args, [paths] fastchess, qapla).
Exit code: 0 = passed, 1 = the engine failed a check, 2 = a check could not run."""

import argparse
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import benchlab_config  # noqa: E402
import jsonout  # noqa: E402
import probe  # noqa: E402

COLOR = re.compile(r"\x1b\[[0-9;]*m")
RESULT = re.compile(r"^(PASS|FAIL) +(.*?)\s*$")


def find(option, configured, name):
    path = option or configured or shutil.which(name)
    if path and os.path.isfile(path) and os.access(path, os.X_OK):
        return os.path.abspath(path)
    if option or configured:
        raise ValueError("%s cannot be run: %s" % (name, path))
    return None


def run(command, folder, name, timeout):
    """Runs a tool, keeps its output in folder/name, returns (exit code or None, output)."""
    path = os.path.join(folder, name)
    with open(path, "wb") as f:
        try:
            code = subprocess.run(command, cwd=folder, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT,
                                  timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            code = None
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        return code, COLOR.sub("", f.read()).replace("\r", "")


def compliance(fastchess, engine, args, folder, timeout):
    command = [fastchess, "--compliance", engine] + ([args] if args else [])
    code, output = run(command, folder, "compliance.txt", timeout)
    passed = len(re.findall(r"Passed Step \d+:", output))
    failed = [m.strip() for m in re.findall(r"Failed (Step \d+: .*)$", output, re.M)]
    if code == 0:
        return "passed", ["%d steps passed" % passed]
    if failed:
        return "failed", failed
    return "not run", ["no result, see compliance.txt" if code is not None else "did not end within %d s" % timeout]


def behaviour(qapla, engine, args, a, folder):
    command = [qapla, "--concurrency=%d" % a.concurrency, "--engine", "cmd=" + engine, "name=engine", "tc=" + a.tc]
    if args:
        command.append("args=" + args)
    command += ["--test", "numgames=%d" % a.games, "--logging", "path=" + folder]
    code, output = run(command, folder, "qapla.txt", a.timeout)
    results = {}
    for line in output.splitlines():
        m = RESULT.match(line)
        if m:
            results[m.group(2)] = m.group(1)  # the report is printed more than once
    failed = [name for name, result in results.items() if result == "FAIL"]
    if code is None:
        return "not run", ["did not end within %d s" % a.timeout]
    # 10 engine error, 11 misbehaviour, 12 notes only
    if code in (10, 11):
        return "failed", failed or ["see qapla.txt"]
    if code == 12:
        return "passed", ["%d checks passed, notes: %s" % (len(results) - len(failed), "; ".join(failed))]
    if code == 0 and results and not failed:
        return "passed", ["%d checks passed" % len(results)]
    return "not run", ["exit code %d, see qapla.txt" % code]


def main():
    p = argparse.ArgumentParser(description="Check the behaviour of a UCI engine.")
    p.add_argument("--config", help="default: benchlab.ini in the current folder")
    p.add_argument("--engine", required=True)
    p.add_argument("--name", default="check", help="name of the result folder")
    p.add_argument("--fastchess", help="default: benchlab.ini, then PATH")
    p.add_argument("--qapla", help="qapla-engine-tester; default: benchlab.ini, then PATH")
    p.add_argument("--games", type=int, default=10, help="games of the engine against itself (qapla)")
    p.add_argument("--tc", default="10+0.1", help="time control of these games")
    p.add_argument("--concurrency", type=int, default=2)
    p.add_argument("--perft-depth", type=int, default=4, help="depth of the perft comparison, 0 to leave it out")
    p.add_argument("--chess960", action="store_true", help="also compare perft in Chess960 positions")
    p.add_argument("--no-stress", action="store_true", help="leave out the stress test")
    p.add_argument("--no-eval", action="store_true", help="leave out the symmetry of the evaluation")
    p.add_argument("--timeout", type=int, default=3600, help="seconds for each tool")
    a = p.parse_args()
    config = benchlab_config.load(a.config, os.getcwd())
    if not re.fullmatch(r"[\w.-]+", a.name):
        raise ValueError("--name may contain letters, digits, '.', '_' and '-' only")
    engine = os.path.abspath(a.engine)
    if not (os.path.isfile(engine) and os.access(engine, os.X_OK)):
        raise ValueError("engine cannot be run: " + a.engine)
    fastchess = find(a.fastchess, config.get("paths", "fastchess"), "fastchess")
    qapla = find(a.qapla, config.get("paths", "qapla"), "qapla-engine-tester")
    out = os.path.abspath(os.path.join("checks", "%s_%s" % (a.name, time.strftime("%Y%m%d_%H%M%S"))))
    n, stem = 1, out
    while os.path.exists(out):  # two checks within one second
        n, out = n + 1, "%s_%d" % (stem, n + 1)
    os.makedirs(out)
    args = config.get("engine", "args")

    results = []
    if fastchess:
        results.append(("fastchess --compliance", compliance(fastchess, engine, args, out, min(a.timeout, 600))))
    else:
        results.append(("fastchess --compliance", ("skipped", ["fastchess not found"])))
    if qapla:
        results.append(("qapla-engine-tester --test", behaviour(qapla, engine, args, a, out)))
    else:
        results.append(("qapla-engine-tester --test", ("skipped", ["not installed"])))

    if a.perft_depth > 0:
        results.append(("perft against known counts", probe.perft(engine, config.engine_args(), a.perft_depth,
                                                                 log=os.path.join(out, "perft.log"))))
    if a.chess960:
        results.append(("Chess960 perft", probe.perft(engine, config.engine_args(), max(1, a.perft_depth), chess960=True,
                                                    log=os.path.join(out, "perft960.log"))))
    if not a.no_stress:
        results.append(("stress test", probe.stress(engine, config.engine_args(), log=os.path.join(out, "stress.log"))))
    if not a.no_eval:
        results.append(("eval symmetry", probe.symmetry(engine, config.engine_args(),
                                                        log=os.path.join(out, "eval.log"))))
    results.append(("sanitizer reports", probe.sanitizer(out)))  # last: it reads what the others kept

    states = [state for _, (state, _) in results]
    code = 1 if "failed" in states else 2 if "not run" in states else 0
    lines = ["%s: %s" % (os.path.basename(out), engine)]
    for name, (state, notes) in results:
        lines.append("%s: %s" % (name, state.upper()))
        lines += ["  " + note for note in notes]
    lines.append({0: "PASSED", 1: "FAILED", 2: "INCOMPLETE"}[code] +
                 (" (not all checks ran)" if code == 0 and "skipped" in states else ""))
    text = "\n".join(lines) + "\n"
    with open(os.path.join(out, "summary.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text + "Folder: " + os.path.relpath(out))
    jsonout.add(folder=out, checks=[{"name": n, "state": s, "notes": notes} for n, (s, notes) in results])
    return code


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
