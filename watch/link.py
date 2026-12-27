"""The link with the token of a spectator page started with --allow-control.

Kept in ~/.config/benchlab/link-<port>.json, readable by its owner only, so that "server.py --link"
can show it again and --keep-token can use the same token after a restart."""

import json
import os
import socket
import subprocess
from urllib.parse import quote


def path(port):
    folder = os.environ.get("BENCHLAB_STATE") or os.path.join(os.path.expanduser("~"), ".config", "benchlab")
    return os.path.join(folder, "link-%d.json" % port)


def saved(port):
    try:
        with open(path(port), encoding="utf-8") as f:
            data = json.load(f)
        return data if data.get("token") else None
    except (OSError, ValueError, AttributeError):
        return None


def save(port, token):
    file = path(port)
    os.makedirs(os.path.dirname(file), mode=0o700, exist_ok=True)
    handle = os.open(file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(handle, "w", encoding="utf-8") as f:
        os.fchmod(f.fileno(), 0o600)
        json.dump({"token": token, "pid": os.getpid()}, f)


def address():
    """The address of this computer in the home network, or None. Nothing is sent."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            found = s.getsockname()[0]
        return None if found.startswith("127.") else found
    except OSError:
        return None


def links(port, token):
    """One line per address. The token stands behind "#", which a browser does not send to the server."""
    hosts = [("on this computer", "localhost"), ("in the home network", address())]
    return ["%s: http://%s:%d/#token=%s" % (where, host, port, quote(token, safe="")) for where, host in hosts if host]


def running(data):
    """Is the server that wrote this still at work?"""
    pid = data.get("pid")
    if not isinstance(pid, int) or pid <= 0:
        return False
    command = subprocess.run(["ps", "-ww", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout
    return "server.py" in command
