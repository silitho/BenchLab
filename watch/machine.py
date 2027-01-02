"""What this computer is busy with. One `ps` call, nothing else is run against it."""

import os
import re
import subprocess
import time

from i18n import Msg


def _sysctl(name):
    try:
        return int(subprocess.run(["sysctl", "-n", name], capture_output=True, text=True, timeout=5).stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


FAST, SLOW = _sysctl("hw.perflevel0.physicalcpu"), _sysctl("hw.perflevel1.physicalcpu")
MEMORY = _sysctl("hw.memsize")


if MEMORY is None and hasattr(os, "sysconf") and "SC_PHYS_PAGES" in os.sysconf_names:
    MEMORY = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")


def memory_used():
    """Bytes in use. Linux: total minus available; macOS: active, wired and compressed pages."""
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            info = dict(line.split(":", 1) for line in f)
        return 1024 * (int(info["MemTotal"].split()[0]) - int(info["MemAvailable"].split()[0]))
    except (OSError, KeyError, ValueError):
        pass
    try:
        out = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=5).stdout
        size = int(re.search(r"page size of (\d+)", out).group(1))
        return size * sum(int(re.search(r"%s:\s+(\d+)" % key, out).group(1))
                          for key in ("Pages active", "Pages wired down", "Pages occupied by compressor"))
    except (OSError, AttributeError, subprocess.TimeoutExpired):
        return None


PARENTS = {}  # {process id: its parent}, as of the latest processes()
# sigo-match, also as a copy named after its version ("sigo-match-0.12.0-dev")
SIGO_MATCH = r"sigo-match(-\d[^\s/]*)?"
# A program that plays test games; what it starts plays them for it, whatever its name
RUNNERS = r"(^|/)(fastchess|" + SIGO_MATCH + r")( |$)|[ /](cup|gocup)\.py run "


def match_processes(found, parents):
    """Ids of the programs that run a match and of everything started below them."""
    runners = {pid for pid, _, command in found if re.search(RUNNERS, command)}
    inside = set()
    for pid, _, _ in found:
        chain = []
        while pid and pid not in chain and len(chain) < 20:
            if pid in runners:
                inside.update(chain, [pid])
                break
            chain.append(pid)
            pid = parents.get(pid)
    return inside


def processes():
    """[(process id, CPU seconds used so far, command line)]; notes in PARENTS who started whom."""
    out = subprocess.run(["ps", "-axww", "-o", "pid=,ppid=,time=,command="], capture_output=True, text=True).stdout
    found = []
    PARENTS.clear()
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4:
            try:
                clock = [float(x.replace(",", ".")) for x in re.split("[-:]", parts[2])]
                seconds = sum(v * f for v, f in zip(reversed(clock), (1, 60, 3600, 86400)))
                found.append((int(parts[0]), seconds, parts[3]))
                PARENTS[int(parts[0])] = int(parts[1])
            except ValueError:
                pass
    return found


class Load:
    """CPU share since the last look, from the used CPU time. The %cpu of ps misses search threads."""

    def __init__(self):
        self.last, self.shares, self.span = None, {}, None

    def update(self, found):
        now = time.monotonic()
        current = {pid: seconds for pid, seconds, _ in found}
        if self.last is None:
            self.last = (now, current)
        elif now - self.last[0] >= 5:
            span, before = now - self.last[0], self.last[1]
            self.shares = {pid: max(0.0, s - before[pid]) * 100 / span for pid, s in current.items() if pid in before}
            self.span, self.last = span, (now, current)


class Patterns:
    """What counts as what; set from benchlab.ini."""
    test, measure, bot = r"(fastchess|engine-(new|base))$", r"^\S+ (\S+ )*bench\b", "/lichess-bot/"


def measuring(found):
    """A speed measurement we can recognise: an engine started with the bench command."""
    return any(re.search(Patterns.measure, command) for _, _, command in found)


LOAD = Load()


def state(found):
    LOAD.update(found)
    games, bot, page, other = (Msg("Testpartien (Engines und Matchprogramm)"), Msg("Bots (Lichess, OGS)"),
                               Msg("Zuschauerseite"), Msg("Alles andere"))
    groups = {games: 0.0, bot: 0.0, page: 0.0, other: 0.0}
    playing = match_processes(found, PARENTS)
    for pid, _, command in found:
        cpu = LOAD.shares.get(pid, 0.0)
        program = command.split(" ")[0]
        if Patterns.bot and re.search(Patterns.bot, command) or re.search(r"(^|/)gtp2ogs\b", command):
            key = bot
        elif pid in playing or re.search(Patterns.test, program):
            key = games
        elif re.search(r"watch/server\.py", command):
            key = page
        else:
            key = other
        groups[key] += cpu
    load = os.getloadavg()
    return {"load": [round(x, 2) for x in load], "cores": {"fast": FAST, "slow": SLOW, "all": os.cpu_count()},
            "memory": {"total": MEMORY, "used": memory_used()},
            "cpu": [{"what": k, "percent": round(v)} for k, v in groups.items()] if LOAD.span else None,
            "cpu_seconds": round(LOAD.span) if LOAD.span else None,
            "measuring": measuring(found)}
