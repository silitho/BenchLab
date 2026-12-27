# Installation

[Deutsch](INSTALL_de.md)

The commands put everything next to each other in your home folder. Other places work as well.

## 1. Requirements

| | macOS | Debian, Ubuntu |
| :-- | :-- | :-- |
| Compiler, git, make | `xcode-select --install` | `sudo apt install build-essential git` |
| Python 3.9 or newer | comes with the command line tools, or python.org / Homebrew | `sudo apt install python3 python3-venv` |

Check with `python3 --version`. A browser from 2024 or later is needed for the page.
Windows is not supported.

## 2. BenchLab

    cd ~
    git clone https://github.com/silitho/BenchLab.git benchlab

There is nothing to build.

## 3. fastchess (needed for SPRT matches and the engine check)

    cd ~
    git clone https://github.com/Disservin/fastchess
    make -C fastchess

The program is `~/fastchess/fastchess`. Make it known in one of three ways: put it on your `PATH`,
pass `--fastchess ~/fastchess/fastchess`, or write it into `benchlab.ini`:

    [paths]
    fastchess = ~/fastchess/fastchess

Optional for the engine check (`check.py`):
[qapla-engine-tester](https://github.com/Mangar2/qapla-engine-tester) (GPL 3). Take a program from
its [releases](https://github.com/Mangar2/qapla-engine-tester/releases) or build it with CMake, then
use `[paths] qapla`, `--qapla` or your `PATH`. On macOS you have to build it yourself, and the
project does not guarantee that it works there.

## 4. Ordo (optional, for the rating list)

[Ordo](https://github.com/michiguel/Ordo) (GPL 3) computes a rating list over all stored games.
Without it the page works as usual, only the list is missing.

    cd ~
    git clone https://github.com/michiguel/Ordo
    make -C Ordo                 # Linux
    ~/Ordo/ordo --version

On macOS the plain `make` fails (`unknown type name 'pthread_spinlock_t'`). Use instead:

    make -C Ordo CFLAGS="-DNDEBUG -DMY_SEMAPHORES -DNSPINLOCKS -flto -I myopt -I sysport"

Then, again, one of: `[paths] ordo = ~/Ordo/ordo` in `benchlab.ini`, `server.py --ordo ~/Ordo/ordo`,
a copy on your `PATH` (`sudo make -C Ordo install`), or clone it to `<test folder>/tools/Ordo`,
where the page finds it by itself.

Both builds are checked with Ordo 1.2.6.

## 5. python-chess (only for tuning)

    cd ~/benchlab
    python3 -m venv venv
    venv/bin/pip install chess

Then start the tuning with `~/benchlab/venv/bin/python`.

## 6. Check

    cd ~/benchlab
    python3 -m unittest discover -s tests

`OK` means everything works. Tests that need something you did not install (python-chess, Node with
Playwright) are skipped.

## 7. Set up a test folder

    mkdir -p ~/enginetests && cd ~/enginetests
    cp ~/benchlab/benchlab.ini.example benchlab.ini

Edit the file, at least `[project] name`. Delete the lines you do not need; see
[the settings](help.md#settings-file-benchlabini).

## 8. First run

    python3 ~/benchlab/sprt/sprt.py start --new /path/new-engine --base /path/old-engine --max-games 100
    python3 ~/benchlab/watch/server.py --root . --cache watch-cache.json

Open `http://localhost:8765/` on the same computer, or `http://<computer name>.local:8765/` from
another device in your home network. macOS may ask whether Python may find devices in the local
network, or accept incoming connections (with the firewall on). Allow it if other devices are to reach
the page.

The server has no login (`--allow-control` adds a token for starting and stopping runs, over
unencrypted HTTP). Do not forward its port and do not tunnel it. With `--allow-control` the server
prints links that enter the token; `watch/server.py --link` shows them again (see
[The token](help.md#the-token)).

To keep it running after you close the terminal:

    nohup nice -n 15 python3 ~/benchlab/watch/server.py --root . > watch.log 2>&1 &

`ps ax | grep watch/server.py` shows its process number, `kill <number>` stops it.

## 9. Dashboards and AI assistant (optional)

The page also has charts at `http://localhost:8765/dashboard`; there is nothing to install for them.
To let an AI assistant read your results over the Model Context Protocol, see
[AI assistants (MCP)](help.md#ai-assistants-mcp).

## Update and remove

Update: `git -C ~/benchlab pull`, then restart the server. Remove: delete the folder. Your
test folder is not touched.
