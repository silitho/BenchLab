# Installation

[Deutsch](INSTALL_de.md)

The commands put everything next to each other in your home folder. Other places work as well.

## Ready-made package

The short way: download, unpack, start. Each [release](https://github.com/silitho/BenchLab/releases/latest)
has a ZIP with BenchLab and fastchess for macOS (`macos-arm64` for Apple silicon, `macos-x86_64` for
Intel) and Linux (`linux-x86_64`, `linux-arm64`). Only Python 3.9 or newer has to be there
(see [Requirements](#1-requirements); a compiler and git are not needed).

Linux:

    unzip BenchLab-*-linux-*.zip
    ./BenchLab-*-linux-*/start.sh

macOS: unpack with a double click. The package is not signed with Apple, so macOS blocks what was
downloaded. If you trust it, take the mark off once in Terminal, then open `start.command` with a
double click:

    xattr -dr com.apple.quarantine ~/Downloads/BenchLab-*-macos-*

The start script creates the test folder `~/enginetests` (another one: `start.sh /path/to/folder`),
opens the page in the browser and shows the command that starts a test. Options of the page can be
added, such as `--port 8766` or `--allow-control`.

To update, unpack the new package and delete the old folder once no test from it is running or
waiting. The test folder stays. Tuning still needs [python-chess](#5-python-chess-only-for-tuning).

The steps below are the other way, from the source.

## 1. Requirements

| | macOS | Debian, Ubuntu |
| :-- | :-- | :-- |
| Compiler, git, make | `xcode-select --install` | `sudo apt install build-essential git` |
| Python 3.9 or newer | comes with the command line tools, or python.org / Homebrew | `sudo apt install python3 python3-venv` |

Check with `python3 --version`. A browser from 2024 or later is needed for the page.
Windows is not supported natively; for WSL2 see
[Windows with WSL2](INSTALL.md#windows-with-wsl2-untested) (untested).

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

## Windows with WSL2 (untested)

> **Untested.** Nobody has tried BenchLab under Windows yet. These steps follow from how BenchLab runs
> on Linux and from Microsoft's documentation of WSL (Windows Subsystem for Linux). Reports of what
> works and what does not are welcome.

You need Windows 11, or Windows 10 version 2004 (build 19041) or newer.

### Install WSL

In PowerShell, opened with "Run as administrator":

    wsl --install

Restart the computer, then open "Ubuntu" from the Start menu and choose a user name and password.
`wsl -l -v` in PowerShell should show Ubuntu with version 2. See
[Microsoft's instructions](https://learn.microsoft.com/en-us/windows/wsl/install).

### Install BenchLab

In the Ubuntu window, follow the steps 1 to 8 above, using the column "Debian, Ubuntu". Run
`sudo apt update` first. Keep BenchLab, the engines and the test folder in your Linux home folder,
not below `/mnt/c`, where file access is much slower. Engines have to be Linux programs: build them
in Ubuntu, a Windows `.exe` is not what this guide covers.

### The page

In a browser on Windows, open `http://localhost:8765/`.

### Keep a run going

WSL may shut Ubuntu down when its last window is closed, even with `nohup`. Keep one Ubuntu window
open while a run or the server is working. Alternatively, write this into the file `.wslconfig` in your
Windows user folder (`C:\Users\<name>\.wslconfig`), then run `wsl --shutdown` once while nothing is
running:

    [general]
    instanceIdleTimeout=-1

    [wsl2]
    vmIdleTimeout=-1

`vmIdleTimeout` exists on Windows 11 only. Also set Windows not to go to sleep during a run.

WSL gets all processors and half of the memory by default
([settings](https://learn.microsoft.com/en-us/windows/wsl/wsl-config)). It is a virtual machine, so
speed measurements may vary more than on Linux itself, and other Windows programs take time from the
engines.

### Other devices in the home network

This needs Windows 11 22H2 or newer. Add to `.wslconfig` (under the existing `[wsl2]` line, if there is
one) and run `wsl --shutdown`:

    [wsl2]
    networkingMode=mirrored

Then allow the port in PowerShell as administrator. Replace `192.168.1.0/24` by the address range of
your home network, and set that network to "Private" in Windows:

    New-NetFirewallHyperVRule -Name BenchLab -DisplayName BenchLab -Direction Inbound -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Protocol TCP -LocalPorts 8765 -Profiles Private -RemoteAddresses 192.168.1.0/24

Open `http://<IP address of the Windows computer>:8765/` on the other device (`ipconfig` shows the
address). `Remove-NetFirewallHyperVRule -Name BenchLab` takes the rule away again.

Do not use `netsh interface portproxy` for this: the server would then see Windows as the sender of
every request, and its check that only private networks get an answer would no longer work.

## Update and remove

Update: `git -C ~/benchlab pull`, then restart the server. Remove: delete the folder. Your
test folder is not touched.
