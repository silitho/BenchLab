"""The form "New tournament" of the tournament page (SPEC FORM): which engines and books are there,
and the call of sprt.py for what was chosen. Every value is checked here and passed to sprt.py as one
argument, without a shell; only names of the test folder's own files are taken."""

import os
import re
import subprocess
import sys

import control
import queuerun

SPRT = control.SPRT
KINDS = ("roundrobin", "gauntlet", "knockout", "swiss")
TC = re.compile(r"(\d{1,6}(\.\d{1,3})?\+\d{1,4}(\.\d{1,3})?|st=\d{1,5}(\.\d{1,3})?)")
NAME = re.compile(r"[\w.-]{1,40}")
TIMEOUT = 600  # the speed measurement of a prepared run takes a while


class Wrong(ValueError):
    def __init__(self, de, en):
        ValueError.__init__(self, en)
        self.text = {"de": de, "en": en}


def listed(folder, test):
    """The names of the files of a folder that pass the test, sorted; hidden ones are left out."""
    try:
        with os.scandir(folder) as entries:
            return sorted((e.name for e in entries if not e.name.startswith(".") and e.is_file() and test(e.path)),
                          key=str.lower)
    except OSError:
        return []


def engine_folder(root, config):
    """[paths] engines, relative to the file it stands in; without it engines/ of the test folder."""
    return config.get("paths", "engines") or os.path.join(root, "engines")


def engines(root, config):
    return listed(engine_folder(root, config), lambda path: os.access(path, os.X_OK))


def books(root):
    return [n for n in listed(os.path.join(root, "books"), lambda path: path.lower().endswith(".bin"))
            if "," not in n]


def tablebases(config):
    folder = config.get("paths", "tablebases")
    return folder if folder and os.path.isdir(folder) else None


