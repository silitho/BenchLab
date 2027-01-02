"""Keeps the tests apart from what else runs on the computer (ME-1059).

BenchLab looks at every process with "ps", so a real match or measurement on the test computer
would change what the tests see. Importing this module puts a "ps" first in PATH that lists only
processes of this test run: those started below the test process, and those that name a file in
the temporary folder of the run (a match that outlives the program which started it). It also
reaches the programs that the tests start. A question about one process ("ps -p") is passed on.
"""

import atexit
import os
import shutil
import sys
import tempfile

MARK = "BENCHLAB_TEST_PS"
PS = '''#!%(python)s -IS
import os, subprocess, sys
args = sys.argv[1:]
if "-p" in args or "-o" not in args:
    os.execv(%(ps)r, ["ps"] + args)
at = args.index("-o") + 1
args[at] = "pid=,ppid=," + args[at]
out = subprocess.run([%(ps)r] + args, capture_output=True)
rows = [(line.split(None, 2), line) for line in out.stdout.splitlines()]
parents = {int(parts[0]): int(parts[1]) for parts, _ in rows if len(parts) == 3}
for parts, line in rows:
    if len(parts) < 3:
        continue
    pid, seen = int(parts[0]), set()
    while pid in parents and pid != %(runner)d and pid not in seen:
        seen.add(pid)
        pid = parents[pid]
    if pid == %(runner)d or %(folder)r in parts[2]:
        sys.stdout.buffer.write(parts[2] + b"\\n")
sys.stderr.buffer.write(out.stderr)
sys.exit(out.returncode)
'''


def install():
    if MARK in os.environ:  # a program of the tests that imports this again
        return
    folder = tempfile.mkdtemp(prefix="benchlab-tests-")
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    program = os.path.join(folder, "ps")
    with open(program, "w", encoding="utf-8") as f:
        f.write(PS % {"python": sys.executable, "ps": shutil.which("ps"), "runner": os.getpid(),
                      "folder": os.path.basename(folder).encode()})
    os.chmod(program, 0o755)
    os.environ.update({MARK: program, "TMPDIR": folder, "PATH": folder + os.pathsep + os.environ.get("PATH", "")})
    tempfile.tempdir = folder


install()
