#!/usr/bin/env python3
"""Versions of an engine side by side, and the commit that made it weaker.

    python3 history/history.py series --repo ~/engine --build "make -j4" --binary engine v1.0 v1.1 v1.2
    python3 history/history.py bisect --repo ~/engine --build "make -j4" --binary engine --good v1.1 --bad main

series builds every revision and plays each one against the one before it for a fixed number of
games; the Elo differences and their sum are kept in versions.json, which the spectator page shows.

bisect halves the commits between a good and a bad revision. Each step builds one commit and runs a
non-regression SPRT against the good revision with sprt.py (or your own --check command), until the
first bad commit is found. Decided commits are remembered in bisect.json, so a run can be continued.

Builds happen in a git worktree below builds/ in the current folder; your checkout is not touched.

Exit code: 0 = done, 2 = it could not run or a test gave no decision."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import jsonout  # noqa: E402
RELEASE = re.compile(r"v?\d+(\.\d+)+")  # a tag like v1.2 or 0.3.1
SPRT = os.path.join(os.path.dirname(HERE), "sprt", "sprt.py")
RESULT = re.compile(r"^new vs .*: (\d+) games, \+(\d+) =(\d+) -(\d+), [\d.]+ %(?:, Elo ([+-]\d+) \+/- (\d+))?", re.M)


def git(repo, *args):
    p = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if p.returncode:
        raise ValueError("git %s: %s" % (" ".join(args), p.stderr.strip()))
    return p.stdout.strip()


def commit(repo, rev):
    return git(repo, "rev-parse", "--verify", rev + "^{commit}")


def build(a, sha):
    """Path of the program built from this commit; built once and kept in builds/."""
    target = os.path.abspath(os.path.join("builds", sha[:12]))
    if os.path.isfile(target):
        return target
    os.makedirs("builds", exist_ok=True)
    tree = os.path.abspath(os.path.join("builds", "worktree"))
    if not os.path.isdir(tree):
        git(a.repo, "worktree", "add", "--detach", tree, sha)
    else:
        git(tree, "checkout", "--force", "--detach", sha)
    git(tree, "clean", "-ffdxq")  # nothing left over from the commit before
    print("Building %s ..." % sha[:12], flush=True)
    log = os.path.abspath(os.path.join("builds", sha[:12] + ".log"))
    with open(log, "w", encoding="utf-8") as f:
        code = subprocess.run(a.build, shell=True, cwd=tree, stdout=f, stderr=subprocess.STDOUT).returncode
    binary = os.path.join(tree, a.binary)
    if code or not os.path.isfile(binary):
        raise ValueError("building %s failed, see %s" % (sha[:12], log))
    shutil.copy2(binary, target)
    return target


def sprt(new, base, name, sha_new, sha_base, extra):
    """Runs sprt.py until the match ends; (exit code, output)."""
    cmd = [sys.executable, SPRT, "start", "--new", new, "--base", base, "--name", name, "--wait",
           "--new-rev", sha_new, "--base-rev", sha_base, *extra]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(p.stdout, end="", flush=True)
    return p.returncode, p.stdout


def match_options(a):
    extra = ["--tc", a.tc, "--concurrency", str(a.concurrency)]
    for name in ("openings", "fastchess"):
        if getattr(a, name):
            extra += ["--" + name, os.path.abspath(getattr(a, name))]
    return extra


def save(path, data):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(path + ".tmp", path)


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except OSError:
        return default


def series(a):
    if len(a.revs) < 2:
        raise ValueError("give at least two revisions")
    shas = [commit(a.repo, r) for r in a.revs]
    binaries = [build(a, s) for s in shas]
    stored = load(a.file, [])
    total = 0.0
    first = next((t for t in git(a.repo, "tag", "--points-at", shas[0]).split() if RELEASE.fullmatch(t)), None)
    rows = [{"label": a.revs[0], "commit": shas[0], "elo": 0, "error": 0, "total": 0, "games": 0, "release": first}]
    for i in range(1, len(shas)):
        old = next((e for e in stored if e["commit"] == shas[i] and e.get("against") == shas[i - 1]
                    and e.get("tc") == a.tc and e["games"] >= a.games), None)
        if old:
            row = dict(old, label=a.revs[i])
        else:
            code, out = sprt(binaries[i], binaries[i - 1], "version", shas[i], shas[i - 1],
                             ["--games", str(a.games), *match_options(a)])
            found = RESULT.findall(out)
            if code != 0 or not found:
                raise ValueError("no usable result for %s against %s" % (a.revs[i], a.revs[i - 1]))
            n, _, _, _, elo, error = found[-1]
            row = {"label": a.revs[i], "commit": shas[i], "against": shas[i - 1], "tc": a.tc,
                   "games": int(n), "elo": int(elo) if elo else None, "error": int(error) if error else None,
                   "time": int(time.time())}
        tags = git(a.repo, "tag", "--points-at", shas[i]).split()
        row["release"] = next((t for t in tags if RELEASE.fullmatch(t)), None)
        total += row["elo"] or 0  # one side won everything: no Elo figure for this step
        row["total"] = round(total)
        rows.append(row)
        save(a.file, rows)
    print("\n%-20s %-12s %7s %6s %7s %6s" % ("version", "commit", "Elo", "+/-", "sum", "games"))
    for r in rows:
        figures = ("%7s %6s" % ("-", "-")) if r["elo"] is None else "%+7d %6d" % (r["elo"], r["error"])
        print("%-20s %-12s %s %+7d %6d" % (r["label"][:20], r["commit"][:12], figures, r["total"], r["games"]))
    return 0


def is_good(a, sha, good, binary_good):
    binary = build(a, sha)
    if a.check:
        return subprocess.run(a.check.replace("{engine}", binary), shell=True).returncode == 0
    code, _ = sprt(binary, binary_good, "bisect", sha, good,
                   ["--test", "noloss", "--max-games", str(a.max_games), *match_options(a)])
    if code not in (0, 1):
        raise ValueError("no decision for %s; raise --max-games or look at the run, then start again" % sha[:12])
    return code == 0


def bisect(a):
    good, bad = commit(a.repo, a.good), commit(a.repo, a.bad)
    commits = git(a.repo, "rev-list", "--reverse", "--ancestry-path", "%s..%s" % (good, bad)).split()
    if not commits:
        raise ValueError("--bad must be a later commit than --good")
    state = load(a.state, {})
    if (state.get("good"), state.get("bad")) != (good, bad):
        state = {"good": good, "bad": bad, "results": {}}
    # what the page shows: the names, every commit in the range and the one being tested
    subjects = dict(line.split(" ", 1) if " " in line else (line, "") for line in git(
        a.repo, "log", "--ancestry-path", "--format=%H %s", "%s..%s" % (good, bad)).splitlines())
    state.update(good_name=a.good, bad_name=a.bad, pid=os.getpid(), testing=None,
                 commits=[{"sha": s, "subject": subjects.get(s, "")} for s in commits])
    save(a.state, state)
    binary_good = None if a.check else build(a, good)
    low, high = -1, len(commits) - 1  # commits[low] is good (-1: --good), commits[high] is bad
    while high - low > 1:
        mid = (low + high) // 2
        sha = commits[mid]
        if sha not in state["results"]:
            print("\n%d commits left, testing %s" % (high - low - 1, git(a.repo, "log", "-1", "--oneline", sha)), flush=True)
            state["testing"] = sha
            save(a.state, state)
            state["results"][sha] = is_good(a, sha, good, binary_good)
            state["testing"] = None
            save(a.state, state)
        if state["results"][sha]:
            low = mid
        else:
            high = mid
    print("\nFirst bad commit: " + git(a.repo, "log", "-1", "--format=%H %s", commits[high]))
    print("This assumes that %s really is worse than %s." % (a.bad, a.good))
    return 0


def main():
    p = argparse.ArgumentParser(description="Version history and search for a regression.")
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("series", help="Elo from version to version")
    s.add_argument("revs", nargs="+", help="revisions, oldest first")
    s.add_argument("--games", type=int, default=400)
    s.add_argument("--file", default="versions.json")
    s.set_defaults(run=series)
    b = sub.add_parser("bisect", help="find the first bad commit")
    b.add_argument("--good", required=True)
    b.add_argument("--bad", required=True)
    b.add_argument("--check", help="shell command instead of a match; {engine} is the program, exit 0 = good")
    b.add_argument("--max-games", type=int, default=20000)
    b.add_argument("--state", default="bisect.json")
    b.set_defaults(run=bisect)
    for x in (s, b):
        x.add_argument("--repo", required=True, help="git checkout of the engine")
        x.add_argument("--build", required=True, help="shell command that builds the engine, run in a clean worktree")
        x.add_argument("--binary", required=True, help="the built program, relative to the worktree")
        x.add_argument("--tc", default="10+0.1")
        x.add_argument("--concurrency", type=int, default=max(1, (os.cpu_count() or 2) // 2))
        x.add_argument("--openings")
        x.add_argument("--fastchess")
    a = p.parse_args()
    a.repo = os.path.abspath(a.repo)
    return a.run(a)


if __name__ == "__main__":
    try:
        sys.exit(jsonout.run(main))
    except (OSError, ValueError, KeyError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        sys.exit(2)
