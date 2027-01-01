"""Settings of a test folder, read from benchlab.ini. Every key is optional.

Looked for in this order: the file named with --config, the file in the environment variable
BENCHLAB_CONFIG, benchlab.ini in the given folder. Paths in the file are relative to it."""

import configparser
import os
import re
import shlex
import shutil

VERSION = "0.47.17"  # also in README, SPEC and CHANGELOG

DEFAULTS = {
    "project": {"name": "Engine", "repository_url": "", "ticket_pattern": r"(?<![a-z])[a-z]{2,5}-\d{2,5}",
                "language": "", "notifications": "yes"},
    "engine": {"args": "", "process_pattern": r"(fastchess|engine-(new|base))$",
               "measure_pattern": r"^\S+ (\S+ )*bench\b", "reference_nps": ""},
    "paths": {"fastchess": "", "qapla": "", "ordo": "", "openings": "", "runs": "",
              "opening_names": "", "evaluation_engine": "",
              "engines": "", "tablebases": "", "sigo_match": ""},
    "bot": {"account": "", "log": "", "pgn": "", "process_pattern": "/lichess-bot/",
            "quiet_command": "", "restore_command": "", "idle_command": ""},
    "ogs": {"games": ""},
    "go": {"analyze": "", "seconds": "0.3"},
    "reference": {},  # engine name = its rating
}
PATHS = {"paths": ("fastchess", "qapla", "ordo", "openings", "runs", "opening_names",
                   "evaluation_engine", "engines", "tablebases", "sigo_match"), "bot": ("log", "pgn"),
         "ogs": ("games",)}


def which(name):
    """A program from the PATH, else from bin/ of BenchLab (the ready-made package brings fastchess)."""
    return shutil.which(name) or shutil.which(name, path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "bin"))


class Config:
    def __init__(self, values, folder):
        self.values, self.folder = values, folder

    def get(self, section, key):
        value = self.values[section][key]
        if value and key in PATHS.get(section, ()):
            return os.path.normpath(os.path.join(self.folder, os.path.expanduser(value)))
        return value

    def ratings(self):
        """{engine name in lower case: rating} of [reference]."""
        return {name: int(value) for name, value in self.values["reference"].items()}

    def engine_args(self):
        return shlex.split(self.get("engine", "args"))


def load(path=None, folder="."):
    """Raises ValueError for a file that cannot be used, so that a typo does not pass unnoticed."""
    named = path or os.environ.get("BENCHLAB_CONFIG")
    path = os.path.abspath(named or os.path.join(folder, "benchlab.ini"))
    values = {section: dict(keys) for section, keys in DEFAULTS.items()}
    parser = configparser.ConfigParser(interpolation=None)
    try:
        with open(path, encoding="utf-8") as f:
            parser.read_file(f)
    except FileNotFoundError:
        if named:
            raise ValueError("configuration file not found: " + path)
    except configparser.Error as e:
        raise ValueError("%s: %s" % (path, e))
    for section in parser.sections():
        if section not in values:
            raise ValueError("%s: unknown section [%s]" % (path, section))
        for key, value in parser.items(section):
            if section == "reference":
                if not re.fullmatch(r"[1-9]\d{2,3}", value.strip()):
                    raise ValueError("%s: [reference] %s needs a rating such as 3000, not '%s'" % (path, key, value.strip()))
            elif key not in values[section]:
                raise ValueError("%s: unknown key '%s' in [%s]" % (path, key, section))
            if key.endswith("pattern"):
                try:
                    re.compile(value)
                except re.error as e:
                    raise ValueError("%s: %s in [%s] is not a regular expression: %s" % (path, key, section, e))
            if key == "language" and value.strip() not in ("", "de", "en"):
                raise ValueError("%s: language must be de, en or empty, not '%s'" % (path, value.strip()))
            if key == "notifications" and value.strip() not in ("yes", "no"):
                raise ValueError("%s: notifications must be yes or no, not '%s'" % (path, value.strip()))
            if section == "go" and key == "seconds" and not re.fullmatch(r"\d+(\.\d+)?", value.strip()):
                raise ValueError("%s: [go] seconds must be a number, not '%s'" % (path, value.strip()))
            if key == "reference_nps" and value.strip() and not re.fullmatch(r"[1-9]\d*", value.strip()):
                raise ValueError("%s: reference_nps must be a whole number above 0, not '%s'" % (path, value.strip()))
            values[section][key] = value.strip()
    return Config(values, os.path.dirname(path))