def options(root, config):
    """What the form offers."""
    cores = os.cpu_count() or 2
    try:
        out = subprocess.run(["sysctl", "-n", "hw.perflevel0.physicalcpu"], capture_output=True, text=True)
        fast = max(1, int(out.stdout))
    except (OSError, ValueError):
        fast = max(1, cores // 2)
    return {"engines": engines(root, config), "books": books(root), "tablebases": tablebases(config) is not None,
            "defaults": {"tc": "10+0.1", "concurrency": fast, "hash": 16, "threads": 1,
                         "resign": [3, 600], "draw": [40, 8, 10]}}


def number(value, low, high, de, en):
    if isinstance(value, str) and re.fullmatch(r"\d{1,9}", value.strip()):
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise Wrong("%s: eine ganze Zahl von %d bis %d" % (de, low, high),
                    "%s: a whole number from %d to %d" % (en, low, high))
    return value


def time_control(value, de, en):
    value = str(value).strip()
    if not TC.fullmatch(value) or float(value.replace("st=", "").split("+")[0]) <= 0:
        raise Wrong("%s: Sekunden+Zugabe wie 10+0.1 oder st=Sekunden je Zug" % de,
                    "%s: seconds+increment such as 10+0.1, or st=seconds per move" % en)
    return value


def arguments(root, config, data):
    """The arguments of "sprt.py tournament" for the values of the form; Wrong names a bad one."""
    if not isinstance(data, dict):
        raise Wrong("Keine Angaben", "No values")
    kind = data.get("kind")
    if kind not in KINDS:
        raise Wrong("Turnierart wählen", "Choose the kind of tournament")
    name = str(data.get("name") or "").strip() or "tournament"
    if not NAME.fullmatch(name):
        raise Wrong("Name: höchstens 40 Buchstaben, Ziffern, Punkt, Strich und Unterstrich, ohne Leerzeichen",
                    "Name: at most 40 letters, digits, dots, hyphens and underscores, no spaces")
    chosen = data.get("engines")
    offered, folder = engines(root, config), engine_folder(root, config)
    if not isinstance(chosen, list) or not all(isinstance(e, dict) and e.get("name") in offered for e in chosen):
        raise Wrong("Nur Engines aus der Liste sind möglich", "Only engines from the list can be used")
    names = [e["name"] for e in chosen]
    if len(set(names)) != len(names):
        raise Wrong("Jede Engine nur einmal wählen", "Choose every engine once")
    n = len(names)
    if not 3 <= n <= 64:
        raise Wrong("3 bis 64 Engines wählen", "Choose 3 to 64 engines")
    games = number(data.get("games"), 1, 1000, "Partien", "Games")
    if kind != "swiss" and games % 2:
        raise Wrong("Partien: eine gerade Zahl (jede Eröffnung mit beiden Farben)",
                    "Games: an even number (each opening with both colours)")
    args = [os.path.join(folder, e) for e in names]
    if kind == "gauntlet":
        args += ["--gauntlet", "--games", str(games * (n - 1))]
    elif kind == "roundrobin":
        args += ["--games", str(games * n * (n - 1) // 2)]
    elif kind == "knockout":
        args += ["--knockout", "--games", str(games)]
    else:
        rounds = number(data.get("rounds"), 1, n - 1, "Runden", "Rounds")
        args += ["--swiss", str(rounds), "--games", str(games)]
    threads = number(data.get("threads"), 1, 256, "Threads", "Threads")
    hash_mb = number(data.get("hash"), 1, 65536, "Hash (MB)", "Hash (MB)")
    args += ["--name", name, "--tc", time_control(data.get("tc"), "Bedenkzeit", "Time control"),
             "--concurrency", str(number(data.get("concurrency"), 1, 256, "Partien gleichzeitig",
                                         "Games at the same time")),
             "--threads", str(threads), "--hash", str(hash_mb)]
    title = str(data.get("title") or "").strip()
    if title:
        args.append("--title=" + title[:80])
    offered_books = books(root)
    book = data.get("openings") or ""
    if book:
        if book not in offered_books:
            raise Wrong("Nur Bücher aus books/ sind möglich", "Only books from books/ can be used")
        args += ["--openings", os.path.join(root, "books", book), "--book-depth",
                 str(number(data.get("depth", 16), 1, 200, "Buchtiefe", "Book depth"))]
    for rule, limits in (("resign", ((1, 1000), (1, 30000))), ("draw", ((0, 1000), (1, 1000), (0, 30000)))):
        value = data.get(rule)
        if value in (None, "off", False):
            args += ["--" + rule, "off"]
            continue
        de, en = ("Aufgabe", "Resign") if rule == "resign" else ("Remis", "Draw")
        if not isinstance(value, list) or len(value) != len(limits):
            raise Wrong(de + ": Werte fehlen", en + ": values are missing")
        args += ["--" + rule, ",".join(str(number(v, low, high, de, en)) for v, (low, high) in zip(value, limits))]
    if data.get("tb"):
        if not tablebases(config):
            raise Wrong("Kein Ordner mit Syzygy-Tabellen eingestellt", "No folder with Syzygy tables is set")
        args += ["--tb", tablebases(config)]
    for engine in chosen:
        own = []
        for key, de, en, low, high in (("threads", "Threads", "Threads", 1, 256),
                                       ("hash", "Hash", "Hash", 1, 65536),
                                       ("nodes", "Knoten", "Nodes", 1, 999999999),
                                       ("depth", "Tiefe", "Depth", 1, 999)):
            if engine.get(key) not in (None, ""):
                own.append("%s=%d" % (key, number(engine[key], low, high, "%s: %s" % (engine["name"], de),
                                                  "%s: %s" % (engine["name"], en))))
        if engine.get("tc") not in (None, ""):
            own.append("tc=" + time_control(engine["tc"], engine["name"], engine["name"]))
        if engine.get("book"):
            if engine["book"] not in offered_books:
                raise Wrong("Nur Bücher aus books/ sind möglich", "Only books from books/ can be used")
            own.append("book=" + os.path.join(root, "books", engine["book"]))
        if own:
            args += ["--set", "%s:%s" % (os.path.join(folder, engine["name"]), ",".join(own))]
    return args


def create(root, config, config_path, data, start):
    """Prepares the tournament (start false: it waits in the queue) or starts it. Returns
    {"done", "run" or "message": {"de", "en"}}."""
    try:
        args = arguments(root, config, data)
    except Wrong as e:
        return {"done": False, "message": e.text}
    busy = queuerun.busy(root)
    if start and busy:
        return {"done": False, "message": {"de": "Der Rechner ist beschäftigt: " + busy,
                                           "en": "The computer is busy: " + busy}}
    if not start:
        args.append("--dry-run")
        if busy:  # measuring the speed now would disturb what runs, and give a wrong figure
            args.append("--no-scale")
    command = [sys.executable, SPRT] + (["--config", config_path] if config_path else []) + ["tournament"] + args
    try:
        p = subprocess.run(command, cwd=root, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           errors="replace", timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"done": False, "message": {"de": str(e), "en": str(e)}}
    folder = re.search(r"(?m)^Folder: (.+)$", p.stdout)
    if p.returncode or not folder:
        text = (p.stderr.strip() or p.stdout.strip())[-600:]
        return {"done": False, "message": {"de": text, "en": text}}
    return {"done": True, "run": os.path.relpath(os.path.realpath(os.path.join(root, folder.group(1))), root),
            "unscaled": not start and bool(busy)}
