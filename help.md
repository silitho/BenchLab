# Chess BenchLab help

[Deutsch](help_de.md) · [Installation](INSTALL.md)

- [The test folder](#the-test-folder)
- [SPRT matches](#sprt-matches)
- [Spectator page](#spectator-page)
- [Queue file](#queue-file)
- [Parameter tuning](#parameter-tuning)
- [Speed measurement](#speed-measurement)
- [Settings file benchlab.ini](#settings-file-benchlabini)
- [Troubleshooting](#troubleshooting)

Every tool lists its options with `--help`. `~/chess-benchlab` below stands for the folder you
cloned; `sprt.py` stands for `python3 ~/chess-benchlab/sprt/sprt.py`, and so on.

## The test folder

One folder holds the settings (`benchlab.ini`), the runs (`runs/`) and whatever else your tests
write. Call `sprt.py` from there and give it to the page with `--root`.

## SPRT matches

A sequential probability ratio test (SPRT) plays until the result is clear instead of playing a
fixed number of games. It decides between two hypotheses in normalized Elo: H0 "the difference is
`elo0`" and H1 "the difference is `elo1`". The LLR moves towards one of two bounds; reaching the
upper one accepts the change, reaching the lower one rejects it.

    sprt.py [--config FILE] start --new PROGRAM --base PROGRAM [options]
    sprt.py status [run folder]
    sprt.py stop   [run folder]
    sprt.py resume [run folder] [--max-games N] [--concurrency N] [--wait]

Without a run folder the latest run is meant. `--config` stands before the command.

| Option of `start` | Default | Meaning |
| :-- | :-- | :-- |
| `--new`, `--base` | required | program with and without the change |
| `--name` | `sprt` | name of the run folder: letters, digits, `.`, `_`, `-` |
| `--test` | `gain` | `gain` = [0, 10], `small` = [0, 5], `noloss` = [-10, 0] |
| `--elo0`, `--elo1` | from `--test` | own bounds; give both, `elo0` smaller |
| `--alpha` | 0.05 | risk of accepting a useless change (between 0 and 0.5) |
| `--beta` | 0.05 | risk of rejecting a good change (between 0 and 0.5) |
| `--tc` | `6+0.06` | seconds per game + increment per move |
| `--max-games` | 20000 | stop without a decision after this many games |
| `--concurrency` | fast cores | games at the same time (where fast cores are unknown: half the cores) |
| `--hash` | 16 | UCI option `Hash` in MB |
| `--threads` | 1 | UCI option `Threads` |
| `--option NAME=VALUE` | | UCI option for both, may be repeated |
| `--new-option`, `--base-option` | | UCI option for one side, may be repeated |
| `--openings` | `sprt/openings.epd` | EPD file with start positions |
| `--no-adjudication` | off | play every game to its end |
| `--title`, `--text` | | name and description shown on the page |
| `--new-rev`, `--base-rev` | git checkout of the program | commit of each version, for the "compare code" link |
| `--no-live` | off | do not log the engines; the page then shows no live boards |
| `--fastchess` | ini, then `PATH` | the fastchess program |
| `--wait` | off | stay in the foreground until the end; Ctrl+C stops the match |
| `--dry-run` | off | only prepare the run folder; start it later with `resume` |

Each opening is played twice with colours swapped. Unless switched off, a game is adjudicated as
lost when both engines agree on 6 pawns or more for 3 moves, and as drawn after move 40 when the
score stays within 0.10 pawns for 8 moves. `openings.epd` holds 5000 positions;
`--openings ~/chess-benchlab/sprt/rook_endgames.epd` tests rook endings with 1079 positions.

The match runs detached and survives closing the terminal. On macOS the computer does not fall
asleep while it runs. `stop` lets fastchess save its results; `resume` continues.

**Result of `status`** (also the exit code, and that of `--wait`):

| Code | Meaning |
| :-- | :-- |
| 0 | passed: H1 accepted |
| 1 | failed: H0 accepted |
| 2 | not usable: games ended by a crash, hang or illegal move, or an error |
| 3 | no decision: still running, stopped or game limit reached |

Games lost on time are listed but do not make a run unusable.

**Files of a run** (`runs/<name>_<date>_<time>/`): `engine-new`, `engine-base` (copies, so you can
rebuild meanwhile), `run.json`, `state.json` (fastchess settings and state), `games.pgn`,
`output.txt` (console of fastchess), `fastchess.log` (about 1 MB per game, safe to delete after the
run), `pid`, `summary.txt`.

## Spectator page

    server.py --root <test folder> [options]

| Option | Default | Meaning |
| :-- | :-- | :-- |
| `--root` | required | the test folder |
| `--port` | 8765 | port of the page |
| `--config` | `<root>/benchlab.ini` | settings file |
| `--queue` | | JSON file with planned tests, see [Queue file](#queue-file) |
| `--cache` | | file that keeps figures of old matches, so the archive loads faster |
| `--ordo` | ini, `PATH`, `<root>/tools/Ordo/ordo` | Ordo for the rating list |
| `--bot-log` | `<root>/lichess/lichess-bot/lichess_bot_auto_logs/lichess-bot.log` | log of lichess-bot |
| `--bot-pgn` | `<root>/lichess/games.pgn` | finished games of the bot |

The page is in German and renews itself about every 3 seconds. It only reads files and starts no
engine (Ordo is the one program it runs). It answers private networks only.

**Which matches are found:** folders up to four levels below `--root` that hold `games.pgn` +
`output.txt` (`sprt.py`) or `match.pgn` + `match.log` (your own fastchess script). Folders named
`build`, `src`, `external`, `docs`, `tests`, `tools`, `web`, `website`, `lichess`, `syzygy`,
`vibe-logs`, and hidden folders are skipped. Runs with `fehlstart` (false start) in their name are
left out of lists and figures; runs with `spsa` in their name are treated as tuning, not as tests.

For live boards of your own script add
`-log file=<folder>/live.log level=trace engine=true realtime=true` to fastchess.

### Sections of the page

| Heading on the page | Content |
| :-- | :-- |
| Laufende Partie auf Lichess | current or last game of your bot: board, clocks, score, depth, nodes, expected line, score curve. Hidden without bot files |
| Testpartien | running matches and up to 3 others changed in the last 3 days |
| Parameter-Abstimmung | running tunings and the latest finished one, a curve per constant |
| Fortschritt | all stored SPRT tests with Elo and result, sum of accepted changes, rating list |
| Der Testrechner | load, cores, memory, CPU time of test games, bot, page and everything else |
| Archiv | every match below the folder; press "Archiv laden", then a name to open it |
| Partie nachspielen | replay a finished game; arrow keys or the four buttons; PGN download |
| Warteschlange | planned, running and finished tests with times |

**A test card** shows games, wins, draws and losses of the new version, Elo and nElo with their
95 % range, the LLR bar between "abgelehnt" (rejected) and "angenommen" (accepted), a forecast, and
a red warning for time forfeits, crashes, hangs or illegal moves. "Auffällige Partien" lists games
worth a look (a clear advantage that was not won, or a jump of the score); click to replay at that
move. "Mehr Zahlen" adds games per minute, expected end, LOS, draw ratio, game pairs, Elo and LLR
curves, depth and speed per version, test conditions, the compare link, results by colour and
opening, how games ended and game length.

**Großbild** (big screen) shows one live game in large and changes every 20 seconds.
"Partie festhalten" keeps the current one, "Nächste" moves on, Escape closes.

**Rating list:** computed at most every 10 minutes and not during a speed measurement. The oldest
program is set to 0. Only programs connected through common opponents appear; runs without
`run.json` whose players are just called `new` and `base` are left out. Different time controls
make it a rough comparison.

**"Keine Verbindung"** means the browser cannot reach the server.

**Lichess bot:** works with the debug log of
[lichess-bot](https://github.com/lichess-bot-devs/lichess-bot). Set `[bot] account` to the bot's
user name so that the page knows its side.

## Queue file

Prepared runs (`--dry-run`), running ones and those finished in the last 24 hours appear by
themselves. A JSON file adds planned tests and notes (`watch/queue.example.json`):
`{"items": [ {...}, {...} ]}`, in the order you want them.

| Field | Meaning |
| :-- | :-- |
| `title`, `text` | name and description |
| `folder` | run folder relative to `--root`, for example `runs/lmr_20261226_120000` |
| `done`, `actual_minutes` | mark an entry without folder as finished |
| `note` | extra line below the entry |
| `code` | `{"base": "<commit>", "new": "<commit>"}` for the compare link |
| `plan` | `games`, `tc`, `concurrency`, `sprt` (true/false), `adjudication` (true/false) for an estimate; `minutes` to set the duration yourself; `"kind": "bench"` for a speed measurement |
| `assumption` | text added to the explanation of the estimate |
| `not_before` | if set, the start is labelled "at the earliest" (the value itself is not evaluated) |

An entry without `folder` finds its run by a ticket number such as `ABC-12` in both titles.
Estimates come from the speed of earlier runs and are marked as estimates.

## Parameter tuning

SPSA plays pairs of games between two copies of the engine whose constants are shifted in opposite
directions and moves the constants towards the winner. It needs `python-chess` and does not use
fastchess or `benchlab.ini`.

The engine must offer each constant as a UCI `spin` option. It lists them when started with the
argument `tune`, or you write them into a file, one per line:

    name, int, value, min, max, c_end, r_end
    Margin, int, 50, 0, 100, 5, 0.002

`c_end` is the size of the shift at the end, `r_end` the learning rate at the end.

    venv/bin/python spsa/spsa.py --engine ./engine --iterations 2000 --pairs 4 --state my.json > tuning.log

| Option | Default | Meaning |
| :-- | :-- | :-- |
| `--engine` | required | the engine |
| `--iterations` | 1000 | number of steps |
| `--pairs` | 2 | game pairs per step |
| `--tc` | `5+0.05` | time control |
| `--concurrency` | cores minus 1 | games at the same time |
| `--hash` | 16 | `Hash` in MB; `Threads` is 1 |
| `--params` | all | comma separated subset |
| `--params-file` | | constants from a file |
| `--state` | `spsa_state.json` | progress; start again with the same file to continue |
| `--alpha`, `--gamma`, `--A-ratio` | 0.602, 0.101, 0.1 | SPSA constants; leave them unless you know why |

With an existing state file, `--params` and `--params-file` are ignored. Openings are 12 fixed
short lines; a game is a draw after move 250. At the end the values are printed as `setoption`
lines. The page shows the curves if the output goes into a `.log`, `.txt` or `.out` file below the
test folder.

## Speed measurement

    quiet.py --root <test folder> [--max-wait MINUTES] [--poll SECONDS] -- ./engine bench

1. asks `[bot] idle_command` every `--poll` seconds (10) until it succeeds, at most `--max-wait`
   minutes (30);
2. runs `quiet_command`;
3. runs your measurement in the current folder;
4. always runs `restore_command`, also after an error or Ctrl+C.

The three commands run in a shell in the folder of `benchlab.ini`. Each may be empty;
`quiet_command` and `restore_command` belong together. `--config` names another settings file.
The exit code is that of the measurement, 2 if it could not be run or restoring failed.
Running matches are not stopped; stop them yourself.

## Settings file benchlab.ini

The first of these is used: `--config FILE`, the environment variable `BENCHLAB_CONFIG`,
`benchlab.ini` in the test folder (`sprt.py`: the current folder; page and `quiet.py`: `--root`).

Rules:

- INI format: `[section]`, then `key = value`. Lines starting with `#` or `;` are comments.
  A comment after a value is part of the value.
- Every section and key is optional. An unknown one is an error, so typos show.
- Relative paths are relative to the folder of the file; `~` is your home folder.
- Patterns are Python regular expressions.
- Options on the command line win over the file.

| Section and key | Default | Used by | Meaning |
| :-- | :-- | :-- | :-- |
| `[project] name` | `Engine` | page | name of your engine |
| `[project] repository_url` | empty | page | for "compare code" links, `<url>/compare/a...b` as on GitHub |
| `[project] ticket_pattern` | `(?<![a-z])[a-z]{2,5}-\d{2,5}` | page | ticket numbers in titles, case is ignored |
| `[engine] args` | empty | `sprt.py` | arguments both engines are started with |
| `[engine] process_pattern` | `(fastchess\|engine-(new\|base))$` | page | program names counted as test games in the CPU display |
| `[engine] measure_pattern` | `^\S+ (\S+ )*bench\b` | page | a command line that means a speed measurement is running |
| `[paths] fastchess` | empty | `sprt.py` | fastchess program |
| `[paths] ordo` | empty | page | Ordo program |
| `[paths] openings` | empty | `sprt.py` | EPD file instead of `sprt/openings.epd` |
| `[paths] runs` | empty | `sprt.py` | folder for runs instead of `runs/` below the current folder |
| `[bot] account` | empty | page | user name of the Lichess bot |
| `[bot] log` | empty | page | log of lichess-bot |
| `[bot] pgn` | empty | page | finished games of the bot |
| `[bot] process_pattern` | `/lichess-bot/` | page | command lines counted as the bot |
| `[bot] idle_command` | empty | `quiet.py` | succeeds when nothing is being played |
| `[bot] quiet_command` | empty | `quiet.py` | stops or slows down other computing |
| `[bot] restore_command` | empty | `quiet.py` | brings it back |

The page finds runs below `--root` only, so keep `[paths] runs` inside the test folder.

Example:

    [project]
    name = MyEngine
    repository_url = https://github.com/you/myengine

    [engine]
    args = --no-ini

    [paths]
    fastchess = ~/fastchess/fastchess
    ordo = ~/Ordo/ordo

    [bot]
    account = MyEngineBot
    idle_command = ./bot-is-idle.sh
    quiet_command = ./bot-pause.sh
    restore_command = ./bot-resume.sh

The three scripts are your own.

## Troubleshooting

| Problem | What to do |
| :-- | :-- |
| `fastchess not found` | set `--fastchess` or `[paths] fastchess` |
| `engine does not answer` / `no 'id name'` | check that the program is a UCI engine and `[engine] args` |
| run is `NOT USABLE` | look for "disconnect", "stall" or "illegal" in `output.txt` |
| a run is missing on the page | it must be below `--root`, not in a skipped folder, and have at least one finished game or a recent `run.json` |
| no live boards | the run was started with `--no-live`, or your script lacks the `-log` option |
| no rating list | Ordo not found, fewer than two programs, or the first 10 minutes are not over after a change |
| page not reachable from another device | same network? firewall? try the IP address |
| `spsa.py needs python-chess` | use the Python of the `venv` |
