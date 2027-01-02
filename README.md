# BenchLab

Test tools for UCI chess engines: find out whether a change makes your engine stronger, watch the
tests live in your home network, tune search constants and measure speed on a quiet machine.
Python 3.9 or newer, standard library only (tuning also needs `python-chess`). macOS and Linux. On Windows only through
[WSL2](INSTALL.md#windows-with-wsl2-untested), which is untested.
Version 0.51.6.

[Website](https://silitho.github.io/BenchLab/) · [Deutsch](README_de.md) · [Installation](INSTALL.md) · [Help](help.md) · [Requirements](docs/SPEC.md) · [Changelog](docs/CHANGELOG.md)

## What it is for

A change can look clever and still make an engine weaker; only many games or a careful measurement
tell. An **SPRT** (sequential probability ratio test) lets the old and new version play until it is
clear whether the change is accepted or rejected. **SPSA** tunes many search constants at once by
letting shifted copies of the engine play each other. A **speed measurement** shows how fast the
program computes. [Explained in the help](help.md#what-the-tests-are-for).

## Quick start

    cd ~/enginetests                                  # your test folder
    python3 ~/benchlab/sprt/sprt.py start --new new/engine --base old/engine --name change
    python3 ~/benchlab/sprt/sprt.py status
    python3 ~/benchlab/watch/server.py --root . # http://<computer>.local:8765/

## Setting up a tournament

Name three or more engines, the first one is yours. They play everyone against everyone, 100 games
per pairing (`--gauntlet`: yours against each of the others; `--games`, `--tc` change the rest):

    cd ~/enginetests
    python3 ~/benchlab/sprt/sprt.py tournament engine-a engine-b engine-c
    python3 ~/benchlab/watch/server.py --root .   # http://<computer>:8765/tournament

`--knockout` or `--swiss 3` instead play a knockout or a Swiss tournament; with `--allow-control` the
tournament page also has a form for a new tournament.

Replace `engine-a` to `engine-c` with the paths of your programs. Step by step:
[Tournament page](help.md#tournament-page).

## Functions

**SPRT matches** (`sprt/sprt.py`): plays two versions of an engine against each other with
fastchess until a sequential probability ratio test accepts or rejects the change. Runs in the
background, can be stopped and resumed, and keeps copies of both programs.

It also plays matches with a fixed number of games, also as a gauntlet against other engines, at
fixed nodes or depth, with a fixed time per move or an own clock per side, repeats an accepted test at a long time control and estimates beforehand how long a
test takes. Before a match it runs `bench` on both programs, so that a wrong or unchanged build is noticed.

**Engine check** (`check/check.py`): protocol, options and time handling, with
`fastchess --compliance` and, if installed, qapla-engine-tester, plus perft against known node
counts, a stress test with broken input and very short time, the symmetry of the static evaluation and
sanitizer reports.

**Test positions** (`epd/epd.py`): runs an EPD suite and keeps the solved positions per version, mates in N
(`dm`) included.

**Chess960**: matches, engine check, replay and live boards (`--chess960`).

**Time control after the computer**: on request the time control is scaled to the speed of the computer
(`sprt.py nps`, `reference_nps`).

**Games at once** (`bench/parallel.py`): how many games the computer plays without slowing down.

**Spectator page** (`watch/server.py`, in English or German after the browser, other languages through the
browser's translation):

- a menu with Now, Tests, Tournaments, Results, Games and Log (on phones at the bottom); warnings stand above
  every view
- all tests at a glance, one line each, with filter, search and pages
- long lists page by page, with a chosen number of lines per page
- a log of what happened: tests created, started, stopped and finished, problems and new versions
- a switch "Chess | Go" if there are tests of both games; with `[ogs] games` also the games of SiGo on OGS
- running games with live boards, clocks, score, depth and principal variation
- per test: games, wins, draws, losses, Elo, nElo, SPRT course, warnings, striking games
- progress across all tests, rating list (with Ordo), archive, replay and PGN download
- queue with estimated durations and, on request, automatic start (`--autostart`); tuning curves, load of the computer
- optionally the current game of your Lichess bot, and where its lost games turned and which won positions it let slip (phase, time left, openings,
  positions as EPD, lost games analysed again if you like)
- every match with its Elo, the openings of your engine against other engines, the scores of your bot and, on the
  dashboard, the influence of the values of a Bayesian optimization

**Parameter tuning** (`spsa/spsa.py`): SPSA over the search constants your engine offers,
from the openings of an EPD file; time losses, crashes and illegal moves are counted.

**Bayesian optimization** (`spsa/bayes.py`): for a few UCI options (best one to three, at most eight) over their whole
range, also logarithmic ranges and choices.

**Tuning for Go** (`spsa/gotune.py`): SPSA or Bayesian optimization of the settings of SiGo.

**Versions** (`history/history.py`): Elo from version to version, and the first bad commit of a
regression.

**Tuning positions** (`tune/positions.py`): quiet positions with results from played games.

**Speed measurement** (`bench/quiet.py`): pauses other computing, measures, restores it.

**Tournaments** (`/tournament`): round robin (`sprt.py tournament`) and gauntlet with
standings and a live crosstable, knockout with its bracket and Swiss system with pairings per round.
Every engine can have its own time, threads, hash, limits and book, openings can come from a Polyglot
book, and with `--allow-control` a form on the page starts or queues a tournament.

**Go matches** of [SiGo](https://github.com/silitho/SiGo) (`sigo-match --events`): results, and the games
under way on their boards on the spectator page, tournaments on the tournament page
([help](help.md#go-matches-sigo)). Round robin, gauntlet, knockout and Swiss tournaments of Go engines
work like the chess ones, with the same form and page ([help](help.md#go-tournaments)).

**Current Elo** of your engine, with range and date, on the spectator page and the dashboard, from the latest match against engines whose rating you know.

**Dashboards** (`/dashboard` of the spectator page): overview, running SPRT, SPSA parameters, engine
health, results against other engines, game list with filters and crosstable, rating list with error
bars and Bayesian optimization. Tests are started and stopped in the queue of the spectator page.

**AI access** (`mcp/benchlab_mcp.py`): an MCP server through which an assistant sees what is running,
reads results, games, logs and the Lichess bot and, if you allow it, starts and stops tests,
tournaments and optimizations and manages the queue.

**Checking the setup**: calibration run, rating against `UCI_Elo` levels, warning about foreign load,
opening file check (`sprt/openings.py`), speed comparison of two builds (`bench/speed.py`), search comparison at a fixed depth (`bench/depth.py`), the first
different move of two versions (`history/diverge.py`), perft differences narrowed to the move.

**Training positions** (`tune/datagen.py`): from self-play at a fixed number of nodes.

**For scripts and CI**: `--json` on the commands, and a GitHub Action (`action.yml`).

**Settings** (`benchlab.ini`): engine name, engine arguments, paths and bot commands per test folder.

## Changing things from the page

With `--allow-control` the queue can start, continue, pause, stop (reset) and delete tests and reorder them.
A browser on the test computer needs nothing else. Another device is paired with a QR code or opens a link
that carries the token: the server prints it, `python3 watch/server.py --link` shows it again, and
`--keep-token` keeps the token over restarts. Do not pass the link on. See [The token](help.md#the-token).

## Limits

The page has no login and answers
private networks only; changes (`--allow-control`) ask other devices for a token. Tested on Linux and macOS.

Licence: GPL 3, see [LICENSE](LICENSE). Programs used but not included: [THIRD_PARTY.md](THIRD_PARTY.md).
