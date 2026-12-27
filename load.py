"""Which other programs use the processor. Test results suffer when something else computes."""

import os
import re
import subprocess
import time

LIMIT = 50  # percent of one core; less than this is the normal noise of a desktop


def snapshot():
    """{process id: (parent id, CPU seconds used so far, program name)}"""
    out = subprocess.run(["ps", "-axww", "-o", "pid=,ppid=,time=,comm="], capture_output=True, text=True).stdout
    found = {}
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4:
            try:
                clock = [float(x.replace(",", ".")) for x in re.split("[-:]", parts[2])]
                seconds = sum(v * f for v, f in zip(reversed(clock), (1, 60, 3600, 86400)))
                found[int(parts[0])] = (int(parts[1]), seconds, os.path.basename(parts[3]))
            except ValueError:
                pass
    return found


def foreign(before, after, seconds, own=()):
    """(total percent, [(percent, program)]) of everything that does not descend from a process in own."""
    own = set(own) | {os.getpid()}

    def mine(pid):
        seen = set()
        while pid in after and pid not in seen:
            if pid in own:
                return True
            seen.add(pid)
            pid = after[pid][0]
        return False

    used = []
    for pid, (_, cpu, name) in after.items():
        if pid in before and name != "ps" and not mine(pid):
            percent = max(0.0, cpu - before[pid][1]) * 100 / max(seconds, 0.001)
            if percent >= 5:
                used.append((round(percent), name))
    return round(sum(p for p, _ in used)), sorted(used, reverse=True)


def sample(seconds, own=()):
    before, start = snapshot(), time.monotonic()
    time.sleep(seconds)
    return foreign(before, snapshot(), time.monotonic() - start, own)


def describe(used):
    return ", ".join("%s %d %%" % (name, percent) for percent, name in used[:3])
