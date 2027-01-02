# BenchLab help

[Deutsch](help_de.md) · [Installation](INSTALL.md)

- [What the tests are for](#what-the-tests-are-for): [SPRT](#sprt-explained), [SPSA](#spsa-explained), [speed](#speed-measurement-explained)
- [Self-tests](#self-tests-of-benchlab)
- [The test folder](#the-test-folder)
- [SPRT matches](#sprt-matches)
- [Engine check](#engine-check)
- [Test positions](#test-positions)
- [Spectator page](#spectator-page)
- [Tournament page](#tournament-page)
- [Go matches (SiGo)](#go-matches-sigo)
- [Dashboards](#dashboards)
- [The token](#the-token)
- [Queue file](#queue-file)
- [Parameter tuning](#parameter-tuning)
- [Versions](#versions)
- [AI assistants (MCP)](#ai-assistants-mcp)
- [Speed measurement](#speed-measurement)
- [Settings file benchlab.ini](#settings-file-benchlabini)
- [Troubleshooting](#troubleshooting)
- [Abbreviations](#abbreviations)

Every tool lists its options with `--help`. `~/benchlab` below stands for the folder you
cloned; `sprt.py` stands for `python3 ~/benchlab/sprt/sprt.py`, and so on.

## What the tests are for

A change to a chess engine can look clever and still make it weaker. Reading the code or watching a
few games does not tell: the same program wins and loses against itself by chance. Only many games,
or a measurement under equal conditions, give an answer. BenchLab covers four questions:

| Question | Test | Tool |
| :-- | :-- | :-- |
| Does the engine behave (protocol, options, time)? | engine check | `check.py` |
| Is the new version stronger (or at least not weaker)? | SPRT match | `sprt.py` |
| Which values should the search constants have? | SPSA tuning | `spsa.py` |
| How fast does the program compute? | speed measurement | `quiet.py` |

A usual round: change something, measure the speed, run an SPRT against the previous version, keep
the change only if it passes. Tune with SPSA now and then, and check the tuned values with an SPRT.

### SPRT explained

**SPRT** means *sequential probability ratio test*. Old and new version play game after game. After
each result the test asks: how much more likely are these results if the change is good (H1) than
if it is not (H0)? This ratio, as a logarithm, is the **LLR**. It starts at 0. When it reaches the
upper bound the change is **accepted**, at the lower bound it is **rejected**; with `alpha` and
`beta` at 0.05 the bounds are +2.94 and -2.94. In between, the match goes on.

- **Why not a fixed number of games?** A clearly good or bad change is decided quickly, only close
  cases take long. On average this needs far fewer games. Small gains can still need thousands or
  tens of thousands of games.
- **What can go wrong?** `alpha` is the chance to accept a change that brings only `elo0`, `beta` the
  chance to reject one that brings `elo1`. Some wrong decisions are therefore expected.
- **Elo** is the usual scale for playing strength: +10 Elo is a score of about 51.4 % against the
  old version. **Normalized Elo** (used for the bounds) also accounts for how much results scatter.
- **Which preset?** `gain` for a change that should make the engine stronger, `small` for a change
  expected to bring only a little (finds smaller gains, takes longer), `noloss` for a clean-up or a new function that must not
  cost strength.
- **Reading the result:** "accepted" means the test found the change better than the lower bound. The
  Elo figure shown with it is usually too high for a test that was just accepted, and gains against the
  previous version are larger than against other engines.
- **No decision** is not a proof that the change is worthless; it is not proven either way.

### SPSA explained

**SPSA** means *simultaneous perturbation stochastic approximation*. An engine has numbers that
steer its search, for example how deep it reduces unpromising moves. Trying each value on its own
with a match would take for ever. SPSA changes **all of them at once**:

1. For every constant it picks a random direction.
2. One copy of the engine gets all constants shifted in these directions, a second copy the
   opposite way.
3. The two play a few game pairs.
4. All constants move a little towards the copy that scored better.

One step says almost nothing, because a few games are mostly chance. Over thousands of steps the
chance averages out and the values drift to where the engine plays better. The shifts and the steps
get smaller towards the end.

**SPSA searches, SPRT proves.** The tuned values are a suggestion: test them against the old values
with an SPRT before you take them. Values tuned at a very short time control may not be best at a
long one.

### Speed measurement explained

A faster program sees further in the same time. Most engines have a command such as `bench` that
searches fixed positions and reports nodes per second. Other programs running at the same time
distort that number, so `quiet.py` pauses them, measures and restores them. Compare only figures
from the same computer, and measure more than once. Speed alone is not strength: a change that
makes the search smarter may make it slower and still pass the SPRT.

## Self-tests of BenchLab

The folder `tests/` checks BenchLab itself, not your engine. Run it after installing or
changing something:

    python3 -m unittest discover -s tests

| File | What it checks |
| :-- | :-- |
| `test_bayes.py` | the Bayesian optimization: game pairs, logarithmic ranges, choices, more settings |
| `test_bayes_queue.py` | a Bayesian optimization in the queue |
| `test_benchlab.py` | settings file, preparing SPRT runs, bench check and exit codes, page basics, dashboards, speed measurement, tuning, engine check, test positions, games at once, versions, Bayesian optimization, tuning positions, events, AI access, documentation |
| `test_tournament.py` | round robin, standings, crosstable, tournament page |
| `test_cup.py` | knockout and Swiss tournaments, settings per engine, Polyglot books, the form "New tournament" |
| `test_go.py` | Go matches of sigo-match, their pages |
| `test_gocup.py` | Go tournaments, separate engine folders, the form for Go |
| `test_names.py` | titles and engine names the pages show |
| `test_tools.py` | calibration, rating levels, time control by speed, Chess960 and the other tools, dashboard views |
| `test_icons.py` | the tab and home screen icons of the pages |
| `test_strength.py` | the current Elo from a match against engines of known rating |
| `test_go_home.py` | Go on the start page: strength, finished matches |
| `test_queue.py` | order of the queue, starting the next test, version on the page |
| `test_token.py` | the token of the page and the links that enter it |
| `test_interim.py` | what the page server keeps on disk so that a restart reads only new games |
| `test_loadtime.py` | compression, browser cache and the figures shown right after a restart |
| `test_watch_page.py` | the spectator page on a made-up test folder: figures, warnings, replay, live boards, queue, rating list, bot; in the browser too |
| `fake_engine.py` | a tiny engine with random moves, used by the tests |

The tests need no real engine and no fastchess. Which requirement each one covers is in
[docs/SPEC.md](docs/SPEC.md).

## The test folder

One folder holds the settings (`benchlab.ini`), the runs (`runs/`) and whatever else your tests
write. Call `sprt.py` from there and give it to the page with `--root`.

Every command except `quiet.py` also takes `--json`: one JSON object with `exit`, the printed lines in
`output` and the figures of the command on standard output; the text goes to standard error.

## SPRT matches

A sequential probability ratio test (SPRT) plays until the result is clear instead of playing a
fixed number of games. It decides between two hypotheses in normalized Elo: H0 "the difference is
`elo0`" and H1 "the difference is `elo1`". The LLR moves towards one of two bounds; reaching the
upper one accepts the change, reaching the lower one rejects it.

    sprt.py [--config FILE] start --new PROGRAM --base PROGRAM [options]
    sprt.py tournament ENGINE ENGINE ENGINE [ENGINE ...] [options]
    sprt.py status [run folder]
    sprt.py stop   [run folder]
    sprt.py resume [run folder] [--max-games N] [--concurrency N] [--wait]
    sprt.py preview [--test gain] [--tc 10+0.1] [--concurrency N] [--nelo X [X ...]]

Without a run folder the latest run is meant. `--config` stands before the command.

| Option of `start` | Default | Meaning |
| :-- | :-- | :-- |
| `--new` | required | program with the change |
| `--base` | | program without the change; exactly one of `--base` and `--opponent` |
| `--opponent PROGRAM` | | another engine; repeat for a gauntlet, needs `--games` |
| `--round-robin` | off | everyone plays everyone: `--new` and two or more `--opponent`, needs `--games` |
| `--games N` | | a fixed number of games instead of an SPRT |
| `--name` | `sprt` | name of the run folder: letters, digits, `.`, `_`, `-` |
| `--test` | `gain` | `gain` = [0, 10], `small` = [0, 5], `noloss` = [-10, 0] |
| `--elo0`, `--elo1` | from `--test` | own bounds; give both, `elo0` smaller |
| `--alpha` | 0.05 | risk of accepting a useless change (between 0 and 0.5) |
| `--beta` | 0.05 | risk of rejecting a good change (between 0 and 0.5) |
| `--tc` | `6+0.06` | seconds per game + increment per move, or `st=0.5` for a fixed time per move |
| `--new-tc`, `--base-tc` | `--tc` | own time control for one side (time odds); not with `--ltc` |
| `--nodes N`, `--depth N` | | fixed nodes or depth per move; without `--tc` there is no clock then |
| `--ltc TC` | | if the SPRT passes, the same test runs again at this time control |
| `--max-games` | 20000 | stop without a decision after this many games |
| `--concurrency` | fast cores | games at the same time (where fast cores are unknown: half the cores) |
| `--hash` | 16 | UCI option `Hash` in MB |
| `--threads` | 1 | UCI option `Threads` |
| `--option NAME=VALUE` | | UCI option for both, may be repeated |
| `--new-option`, `--base-option` | | UCI option for one side, may be repeated |
| `--openings` | `sprt/openings.epd` | EPD or PGN file with start positions; for a tournament also a Polyglot book (`.bin`) |
| `--chess960` | off | play Chess960 from the 960 start positions in `sprt/chess960.epd` (see below) |
| `--plies N` | all | so many half moves of a PGN opening |
| `--tb FOLDER` | | Syzygy tables: end games by their result; leave out when endgames are tested |
| `--tb-pieces N` | all found | only up to this many pieces |
| `--no-adjudication` | off | play every game to its end |
| `--resign MOVES,SCORE` | `3,600` | lost when both engines agree on SCORE centipawns or more for MOVES moves; `off` switches it off |
| `--draw FROM,MOVES,SCORE` | `40,8,10` | draw from move FROM when the score stays within SCORE centipawns for MOVES moves; `off` switches it off |
| `--title`, `--text` | | name and description shown on the page |
| `--new-rev`, `--base-rev` | git checkout of the program | commit of each version, for the "compare code" link |
| `--no-live` | off | do not log the engines; the page then shows no live boards |
| `--new-bench N`, `--base-bench N` | | stop unless `bench` of that program prints this node count |
| `--no-bench` | off | do not run `bench` before the match |
| `--fastchess` | ini, then `PATH` | the fastchess program |
| `--wait` | off | stay in the foreground until the end; Ctrl+C stops the match |
| `--dry-run` | off | only prepare the run folder; start it later with `resume` |

**Matches with a fixed number of games** measure how strong a version is, not only whether a change
helps: `--games 400` against your earlier version, or one or more `--opponent` programs (gauntlet:
your new version plays each of them). Opponents are started where they are, without `[engine] args`.
`status` shows wins, draws, losses, score and Elo with a 95 % range per opponent; exit code 0 once all
games are played.

    sprt.py start --new build/engine --opponent /opt/a/a --opponent /opt/b/b --games 800 --tc 10+0.1

**Fixed nodes or depth** (`--nodes`, `--depth`) is a quick pre-check of evaluation changes. It says
nothing about lost speed; the page marks such runs.

**Long time control.** With `--ltc 60+0.6` an accepted test starts again with that time control in its
own run folder (`<name>-ltc_...`). A small process waits for the end of the first run; after a
restart of the computer, `resume` starts it again.

**Preview.** `preview` shows for assumed true differences (normalized Elo) the chance that the test
passes, the expected number of games and the hours. The duration per game is taken as both clocks
with 60 moves each, or `--seconds-per-game`. These are averages of an approximation.

**Latency and time left.** `status` and the page show per program the latency (time measured by
fastchess minus time reported by the engine) and the smallest time left on the clock, with a warning
below 50 ms.

**Bench check.** `start` runs `<program> bench` for both programs, records the node counts and
shows them on the page. The number is a fingerprint of the search: if both programs have the same
one, the change does not affect the search and a note says so (engine options are not applied to
`bench`). Give `--new-bench` with the number you expect to be sure the right build is tested.
Programs without a `bench` command are tested as before.

Each opening is played twice with colours swapped. Unless switched off, a game is adjudicated as
lost when both engines agree on 6 pawns or more for 3 moves, and as drawn after move 40 when the
score stays within 0.10 pawns for 8 moves. `openings.epd` holds 5000 positions;
`--openings ~/benchlab/sprt/rook_endgames.epd` tests rook endings with 1079 positions.

**Time per side.** `--tc 6+0.06 --new-tc 12+0.12` gives the new version twice the time, which shows
what more time is worth; `--tc st=0.5` gives every move half a second (50 ms margin, so that an
engine is not forfeited for answering a moment late).

**Are the rules safe?** Play a match to the end, then ask what a rule would have done with it:

    sprt.py start --new engine --base engine-old --games 1000 --no-adjudication --name full
    sprt.py adjudication runs/full_... --resign 3,400 --draw 30,6,15

It reports how many games the rules would have ended, how many of them with another result than the
game really had (exit code 1 if any), and how many moves that would have saved. It takes a run folder
or a PGN file with scores in fastchess's form; without `--resign` and `--draw` it checks the defaults.

The match runs detached and survives closing the terminal. On macOS the computer does not fall
asleep while it runs. `stop` lets fastchess save its results; `resume` continues.

**Time control after the speed of the computer.** The same `--tc` gives a slow computer less search
than a fast one. With a reference speed BenchLab measures the computer before a run and scales the
time control:

```sh
python3 sprt/sprt.py nps --engine build-old/engine     # on the computer the times are meant for
```

Put the printed line into `benchlab.ini` (`[engine] reference_nps = …`), or give `--reference-nps` to
`start`. A computer half as fast then plays twice the base time and increment, also for `--ltc`.
`--no-scale` uses the times as given; `--nodes` and `--depth` are never scaled. The measurement is
made with the program of `--base` (of `--new` against other engines), with as many searches at the
same time as the match keeps cores busy, `--speed-nodes` (1000000) nodes per position. `status` shows
the factor. The reference belongs to the engine it was measured with: after a change that makes the
engine much faster or slower, measure it again. A resumed run keeps its times. Engines of others get
the same factor.

**Chess960.** `--chess960` plays Fischer Random: fastchess sends `UCI_Chess960 true` to the engines
(all of them need that option, otherwise `start` stops) and castling is written as "king takes own
rook". Without `--openings` the games start from `sprt/chess960.epd`, all 960 start positions;
`[paths] openings` is not used because it holds standard positions. Replay, live boards and the engine
check (`check.py --chess960`) understand these castlings. A time control is measured and scaled as in
standard chess. `datagen.py` and the Lichess bot part stay with standard chess.

**Result of `status`** (also the exit code, and that of `--wait`):

| Code | Meaning |
| :-- | :-- |
| 0 | accepted (H1) |
| 1 | rejected (H0) |
| 2 | not usable: games ended by a crash, hang or illegal move, or an error |
| 3 | no decision: still running, stopped or game limit reached |

Games lost on time are listed but do not make a run unusable.

**Files of a run** (`runs/<name>_<date>_<time>/`): `engine-new`, `engine-base` (copies, so you can
rebuild meanwhile), `run.json`, `state.json` (fastchess settings and state), `games.pgn`,
`output.txt` (console of fastchess), `events.ndjson` (moves and evaluations for the live boards, with a fastchess that has `-events`), `fastchess.log` (about 1 MB per game without `events.ndjson`, small with it; safe to delete after the
run), `pid`, `summary.txt`.

### Checking the setup and the engines

**Calibration.** `sprt.py start --new ENGINE --calibrate` lets a program play against itself (1000
games, or `--games`). The result must be about zero. Exit code of `status`: 0 within the noise, 1
suspicious. By chance this happens 1 time in 20, so repeat it before you look for a fault.

**Rating against levels.** `sprt.py start --new ENGINE --opponent stockfish --levels 1500,1800,2100
--games 300` plays against the opponent limited to these `UCI_Elo` ratings and estimates the rating of
your engine with its 95 % range. It is a rough guide: the levels of an engine are not a rating list.

**Foreign load.** While a match runs, BenchLab checks every half minute what else uses the processor.
`status` warns if other programs used more than half a core, and names them. `--no-load-check` turns
it off. The samples are in `load.json` of the run.

**Opening file.** `openings.py FILE.epd` reports unreadable and impossible positions, duplicates,
finished games and positions where one side has at least `--max-material` (3) pawns more after all
captures. With `--engine PROGRAM` positions that the engine judges beyond `--max-score` (1.5) pawns at
`--nodes` (100000) are reported too. `--out` writes the file without them, `--limit` (20) sets how many
findings are printed. Exit code: 0 clean, 1 findings.

**First difference.** `diverge.py games.pgn` shows for every game pair of an SPRT the first position in
which the new and the base version chose differently; `diverge.py old.pgn new.pgn` compares two
matches of the same kind against other engines (`--engine` and `--base` name the players, `--limit`
the number of positions shown). With `--nodes` games repeat exactly, otherwise chance plays a part.

## Engine check

Finds errors in how an engine behaves, without a match. Use it before a release.

    check.py [--config FILE] --engine PROGRAM [options]

It runs `fastchess --compliance` (start, UCI commands, positions) and, if it is installed,
[qapla-engine-tester](https://github.com/Mangar2/qapla-engine-tester) `--test` (options, time
handling, games against itself). Then BenchLab checks the following itself:

- **perft**: counts the positions of six well known test positions and compares them with the
  [published numbers](https://www.chessprogramming.org/Perft_Results). A difference means a bug in
  move generation. Skipped if the engine has neither `go perft N` nor `perft N`.
- **stress test**: broken and random commands, clocks with 1 ms, `stop` right after `go infinite`,
  a search with 1 MB hash and a game of 400 moves. The engine must stay alive and answer with legal
  moves.
- **symmetry of the evaluation**: if the engine has the command `eval` (with a line
  `Eval (side to move): N`, or Stockfish's `Final evaluation`), twelve positions and their mirror images
  (ranks flipped, colours swapped) must get the same value. A difference points to a term that treats
  White and Black differently. Skipped for other engines; `--no-eval` for an engine that is meant to.
- **sanitizer reports**: any report of AddressSanitizer, LeakSanitizer, UndefinedBehaviorSanitizer,
  ThreadSanitizer or MemorySanitizer in the engine's output fails the check, even if the engine goes on.
  BenchLab does not build the engine: build it with the sanitizer yourself (for example
  `-fsanitize=address,undefined`) and give that program to `--engine`. Such a build is slow, so
  `--perft-depth 3` is a good choice.

| Option | Default | Meaning |
| :-- | :-- | :-- |
| `--engine` | required | the engine |
| `--name` | `check` | name of the result folder |
| `--fastchess` | ini, then `PATH` | the fastchess program |
| `--qapla` | ini, then `PATH` | qapla-engine-tester |
| `--games` | 10 | games of the engine against itself (qapla) |
| `--tc` | `10+0.1` | time control of these games |
| `--concurrency` | 2 | games at the same time |
| `--timeout` | 3600 | seconds for each tool; fastchess gets at most 600 |
| `--perft-depth` | 4 | depth of the perft comparison, 0 leaves it out; deeper takes much longer |
| `--no-stress` | off | leave out the stress test |
| `--no-eval` | off | leave out the symmetry of the evaluation |
| `--chess960` | off | also compare perft in six Chess960 positions with castling |
| `--config` | `benchlab.ini` | settings file |

`[engine] args` is passed to the engine. The output of both tools, `summary.txt` and what was sent to
the engine and answered (`perft.log`, `stress.log`, `eval.log`) are kept in
`checks/<name>_<date>_<time>/`. Exit code: 0 passed, 1 the engine failed a check, 2 a check could
not run. A tool that is not installed is listed as skipped. With 10 games a run takes a few minutes.

**Narrowing a perft difference.** The first wrong position is followed down with the counts per move
(`go perft N` listing `e2e4: 20`), and `summary.txt` names the position and the missing or illegal move.

### In GitHub Actions

The repository is also an action. After the step that builds your engine:

    - uses: silitho/BenchLab@main
      with:
        engine: build/engine
        base: base/engine      # optional: short SPRT

It builds fastchess, runs the engine check with perft and, with `base`, an SPRT that only fails if the
change is rejected or the run is unusable. Inputs: `perft-depth` (4), `tc` (`4+0.04`), `max-games`
(400), `test` (`noloss`), `fastchess-version`. With a small C++ engine the check takes about a minute;
the SPRT of 400 games at `4+0.04` adds about 40 minutes. Runners are shared computers, so treat results with
care and confirm strength on a quiet machine.

## Test positions

A test suite is a file in EPD format: one position per line with the best move (`bm`) or a move to
avoid (`am`), for example Win at Chess, Bratko-Kopec or the Strategic Test Suite. BenchLab
brings no suite; take one whose licence you accept. Lines with `dm N` (mate in N moves) are read as
well: such a position is solved if the engine's last score is `mate N` and the move agrees with `bm`
and `am`, if given. The result counts the mates found, longer, shorter and not found. The number of solved positions shows tactical
or endgame blunders between versions. It does not tell whether a version is stronger: that is what
an SPRT is for.

    epd.py run --engine PROGRAM --suite FILE.epd [options]
    epd.py history

| Option | Default | Meaning |
| :-- | :-- | :-- |
| `--engine` | required | the engine |
| `--suite` | required | EPD file |
| `--label` | engine's name | name of the version |
| `--movetime` | 1000 | milliseconds per position |
| `--depth`, `--nodes` | | fixed depth or nodes instead (give only one of the three) |
| `--hash` | 16 | hash table in MB |
| `--concurrency` | 1 | positions at the same time |
| `--go-mate` | off | search positions with `dm` with `go mate N` (not every engine can) |
| `--timeout` | 600 | seconds per position with `--depth`, `--nodes` or `--go-mate` |
| `--history` | `epd_history.json` | file with all runs |
| `--config` | `benchlab.ini` | settings file, given before `run` |

Every run is added to the history file in the current folder and compared with the run before it on
the same suite and limit: newly solved and no longer solved positions. Run it in the test folder and
the spectator page shows the history. Exit code: 0 stored, 2 it could not run.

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
| `--events` | `events.json` beside `--cache` | file that keeps the messages |
| `--allow-control` | off | let the page start, stop, continue and delete runs and reorder the queue (with a token from other devices) |
| `--autostart` | off | with `--queue`: start the tests of the queue by themselves, see [Starting in this order](#starting-in-this-order) |
| `--autostart-interval` | 30 | seconds between two looks of `--autostart` |
| `--open` | off | open the page in the browser of this computer |
| `--keep-token` | off | with `--allow-control`: the same token again after a restart |
| `--link` | | only show the links with the token of the server running on `--port` |
| `--bot-log` | `<root>/lichess/lichess-bot/lichess_bot_auto_logs/lichess-bot.log` | log of lichess-bot |
| `--bot-pgn` | `<root>/lichess/games.pgn` | finished games of the bot |
| `--ogs` | `[ogs] games`, else `<root>/ogs/games` | folder with the games of SiGo on OGS |

The page renews itself about every 3 seconds. It only reads files and starts no
engine (Ordo is the one program it runs), unless you give `--allow-control`. It answers private
networks only.

**Which matches are found:** folders up to four levels below `--root` that hold `games.pgn` +
`output.txt` (`sprt.py`) or `match.pgn` + `match.log` (your own fastchess script). Folders named
`build`, `src`, `external`, `docs`, `tests`, `tools`, `web`, `website`, `lichess`, `syzygy`,
`vibe-logs`, and hidden folders are skipped. Runs with `fehlstart` (false start) in their name are
left out of lists and figures; runs with `spsa` in their name are treated as tuning, not as tests.

For live boards of your own script add
`-log file=<folder>/live.log level=trace engine=true realtime=true` to fastchess.

### Log

The page **Log** (last in the menu) is the log of the test folder: time, event, device, test and comment. It notes tests that are created, started, stopped, reset, moved, deleted or finished (with the result), crashes, hangs, illegal moves and time forfeits, the automatic start being switched on or off, devices that use the token for the first time and new BenchLab versions. Choose a kind or search; 25 entries show at a time. A test that has games is a link to it. Click a result or a problem to unfold the figures of the test and, for trouble, the lines about it. BenchLab keeps the last 5,000 entries in `journal.ndjson` beside `events.json`. The logs in the folders of the runs stay as they are.

### Messages, opening balance, move times

**Tests:** the buttons "All", "Running", "Waiting" and "Finished" choose what the list shows, and the switch "Show finished tests" leaves finished tests out of "All". "Charts" on a test opens its curves: LLR and Elo over the games with their range, or the parameter curves of an optimization. Estimated times more than a day ahead name only the part of the day.

**Messages:** when a test, a parameter tuning or a Bayesian optimization ends, or a running test reports time forfeits, crashes,
hangs or illegal moves, this appears at the top of the page and, on macOS, as a notification. For this
the server looks once a minute, also when nobody has the page open.

**Opening balance** (Results): which start positions turn out almost only drawn or one-sided over all
stored games, with small boards. A position counts from 8 games, and even then it may be chance. With
`[paths] evaluation_engine` (a UCI engine) each shown position gets that engine's evaluation at depth 18,
computed once, with one thread and low priority; the figures are renewed at most every
10 minutes. The names are approximate: the nearest position of `[paths] opening_names`, without the file
only the pawn structure.

**Move times:** when replaying a game, a chart shows the time per move, White upwards, Black downwards.

**All measurements** (Results): every finished match of at least 100 games with its Elo and 95 % range,
rejected changes too, and apart from them the strength against engines of known rating (`[reference]`).
The matches start from different versions, so their figures do not add up.

**Openings** (Results): how the engine scores per opening in games against other engines, the bot's
games included. Each game counts once. Matches of two own versions say nothing about this and are
left out.

**Results on Lichess** (Results, with a bot, in one section with the losses): score by colour, time class, opponent rating, score on
leaving the book and number of book moves. The saved games do not say which book was loaded.

**Thrown advantages on Lichess** (Results, with a bot): the games in which the bot's own score reached
+1.5 pawns, split into won, drawn and lost. For those not won: phase and time left at the last move with
such a score, the openings and a list that opens each game.

**Losses on Lichess** (Results, with a bot): where the bot's lost games turned. The turning move is the
last own move before the bot's own score stayed at −1.5 pawns or below; it need not be the mistake.
Counted by phase and by time left, with the openings and a list that opens each game. The positions
before the turning moves can be downloaded as EPD (`sm` is the move played, not a solution). It needs
`[bot] account` and the games lichess-bot saves (`[bot] pgn`). On the command line:
`python3 watch/losses.py games.pgn --account mybot --epd losses.epd`.

**Analysing the lost games again.** The bot's score only shows what it saw during the game. BenchLab
can have a UCI engine compute each lost game from the last move back to the first, without clearing its
hash table in between, so that it already knows the end when it reaches the move that decided it:

    python3 ~/benchlab/watch/losses.py games.pgn --account mybot --analyse engine --movetime 500

The page then has a column “Analysed again” with the turning move found this way and, where it differs,
the better move. The figures are kept beside the games (`games.pgn.analysis.json`); a later call only
computes the new losses. Each position gets `--movetime` milliseconds (500), one thread and 128 MB of
hash; `--concurrency` (1) games run at the same time. With `--qapla PROGRAM`
[qapla-engine-tester](https://github.com/Mangar2/qapla-engine-tester) 0.7.0 or later does the analysis
instead. The analysis uses the processor: do not run it during a test.

### Language

The page is in English or German. It takes, in this order: `?lang=en` or `?lang=de` in the address,
the choice made in the language menu at the top right (`DE ▾` or `EN ▾`; the browser remembers it), `[project] language` in
`benchlab.ini`, and otherwise the language of the browser (German for a German browser, else
English). Titles, texts and names that you wrote yourself are not translated. Times are shown in the
time zone of the device you look from. `api/state`, `api/run`, `api/game` and `api/archive` take
`?lang=en` or `?lang=de`, English without it.

For any other language use the translation of your browser (Safari, Chrome, Edge and Firefox offer
one). Open the page in English and let the browser translate it. Names, moves and program output are
marked so that they stay as they are; a name inside a full sentence may still be translated. Online
translation services of the browser receive the text of the page.

### Layout of the page

The bar at the top holds the menu (on a phone it stands at the bottom); the address keeps the chosen
view (`#now`, `#queue`, `#results`, `#games`, `#log`). "Tournaments" opens the tournament page. Warnings and
notes stand above every view.

| View | Heading | Content |
| :-- | :-- | :-- |
| Now | Running now | the running matches, each as a card with the latest expected end |
| Now | Current game on Lichess | current or last game of your bot: board, clocks, score, depth, nodes, expected line, score curve. Open while a game runs, else folded. Hidden without bot files |
| Now | Next, Finished last, Strength, Lichess or OGS, Messages | beside the running test, short: the next three planned tests, the last three results, your engine's Elo, what the bot is doing, the messages |
| Now | Current game on OGS | running or latest game of SiGo on OGS, from the folder of its games (`[ogs] games` in `benchlab.ini`, default `ogs/games`): Go board, players, clocks, last search, win chance. Finished games are under "Games" (source "OGS"), wins and losses under "Results". Hidden without games |
| Tests | All tests at a glance | one line per stored match, running ones first: LLR or Elo (green accepted, red rejected, yellow running), name, date, code comparison, time control, games, wins/losses/draws and pairs; the name opens the match; Go matches are listed the same way, a finished one opens its games. Narrow the list with All, Running, Accepted, Rejected or Open, or search it by title, folder, commit or date; 10 tests show at a time; with the "Per page" list you choose 5, 10, 25, 50, 100 or All, the page count follows, and the browser keeps the choice |
| Now | The test computer | load and cores in the heading; below, memory and the CPU time of test games, bot, page and everything else |
| Tests | Queue | planned, running and finished tests with times; a click on an entry at the top leads to its details, grouped into Running, Planned and Finished, each of which can be closed. A running test with a known number of games has its own progress bar with the percentage, a Bayesian optimization included |
| Results | Finished tests | tests that ended in the last 3 days, one line each with verdict and Elo; click for the card |
| Results | Progress of … | all stored SPRT tests, one bar each: it starts at the sum of the accepted changes before it; rejected tests are marked and not counted, the total stands below; rating list |
| Results | Versions, Test positions | measured versions and test suites, if there are any |
| Results | Archive | every match below the folder; press "Load archive", then a name to open it |
| Results | Opponents, Engine | tabs beside "Strength", "Lichess" and "Openings": Elo against each other engine, with the engine cards sorted by name, strongest, weakest or newest first. A card shows the Elo of the latest match (green or orange only outside its range of error), the change since the latest one with the same settings, wins, draws and losses, and one line per match that opens the test; the table "All results" below follows the same order, the matches against one opponent together, newest first (with newest first purely by date); time losses, crashes, speed and depth per test; a colour stands for the same conditions, and only those compare; a table above the charts names them per colour |
| Games | All games of this test | button "Load games": every game of the chosen chess test, filtered by side, result and ending; a click on its number replays it. The result is marked from the chosen engine's side (green won, orange lost, grey drawn), the bar under "Moves" compares the game lengths |
| Games | Replay a game | replay a finished game; arrow keys or the four buttons; PGN download |

The dashboard shows the test computer on its Overview tab too, and the curves of a parameter tuning on
its SPSA tab.

In the blocks of the dashboard and of "Now" the names of tests are links: a waiting test opens its
entry in the queue, a finished one its figures; the heading of the next tests opens the queue.

On a wide screen "Next", "Finished last" and "Messages" on "Now" are as long as the space beside the running
test and the test computer allows.

**A test card** shows games, wins, draws and losses of the new version, Elo and nElo with their
95 % range, the LLR bar between "rejected" and "accepted", a forecast, and
a red warning for time forfeits, crashes, hangs or illegal moves. The chart "LLR on its way to a
bound" shows both bounds with their values: green above zero, orange below, the latest value at the
last point and in the heading how far the way to a bound is. "Striking games" lists games
worth a look (a clear advantage that was not won, or a jump of the score); click to replay at that
move. "More figures" adds games per minute, expected end, LOS, draw ratio, game pairs, Elo and LLR
curves, depth and speed per version, test conditions, the compare link, results by colour and
opening, how games ended and game length.

**Rating list:** computed at most every 10 minutes and not during a speed measurement. The oldest
program is set to 0. A program that only won or only lost against the rest has no rating and is
left out. Only programs connected through common opponents appear; runs without
`run.json` whose players are just called `new` and `base` are left out. Different time controls
make it a rough comparison.

**"No connection to the test computer"** means the browser cannot reach the server.

**"As of … The test computer is reading the games again."** After a restart the server first reads all games,
which can take a while on a busy computer. Until then the page shows what it showed last (needs `--cache`).
What it has read is kept beside the cache (`games/`, `openings.json`); you may delete both at any time.

**Lichess bot:** works with the debug log of
[lichess-bot](https://github.com/lichess-bot-devs/lichess-bot). Set `[bot] account` to the bot's
user name so that the page knows its side.

## Win rates of Go games

A Go match records moves and times, but no evaluation. Name a GTP engine that knows `lz-analyze` (SiGo, Leela Zero or KataGo, which then has to report the win rate of the side to move) in `benchlab.ini`:

```ini
[go]
analyze = /path/to/sigo
seconds = 0.3
```

The page then goes through every finished Go game by itself, newest match first, a game you look at before the others, and keeps the results in the folder `goeval` beside `--cache`. It waits while a test or a speed measurement runs. The replay shows the win rate as a curve (Black above) and per move. It is the judgement of this engine afterwards, not what the players saw during the game. A game of 80 moves takes about 25 seconds at 0.3 seconds per move.

## Chess or Go

If there is something of both games, the header of every page has a switch "Chess | Go" before the language
menu. All pages then show only the chosen game: tests, queue, results, boards and dashboard. The browser keeps
the choice. With one game only there is no switch. While a test of the other game runs, the queue says so
and offers to switch.

## Tournament page

The switch "Chess | Go" of the header chooses the game, see [Chess or Go](#chess-or-go).

A tournament is a match with three or more engines: a **round robin** (everyone plays everyone), a
**gauntlet** (your engine plays each of the others, they do not meet), a **knockout** (matches in rounds,
the loser is out) or a **Swiss system** (a fixed number of rounds, engines with equal points meet).

### Setting up a tournament

1. You need [fastchess](INSTALL.md) and at least three engines as programs that speak UCI.
2. Go to your test folder and name the engines. The first one is yours (the engine under test):

```sh
cd ~/enginetests
python3 ~/benchlab/sprt/sprt.py tournament /path/to/your-engine /path/to/engine-b /path/to/engine-c
```

3. Start the spectator page if it is not running (after an update of BenchLab restart it):
   `python3 ~/benchlab/watch/server.py --root ~/enginetests`
4. Open `http://<computer>:8765/tournament` (button "Tournaments" on the spectator page).

That plays a **round robin** with 100 games per pairing at `6+0.06` (6 seconds per game plus 0.06
per move). A program on the `PATH` can be given by its name alone. Only what you want different has
to be added:

| Option of `tournament` | Default | Meaning |
| :-- | :-- | :-- |
| `--games N` | 100 per pairing | number of all games; every pairing gets the same share, each opening with both colours |
| `--tc TC` | `6+0.06` | seconds per game + increment per move |
| `--gauntlet` | off | your engine plays each of the others, they do not meet |
| `--knockout` | off | knockout of 3 to 64 engines; `--games` is then the number per match (even, 4) |
| `--swiss ROUNDS` | off | Swiss system over 1 to (engines − 1) rounds; `--games` is then the number per pairing (2) |
| `--set "ENGINE:KEY=VALUE,..."` | | own `threads`, `hash`, `tc`, `nodes`, `depth` or `book` of one engine |
| `--openings FILE.bin` | | take the start positions from a Polyglot book |
| `--book-depth N` | 16 | half moves taken from the book |
| `--seed N` | random | of the draw from the book, to repeat the positions |
| `--title TEXT` | | name shown on the page |
| `--name NAME` | `tournament` | name of the run folder |
| `--concurrency N` | fast cores | games at the same time; do not run it beside another test |

For example `tournament a b c --games 60 --tc 10+0.1 --title "Cup"`. With 3 engines there are 3
pairings, with 4 engines 6, with 5 engines 10, so the default is 300, 600 and 1000 games. The other
match options of `start` (`--option`, `--openings`, `--tb`, `--dry-run`, ...) work too.

`sprt.py status` shows the standings in the terminal, `sprt.py stop` and `resume` stop and continue
the tournament. `sprt.py start --new … --opponent … --opponent … --round-robin --games N` is the
same match written out in full.

### Knockout and Swiss system

```sh
python3 ~/benchlab/sprt/sprt.py tournament your-engine b c d e --knockout --games 4 --tc 10+0.1
python3 ~/benchlab/sprt/sprt.py tournament your-engine b c d e f --swiss 3
```

BenchLab seeds, draws and scores; fastchess plays each game. Everything goes into one run folder with
one `games.pgn` (PGN tag `Round` is `round.match.game`). `status` shows the rounds and exits with 0 once
the tournament is over; `stop` and `resume` do not play a finished game again. `--concurrency` is the
number of games at the same time.

**Seeding:** engines with a rating in `[reference]` of benchlab.ini come first, by rating; the others
follow in the order you name them.

**Knockout:** 1 meets the last seed, 1 and 2 can only meet in the final; if the number of engines is not
a power of two, the best seeds have a bye in the first round. All games of a match are played, each
opening with both colours. On a tie two more games with a new opening follow, at most three times;
then the higher seed advances. There is no match for third place.

**Swiss system:** round 1 pairs the upper half of the seeding with the lower half, later rounds pair
engines with equal points. Nobody meets twice; if no such round exists, the tournament ends early. With
an odd number the lowest placed engine without a bye so far sits out and gets the points of a won
pairing. Order: points, Buchholz (sum of the opponents' points), Sonneborn-Berger, wins, name. With one
game per pairing the engine that had White less often gets White.

### Settings per engine

In every kind of tournament an engine can have its own settings; what is not set comes from the
tournament. Name the engine as on the command line, by its file name or by its UCI name:

```sh
python3 ~/benchlab/sprt/sprt.py tournament a b c --set "b:threads=2,hash=128" --set "c:tc=5+0.05"
```

`book=FILE` gives an engine its own opening book; it needs the UCI options `OwnBook` and `BookFile`
(or `MainBookFile`, as SiCE has it). Settings that differ are shown behind the name, for example
`SiCE [hash=128]`, and the rating list counts such an engine separately. If your engine under test has
its own time control or node or depth limit, the tournament does not count for the current Elo. A
tournament with settings that need more cores than the computer has prints a warning.

### Openings from a Polyglot book

`--openings book.bin` draws the start positions from a Polyglot book: from the start position each move
by its weight, up to `--book-depth` half moves (16) or until the book ends. The positions differ as long
as the book allows, otherwise they repeat and `start` says so. The seed is kept with the run, so
`resume` and tie-breaks use the same positions, and `--seed` repeats them. This is for tournaments only;
`start` takes EPD and PGN.

### The form "New tournament"

With `--allow-control` the tournament page has a form for all four kinds. A browser on the test computer
can use it at once, another device needs the token (see [The token](#the-token)); without it the page says how to
pair the device. It offers

- as engines the executable files in `engines/chess/` or directly in `engines/` of the test folder
  (`[paths] engines` changes the folder `engines/`); you tap them in the order you want, the first one is the engine under test;
- as openings the built-in ones and the `.bin` books in `books/`;
- time control, games at the same time, threads, hash and settings per engine;
- the rules that end a game early (resign, draw), and Syzygy tables if `[paths] tablebases` is set.

"Start now" is refused while something else tests or measures. "Add to the queue" prepares the run; it
waits under "Tests" like every prepared run. If the computer is busy at that moment, the time control is
not scaled to its speed. The page accepts no other paths and uploads nothing.

With engines in `engines/go/` the form has a switch Schach | Go (where the header has the switch "Chess | Go", that one chooses the game of the form). For Go it offers board, komi, time
control, openings (`.sgf` and `.txt` files in `books/`) and an own time control per engine; see
[Go tournaments](#go-tournaments).

### What the page shows

The progress, the games being played, the standings (points, wins, draws, losses, score and
Sonneborn-Berger) and the crosstable: per pairing the points and games, and the latest 12 results. Pointing at a cell
shows the points with White and with Black. Below, a chess tournament lists its latest 40 finished
games; a click replays one on the spectator page. A round robin is ordered by points, then
Sonneborn-Berger, wins and name. In a gauntlet the engine under test comes first and the others
follow by their score. The "?" behind SB in the table head (on a phone below the table) explains
Sonneborn-Berger.

A **knockout** shows the bracket instead of standings and crosstable: one column per round (on a phone
one below the other), per match both engines, their points and the single results; who advanced is
bold, the running match is framed. A **Swiss tournament** shows the standings with Buchholz and
Sonneborn-Berger and below them the pairings, one button per round. Both list all finished games with
replay and offer the PGN of all games. The figures on a test card and on the dashboard stay those of `--new` against
the others.

## Go matches (SiGo)

BenchLab does not play Go, it shows what `sigo-match`, the match program of
[SiGo](https://github.com/silitho/SiGo), writes while it plays. Give each match a folder below your
test folder and name the event file `events.ndjson`:

```sh
cd ~/enginetests
mkdir -p runs/go-change
/path/to/sigo-match --new "/path/to/sigo-new" --base "/path/to/sigo-old" \
    --state runs/go-change/state.txt --events runs/go-change/events.ndjson
```

The folder name is the title; a file `run.json` with `{"title": "..."}` next to it gives another one.

- **Spectator page:** board size, komi, rules, games, and for two engines wins, losses, Elo, LOS,
  LLR with its course and the verdict of the SPRT, points by colour, the average lead in Go points and
  the games being played on their boards: move number, last move (ring), who is to move and the
  stones captured.
- **Tournament page:** matches of three or more engines, with standings and crosstable.

The lead in points counts only games scored to the end, not resignations, time forfeits or failures.
With `sigo-match` 0.6.1 or newer the pages also show the games planned, the time control, the SPRT
bounds and a gauntlet. If the test folder holds Go matches only, the pages leave out what is for chess:
the archive, and on the dashboard the Elo, speed and chart cards. The dashboard view "Games" lists the finished
Go games of every match; a number opens the replay. The queue view,
"Next" and the queue card are shown when a Go match is waiting. In the view "Games" the finished games of a Go match are replayed on a Go board, move by move, with
captured stones and the time per move, also as a curve (Black upwards). The win rate curve needs [an engine that evaluates](#win-rates-of-go-games). The tournament page offers the games of a tournament as SGF, for runs started by BenchLab; others write them with `sigo-match --sgf`. Go matches are [in the queue](#go-matches-in-the-queue), but not in the
archive or the messages.

Long lists on the spectator page, the dashboard and the tournament page show one page at a time. The numbers
under "Per page" below the list set the number of lines; the browser keeps the choice.

The spectator page shows for Go the same views as for chess where there are figures, including progress,
opponents, engine health and all games of a match; tables, cards and figures look the same on all pages.

The dashboard shows one game at a time and never adds the figures of Go to those of chess. The switch "Chess | Go" of the header chooses the game (see [Chess or Go](#chess-or-go)). For Go:

- **Overview:** the running match, the matches of the last 7 days, the sum of the accepted changes, gains
  and setbacks and the test computer.
- **SPRT:** every running or recent match with bounds: LLR and its course, games, wins and losses, Elo,
  LOS and the game pairs.
- **Engine:** like chess, one bar per match for time per move, longest move and game length of the first
  engine ("neu"), a table of the matches and one colour per board size and time control; time losses and
  failures over all engines. With a `sigo-match` that records the search (SiGo 0.12.1 or newer) also
  simulations per second and visits per move; the replay then shows the win rate from the engines' own
  search. Simulations are worked out from the visits, which with a reused search tree is a little too high.
- **Opponents:** the results of the matches between engines named with `--engine`. Tests with `--new`
  and `--base` are under SPRT. Each pairing has a tile with its latest Elo and the course over its
  matches, above the table.
- **Ratings:** the Ordo list over the finished games of engines with their own names; "neu" and "alt" do
  not count, because they do not say which program played.

- **SPSA** and **Bayes:** the tunings of [`gotune.py`](#tuning-the-go-engine-of-sigo).

### Go tournaments

The same four kinds of tournament exist for Go. A Go engine is a program that speaks GTP, or a start
script for one; `sigo-match` plays the games (`[paths] sigo_match` in `benchlab.ini`, else from the PATH).
Put the engines into `engines/go/`, for example a file `engines/go/sigo`:

```sh
#!/bin/sh
exec /path/to/sigo --playouts 2000
```

Make it executable (`chmod +x`). The path must not contain spaces. Start a tournament with the form
"New tournament" (switch Schach | Go) or on the command line:

```sh
python3 ~/benchlab/sprt/gomatch.py tournament engines/go/a engines/go/b engines/go/c --knockout
```

| Option of `gomatch.py tournament` | Default | Meaning |
| :-- | :-- | :-- |
| `--gauntlet`, `--knockout`, `--swiss ROUNDS` | round robin | kind of tournament |
| `--games` | 2, knockout 4 | games per pairing or match, even: every opening with both colours |
| `--size` | 9 | board: 9, 13 or 19 |
| `--rules` | chinese | `chinese`, `japanese`, `korean`, `aga`, `new-zealand` or `tromp-taylor` |
| `--komi` | by rules: 7.5, japanese and korean 6.5, new-zealand 7 | komi |
| `--time` | `st=1` | `st=S` per move, `MAIN+INCREMENT`, `MAIN,PERIOD,STONES` or `byoyomi:MAIN,PERIOD,N`, whole seconds |
| `--set ENGINE:tc=TIME` | | own time control of one engine |
| `--openings`, `--opening-plies` | random | text file, SGF file or folder of SGF files |
| `--concurrency` | half the cores | games at the same time |
| `--sigo-match` | `benchlab.ini`, PATH | the program that plays |
| `--config`, `--name`, `--title`, `--text`, `--runs` | | as for the other commands |
| `--dry-run` | | prepare only; the run waits in the queue |

`gomatch.py resume` and `gomatch.py stop` with the run folder continue and stop it; a finished game is
not played again. The rules are Chinese unless `--rules` or the form chooses others; `sigo-match` counts by
them. GTP does not pass them on, so every engine sets its rules in its own start script, which gets them in
the variable `BENCHLAB_GO_RULES`, for example for GNU Go:

```sh
#!/bin/sh
case "$BENCHLAB_GO_RULES" in japanese|korean) r=--japanese-rules ;; *) r=--chinese-rules ;; esac
exec gnugo --mode gtp $r
```

Resigning is up to the engine. The tournament page shows progress, standings, crosstable,
bracket or rounds, the games with replay, and offers them as SGF.

## Dashboards

Every page names the version of BenchLab at the top. `http://<computer>:8765/dashboard` (button "Dashboard" on the spectator page) shows the same data
as charts:

- **Overview:** the current Elo of your engine (see below), the running test, strength over the versions (from `history.py series`, otherwise the
  sum of the accepted SPRT tests, which is an upper limit) with the 95 % range as a band and releases as large
  rings (a switch shows the step of each version instead), the search for a regression (see Versions), tests of the last 7 days, speed, gains and
  setbacks, what comes next and the test computer. On a wide screen the list of gains and setbacks stands on the
  right and shows as many tests as fit beside the rest, otherwise the last 8 below the graph.
- **Every chart:** pointing at it, tapping it or the arrow keys show the nearest value with its range and games.
  Where one test stands behind it, a click (or "Open the test" in the tooltip) leads there.
- **SPRT:** LLR curve with both bounds, games, Elo and a rough guess when a bound will be reached; game
  pairs (pentanomial), LOS, nElo; time, depth and nodes by move number.
- **SPSA:** how far every parameter moved, in step sizes (`c_end` of the state file in the same folder),
  buttons that copy the values or an SPRT command, one curve per parameter.
- **Engine:** nodes per second, depth, time forfeits, crashes, hangs and illegal moves per test. Also time per
  move, game length, White's wins, draws and the games adjudicated early; for Go the same with Black's wins
  and resigned games.
- **Opponents:** results and Elo against other engines (`sprt.py start --opponent`) over the versions;
  "Sort by" chooses the order of the cards, as under Results → Opponents.
- **Games:** all games of a test, filtered by side, result and ending; the number opens the replay.
  With several engines also a crosstable and the score over time.
- **Ratings:** the Ordo list with error bars, White's score, draw ratio and CFS (chance that a rank is
  really ahead of the next one).
- **Bayes:** for state files of `bayes.py` whose name contains `bayes`: estimated strength along each
  parameter, its importance and the course of the search. The "?" behind the heading explains the
  method. To explain your values, put a file beside the state file, `bayes_x.help.json` for
  `bayes_x.json`: `{"MyValue": {"en": "What it does.", "de": "Was er tut."}}`. A text under `""` goes
  to the heading.
- The "?" behind the heading of every test under SPRT and SPSA explains the method; under SPRT also LLR and
  Elo have one.
- Runs are started, paused and deleted on the Queue view of the spectator page, not on the dashboard.

### Current Elo

In Go the engine under test is the first program of a match (at least 40 games; "neu" against "alt"
does not count). With the opponent's rating in `[reference]` the value is the Elo, otherwise the Elo
difference to that opponent.

The overview of the dashboard and of the spectator page name the strength of your engine: the version,
the Elo with its 95 % range and the date of the match; the dashboard also the opponents, games and time
control. It comes from the newest finished match with at least 40 games against engines whose rating
BenchLab knows. A match in which your engine was held back on purpose (`UCI_LimitStrength=true`,
`NpsLimit`, `EvalBlur`, a lowered `Skill Level`) does not count.
BenchLab learns the ratings like this:

- `sprt.py start --levels 2800,3000 …` knows the ratings from the levels, or
- you name them in benchlab.ini, with the name the engine reports:

      [reference]
      Stockfish 19 = 3000

  Do this only if that engine really plays at that rating in your matches, for example when you have
  limited it with `UCI_Elo`. Opponents without a rating do not count.

`UCI_Elo` and published ratings were measured under other conditions (time control, computer), so
read the value as a rough guide, not as a place on a rating list.

The replay on the spectator page shows the scores of both programs as two lines, marks where they
differ by more than 1.5 pawns, and a click on the curve jumps to the move.

## The token

With `--allow-control`, a browser on the test computer itself can stop, continue and reorder without anything else. Every other device needs a token. You do not have to type it:

1. Start the server. It prints two links that carry the token, one for this computer and one for the
   home network:

       python3 watch/server.py --root <test folder> --queue queue.json --allow-control

2. Open one of them. The browser remembers the token; it disappears from the address.
3. Lost the link? Show it again, on the test computer and as the same user:

       python3 watch/server.py --link                  # with --port <n> if you use another port

Every start makes a new token, so old links stop working. With `--keep-token` the token stays the
same over restarts. `BENCHLAB_TOKEN=<your own>` sets it yourself. The server keeps the current token
in `~/.config/benchlab/link-<port>.json` (another folder: `BENCHLAB_STATE`), readable by you only.
Whoever has the link can stop your tests: do not pass it on. The page runs without encryption, so use
it in a network you trust only. To replace a kept token, delete that file and restart the server.

### Pair a phone or tablet

Open the page in a browser on the test computer itself and press **Pair a device** on the Queue view. A QR code with the link in the home network and the token appears; scan it with the camera of the iPad or phone and open the page. That device then has the buttons, and keeps them with `--keep-token`; on a device that is not paired they do not show. The test computer itself needs no pairing. There is no field to type the token into; a computer without a camera opens the link that `server.py --link` shows. The button and the code are given to a browser on the test computer and to a device that has the token already, so a paired iPad can pair the next phone. Whoever is paired can therefore pass the access on.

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

### Changing the order

With `server.py --queue <file> --allow-control` every waiting test on the Queue view has the buttons
"first", "up", "down" and "last". On another device than the test computer, pair it once (see "Pair a phone or tablet"). The new order is
written to the queue file; prepared runs that were not in it are added as `{"folder": "..."}`. A
missing queue file is created, a broken one is left as it is.

### Start, pause, stop and delete

With `--allow-control` a test in the queue that `sprt.py` or `gomatch.py` made has these buttons, each asks before it does anything:

| Button | Effect |
| :-- | :-- |
| Start, Continue | starts a prepared test, or goes on with a paused one. Refused while another test or a speed measurement runs |
| Pause | ends the program of the test; the games played stay |
| Stop | ends the test and resets it to the beginning. The automatic start leaves it alone until you press Start |
| Delete | ends the test and takes its folder and its queue entry away; asks twice, the second time you type DELETE |

Nothing is erased: the results of a stopped test and deleted folders are moved to `<root>/.geloescht/`, from where you can move them back or remove them for good. Tests that your own scripts run have no buttons.

### Starting in this order

The order also decides which test starts next once this runs beside the server:

    python3 watch/server.py --root <test folder> --queue queue.json --autostart

The server then runs `watch/queuerun.py` itself and ends it with itself. `--autostart-interval` (30) is
the number of seconds between two looks. Without the server, or apart from it, the same program can be
started by hand:

    nohup python3 watch/queuerun.py --root <test folder> --queue queue.json > queuerun.log &

Do not turn it on where a script of your own starts tests from the same list: a test could start twice.

| Option | Default | Meaning |
| :-- | :-- | :-- |
| `--root` | required | the test folder, as for `server.py` |
| `--queue` | required | the queue file |
| `--config` | `<root>/benchlab.ini` | settings file |
| `--interval` | 30 | seconds between two looks |
| `--once` | | look once, start at most one run and end |
| `--list` | | only say what would start next |

- It starts runs that are prepared with `sprt.py start --dry-run` and were never started, the highest
  in the queue first. Entries that are not prepared, have `not_before` or `done`, or are speed
  measurements are passed over. Stopped runs are not continued.
- It waits until the computer is free twice in a row: no fastchess or cutechess (also from your own
  scripts), no tuning, measurement, data generation or `sprt.py` at work, no confirmation run waiting.
  It never stops anything.
- If a run cannot be started, the automatic start is paused and the page shows why, so that a broken
  setup does not use up the whole queue.
- The switch beside "Automatic start" on the page, or `"paused": true` in the queue file, holds it.
  Ending `queuerun.py` ends it; running matches go on.
- Start it without `nice`: the matches inherit its priority.

### Go matches in the queue

A match of `sigo-match` waits in the queue after it has been prepared; nothing is started yet:

    python3 ~/benchlab/sprt/gomatch.py prepare --name change -- /path/to/sigo-match --new "/path/to/sigo-new" \
        --base "/path/to/sigo-old" --games 200

Leave out `--state` and `--events`: they are set when the run starts. `queuerun.py` and the dashboard's
start buttons then start it like a chess run, and a stopped match goes on where it was. By hand:
`gomatch.py resume runs/change_…` and `gomatch.py stop runs/change_…`.

| Option | Default | Meaning |
| :-- | :-- | :-- |
| `--name` | `go` | name of the run folder |
| `--title` | the name | shown on the pages |
| `--text` | | what is being tested |
| `--runs` | `runs` | folder of the runs |
| `--settle` (resume) | 2 | seconds to wait for an error at the start |

The duration is estimated from the number of games (`--games`, with an SPRT the most that can be
played; in a tournament from `--rounds`), the games at once and the time per move measured in earlier Go
matches, on the same board first. Without one, the time control (`--time`) gives an upper limit; with
neither it stays open until the first game is under way, or give `"plan": {"minutes": 90}` in the queue file.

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
| `--openings` | `sprt/openings.epd` | EPD file with start positions; each step picks them at random |
| `--no-adjudication` | off | play every game to its end |
| `--time-margin` | 50 | milliseconds a clock may run over before the game counts as lost on time |
| `--alpha`, `--gamma`, `--A-ratio` | 0.602, 0.101, 0.1 | SPSA constants; leave them unless you know why |

With an existing state file, `--params` and `--params-file` are ignored. Games are
adjudicated by the same resign and draw rules as in an SPRT match and end as a draw after 500
plies. A game lost on time, by a crash or by an illegal move counts as a loss and is reported after
the step and in the total at the end; many such games mean the result is not to be trusted. At the
end the values are printed as `setoption` lines. The page shows the curves if the output goes into a `.log`, `.txt` or `.out` file below the
test folder.

### Bayesian optimization of a few values

    bayes.py --engine PROGRAM --param PARAM [--param ...] [options]

For a few UCI options, best one to three and at most eight; for more use `spsa.py`. A `PARAM` is

| Form | Meaning |
| :-- | :-- |
| `name,min,max[,start]` | a whole number in this range |
| `name,min,max[,start],log` | a range searched by factors (`min` above 0): 16 to 64 counts as much as 64 to 256 |
| `name,a\|b\|c[,start]` | one of these choices, also for a check (`false\|true`) or combo option |

Without a start value the option's default is used. Put quotes around a choice, because the shell
reads `|` itself: `--param "Style,solid|wild"`.

Each iteration plays `--pairs` game pairs (16) of the engine with some values against the same engine
with the start values. A Gaussian process estimates the score over the whole range and picks the next
values where it could be highest. The two games of a pair start from the same opening with colours
swapped, and the uncertainty of an iteration is taken from the pairs, not from single games. Other
options: `--iterations` (40), `--tc` (`5+0.05`), `--concurrency` (cores minus one), `--hash` (16),
`--openings` (EPD file), `--state` (`bayes_state.json`, continues a run, also one of an older
version), `--seed` (1). It needs `python-chess`. The percentage is the estimated score against the
start values with its uncertainty; with few games it is large. With many settings more iterations
are needed. Confirm the result with an SPRT.

### Tuning the Go engine of SiGo

    gotune.py spsa|bayes --engine "/path/to/sigo ..." --param ... [options] [-- options of sigo-match]

`spsa/gotune.py` sets the values with `sigo --set NAME=VALUE` and lets `sigo-match` play the games, so
neither SiGo nor `python-chess` is needed beyond the two programs. Their paths must not contain spaces.

    python3 spsa/gotune.py spsa --match /path/to/sigo-match --engine "/path/to/sigo --playouts 500" \
        --param c_puct,0.3,0.05,1.5,0.05 --param widen_initial,5,1,20,1 --iterations 500 > go-spsa.log
    python3 spsa/gotune.py bayes --match /path/to/sigo-match --engine "/path/to/sigo --playouts 500" \
        --param c_puct,0.05,1.5,0.3 --iterations 40

For `spsa` a `--param` is `name,value,min,max,c_end[,r_end]` (`r_end` 0.002), for `bayes` (at most eight
settings) `name,min,max,start[,log]`. `expand_visits`, `max_nodes`, `widen_initial`, `threads`, `batch` and `cache`
stay whole numbers, all others are fractions; settings that are on or off cannot be tuned.

| Option | Default | Meaning |
| :-- | :-- | :-- |
| `--match` | `sigo-match` | the program that plays |
| `--engine` | required | command of `sigo` without the tuned settings |
| `--iterations` | 500 (spsa), 40 (bayes) | number of steps |
| `--pairs` | 4 (spsa), 16 (bayes) | game pairs per step |
| `--concurrency` | half the cores | games at the same time |
| `--size`, `--komi` | 9, as `sigo-match` | board and komi |
| `--time` | | time control of `sigo-match`: `main,period,stones` |
| `--state` | `gotune_spsa.json`, `bayes_go.json` | progress; the same command continues |

Put the output of `spsa` into a `.log` file and the state file of `bayes` (with `bayes` in its name) into the
test folder: the dashboard shows both for Go. While it runs, `queuerun.py` starts nothing else; it
does not appear as a queue entry. Confirm the values with an SPRT of `sigo-match`.

### Positions for tuning an evaluation

    positions.py GAMES.pgn [...] --out train.epd

Takes quiet positions from played games: not in check, the next move neither captures nor promotes,
no book moves, no mate scores. Each is written once as `<position> c9 "1-0";`, with `--format bracket`
as `<position> [1.0]`. `--per-game` (10) limits the positions of one game, `--skip` (8) leaves out the
first plies, `--max-score` (10) leaves out clearly decided positions, `--seed` (1) fixes the choice.
Games lost on time, by a crash or an illegal move are not used. Exit code: 0 written, 2 nothing to
write.

### Training positions from self-play

    datagen.py --engine PROGRAM --out train.epd --games 10000 [--nodes 5000]

The engine plays itself with a fixed number of nodes per move. Every game starts with
`--random-plies` (8) random half moves. Quiet positions are written as
`<position> c9 "1-0"; ce 35;` (result of the game, score in centipawns for the side to move);
`--max-score` (20 pawns) leaves out decided positions. `--concurrency`, `--hash` (16) and `--seed` (1)
as usual. Stop it at any time: the same command continues, the progress is in `train.epd.state`.

## Versions

    history.py series --repo DIR --build COMMAND --binary PATH REV REV [REV ...]
    history.py bisect --repo DIR --build COMMAND --binary PATH --good REV --bad REV

`--repo` is a git checkout of the engine. Every revision is built with the shell command `--build`
in a git worktree below `builds/` in the current folder; `--binary` is the built program relative to
it. Your checkout is not changed. Built programs are kept and used again.

**series** plays every revision against the one before it, `--games` games (400), and prints the Elo
differences and their sum. They are stored in `--file` (`versions.json`); run it in the test folder
and the spectator page and the dashboard show them. The sum of several measurements has a larger error than each
one: the band of the curve is that error. A revision with a tag like `v1.2` counts as a release.

**bisect** halves the commits between `--good` and `--bad` until it has found the first bad one. A
commit is good if it passes a non-regression SPRT against `--good` (at most `--max-games`, 20000).
With `--check COMMAND` your own shell command decides instead: `{engine}` is replaced by the
program, exit code 0 means good. Decided commits are remembered in `--state` (`bisect.json`). Run it in the test folder, and the dashboard shows how far the search is (`--state` must then be a
name like `bisect*.json`).

Both take `--tc` (`10+0.1`), `--concurrency` (half the cores), `--openings` and `--fastchess`. The
settings come from `benchlab.ini` in the current folder. Exit code: 0 done, 2 it could not run or a
match gave no decision.

## AI assistants (MCP)

`mcp/benchlab_mcp.py` is a server for the Model Context Protocol. An AI assistant that speaks it (for
example Claude or Mistral Vibe) can ask which tests exist, how one stands, what all tests together say
and which games were played, and, if you allow it, start tests and manage the queue. The assistant starts the server itself; you only enter the command in
its settings, for example

```
claude mcp add benchlab -- python3 /path/to/benchlab/mcp/benchlab_mcp.py --root /path/to/testfolder
```

for Mistral Vibe (write `--arg=--root` with the equals sign, a separate `--root` is refused; checked with Vibe 3.2.9)

```
vibe mcp add benchlab --transport stdio --command python3 --arg=/path/to/benchlab/mcp/benchlab_mcp.py --arg=--root --arg=/path/to/testfolder
```

Vibe saves this in `~/.vibe/config.toml`; `/mcp benchlab` in a Vibe session lists the tools.

or, for programs that read a JSON file:

```
{"mcpServers": {"benchlab": {"command": "python3",
  "args": ["/path/to/benchlab/mcp/benchlab_mcp.py", "--root", "/path/to/testfolder"]}}}
```

Tools for reading:

- `current_tests`: everything that runs now (matches, Bayesian and SPSA optimizations, Go matches) and
  whether a speed measurement is running.
- `list_runs`, `run_status`: all matches up to four levels below the test folder, and the state of one.
- `games`, `game`: the finished games of a match or of the Lichess bot (run `lichess`), by result, by
  ending or only the conspicuous ones, and the moves of one with evaluations and clock comments. For Go
  matches the moves come with times, win rates (if the engine says them) and the final board.
- `lichess`: the current or last game of the Lichess bot, its latest games and the record.
- `run_log`: games lost on time, by a crash, a stall or an illegal move, warnings and errors of the output
  of a run or optimization, and its last lines.
- `report`: one test as a short text in Markdown, English or German, ready for a ticket.
- `machine_status`: load, memory, free disk space, what is testing or measuring, the busiest programs.
- `tuning_status`: the optimizations; with a name, progress and the best values so far. Only an SPRT
  confirms them.
- `tournament_options`: engines, books and defaults for `start_tournament`.
- `queue`: the tests of the queue file (needs `--queue`), with key, state and estimated times.
- `results`, `preview_sprt`: figures over all tests, and how long an SPRT would take. `results` with game
  `go` gives the Go matches: progress, health and opponents. Chess and Go are not mixed.

Go: `run_status` also gives the table of the engines, and `list_runs` covers folders that hold only the
`events.ndjson` of `sigo-match`. To queue a Go match, prepare it (`start_go_match` or `start_tournament`
with `prepare_only`) and add it with `queue_add`.

Tools that change something, offered only with `--allow-control`:

- `start_test`, `stop_test`, `resume_test`: SPRT or fixed match; stopping and resuming also works for
  tournaments and Go matches of the runs folder.
- `start_tuning`, `stop_tuning`: an SPSA or Bayesian optimization in `tuning/<name>` of the test folder
  (needs `python-chess`). It is refused while something else tests or measures on this computer, and only
  optimizations started this way are stopped.
- `start_tournament`: round robin, gauntlet, knockout or Swiss tournament of three or more engines of the
  engine folder, chess or Go. `start_go_match`: a Go match of two engines with `sigo-match`.
- `queue_add`, `queue_move`, `queue_hold`, `queue_pause`, `queue_remove` (also need `--queue`): add a
  prepared run or a planned test, move a waiting one, hold one or the whole automatic start, take an entry
  off the queue file. No run folder is deleted.

Options:

- `--root <folder>`: the test folder (default: the current one).
- `--config <file>`: settings file instead of `benchlab.ini` in the test folder.
- `--queue <file>`: the queue file of the test folder (as for `watch/server.py --queue`), for the queue
  tools. A relative name is meant from the test folder.
- `--allow-control`: also offer the tools that start, stop or change something. Without it the assistant
  only reads.
- `--engines <folder>`: programs in this folder may be tested too; may be repeated. Without it only
  programs inside the test folder can be started.

A match started this way runs the programs on your computer. Allow control only for an assistant you
would let run these programs.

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

### How many games at the same time

    parallel.py --engine PROGRAM [--max N] [--rounds N] [--loss PERCENT] [--command ARGS]

Runs `bench` of the engine once, then twice at the same time, up to `--max` times (the number of
cores), and shows the nodes per second of each process and the loss against a single one. It
recommends the largest number with a loss of at most `--loss` percent (10) as `--concurrency`.
`--rounds` (1) repeats every step, `--command` (`bench`) is the argument that starts the benchmark,
`--config` names a settings file. Keep the computer quiet meanwhile. Exit code: 0 measured, 2 the
engine prints no speed.

### Comparing the speed of two builds

    speed.py --new PROGRAM --base PROGRAM [--nodes 1000000] [--runs 8] [--threads 1] [--hash 64]

Both programs search the same four positions with a fixed number of nodes, in turns and never at the
same time. The answer is the difference in nodes per second with its 95 % range. It warns if other
programs use the processor.

### Comparing the search of two builds

    depth.py --new PROGRAM --base PROGRAM [--depth 10] [--positions FILE] [--hash 64] [--timeout 600]

`bench/depth.py` lets both programs search the same positions with `go depth N` on one thread, each
position after `ucinewgame`. It shows per position and in total the nodes, the time, the selective
depth and the best move of both, then the ratio of the nodes new to base and how many best moves
changed. `--positions` takes an EPD or FEN file instead of the six perft positions, `--timeout` is in
seconds per position, `--config` names a settings file. Fewer nodes for the same depth do not make an
engine stronger: only an SPRT tells that. Exit code: 0 compared, 2 it could not run.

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
| `[project] language` | empty | page | `de` or `en` for everyone who has not used the language menu; empty: language of the browser |
| `[project] notifications` | `yes` | page | messages also as macOS notifications; `no`: on the page only |
| `[project] repository_url` | empty | page | for "compare code" links, `<url>/compare/a...b` as on GitHub |
| `[project] ticket_pattern` | `(?<![a-z])[a-z]{2,5}-\d{2,5}` | page | ticket numbers in titles, case is ignored |
| `[engine] args` | empty | `sprt.py`, `check.py` | arguments both engines are started with |
| `[engine] process_pattern` | `(fastchess\|engine-(new\|base))$` | page | program names counted as test games in the CPU display |
| `[engine] measure_pattern` | `^\S+ (\S+ )*bench\b` | page | a command line that means a speed measurement is running |
| `[engine] reference_nps` | empty | `sprt.py` | nodes per second the time controls are meant for; scales them to this computer |
| `[paths] fastchess` | empty | `sprt.py`, `check.py` | fastchess program |
| `[paths] qapla` | empty | `check.py` | qapla-engine-tester program |
| `[paths] ordo` | empty | page | Ordo program |
| `[paths] evaluation_engine` | empty | page | UCI engine that rates the positions of the opening balance, for example Stockfish |
| `[paths] opening_names` | empty | page | named positions for the opening balance: a TSV file of `lichess-org/chess-openings`, or lines `{"ECO", "name", "moves"},` |
| `[paths] openings` | empty | `sprt.py` | EPD file instead of `sprt/openings.epd` |
| `[paths] engines` | `engines` | page | folder with the engines the form "New tournament" offers |
| `[paths] sigo_match` | empty | `gomatch.py`, page | the program that plays Go, else `sigo-match` from the PATH |
| `[paths] tablebases` | empty | page | folder with Syzygy tables for that form |
| `[paths] runs` | empty | `sprt.py` | folder for runs instead of `runs/` below the current folder |
| `[reference] <engine name>` | none | page | rating of an opponent, for the current Elo |
| `[bot] account` | empty | page | user name of the Lichess bot |
| `[go] analyze` | empty | page | GTP engine with `lz-analyze` for the win rates of finished Go games; empty: none |
| `[go] seconds` | `0.3` | page | thinking time per move for them |
| `[ogs] games` | empty | page | folder with the games of SiGo on OGS |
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
| using Windows | only through WSL2, untested: [Windows with WSL2](INSTALL.md#windows-with-wsl2-untested) |
| `spsa.py needs python-chess` | use the Python of the `venv` |

## Abbreviations

| Short | Meaning |
| :-- | :-- |
| AI | artificial intelligence |
| CI | continuous integration: automatic checks on every code change |
| CPU | the processor |
| GPL | GNU General Public License, the licence of BenchLab |
| HTTP | the protocol browsers use to load pages |
| INI | a simple text format for settings |
| IP | Internet Protocol; the IP address names a computer in the network |
| JSON | JavaScript Object Notation, a text format for data |
| LOS | likelihood of superiority: the probability that one version is the stronger one |
| MB | megabyte |
| MIT | a short, permissive software licence from the Massachusetts Institute of Technology |
| nElo | normalized Elo, see [SPRT explained](#sprt-explained) |
| PGN | Portable Game Notation, the file format for chess games |
| TSV | tab-separated values, a table as a text file |
| UCI | Universal Chess Interface, the protocol between an engine and the program that uses it |
| ZIP | a compressed archive file |
