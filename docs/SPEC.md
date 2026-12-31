# Requirements

Version 0.40.7. Tests in `tests/` are written against these statements and name them. Statements
marked *(no test)* describe behaviour that no test checks yet.

## Purpose and scope
Test tools for UCI chess engines on one computer: SPRT and fixed matches, a spectator page with
dashboards for the home network, SPSA and Bayesian tuning, speed measurements, a behaviour check of
the engine, test positions, version history, tuning positions and access for AI assistants. Not in scope: native Windows, access from the internet,
distributing games over several computers.

## General (GEN)
- GEN-1 Python 3.9 or newer; only the standard library, except `spsa.py` and `bayes.py` (`python-chess`). *(no test)*
- GEN-2 macOS and Linux. Checked on Linux and on macOS (Apple silicon). *(no test)*
- GEN-3 No tool depends on one particular engine or computer. *(no test)*

## Configuration (CFG)
- CFG-1 Every key of `benchlab.ini` is optional; without the file the defaults apply.
- CFG-2 An unknown section or key, an invalid pattern or a named file that does not exist is an error.
- CFG-3 Relative paths are relative to the folder of the file.

## SPRT matches (SPRT)
- SPRT-1 `start` creates its own run folder with copies of both programs.
- SPRT-2 `start` refuses a time control that is not `seconds+increment` or `st=seconds`, bounds that are not ordered,
  and missing files.
- SPRT-3 The engine arguments of the configuration are used for both engines.
- SPRT-4 Exit code of `status`: 0 passed, 1 failed, 2 not usable (crash, hang, illegal move),
  3 no decision.

- SPRT-5 A run continues after the terminal is closed; `stop` keeps its results, `resume` continues
  it, and `resume` starts a run prepared with `--dry-run`. *(no test)*
- SPRT-6 Each opening is played with both colours; adjudication can be switched off.
- SPRT-7 `start` runs `bench` for both programs and records the node counts; a program without them
  is accepted. It stops before creating a run folder if a number given with `--new-bench` or
  `--base-bench` does not match, and notes when both numbers are equal.
- SPRT-8 With `--games` a fixed number of games is played; `status` reports wins, draws, losses and
  Elo per opponent and exits with 0 once all games are played.
- SPRT-9 With `--opponent` other engines play instead of `--base` (several: gauntlet), started in
  their folder without the engine arguments of the configuration; `--games` is required.
- SPRT-16 With `--round-robin` everyone plays everyone: `--new` and two or more `--opponent`, with
  `--games` as the number of all games (equal for every pairing, each opening with both colours).
  `status` shows the standings and exits with 0 once all games are played.
- SPRT-17 `tournament ENGINE ENGINE ENGINE …` starts a round robin of three or more engines without
  further options: the first is the engine under test, 100 games per pairing, no `bench`.
  `--games` changes the number of all games, `--gauntlet` lets the first engine play each other one,
  and the match options of `start` apply. A program may be given by its name on the `PATH`.
- SPRT-10 `--nodes` or `--depth` limit each move (without `--tc` there is no clock), `--openings`
  takes EPD or PGN, `--tb` ends games by Syzygy tables.
- SPRT-11 With `--ltc` a passed SPRT is repeated at that time control in a new run folder.
- SPRT-18 `--new-tc` and `--base-tc` give one side its own time control; `st=SECONDS`, in any time
  control, is a fixed time per move (with 50 ms margin). `--ltc` excludes a time control per side.
- SPRT-19 `--resign MOVES,SCORE` and `--draw FROM,MOVES,SCORE` (score in centipawns, or `off`) set
  the rules that end a game early; without them 3,600 and 40,8,10. `adjudication [run|PGN]` applies
  such rules to games played to their end and reports how many they would have ended, how many of
  these with another result, and the moves saved (exit code 1 if any result differs, 0 if none,
  2 without a usable game). Games already ended early are left out.
- SPRT-12 `preview` gives chance to pass, expected games and hours per assumed difference.
- SPRT-13 Latency and the smallest time left per program are reported.
- SPRT-15 With `--chess960` the match is a Fischer Random match: variant and `UCI_Chess960` for every
  engine, openings from `sprt/chess960.epd` (960 different start positions) unless `--openings` is
  given. An engine without the option `UCI_Chess960` is refused. The board of BenchLab knows Chess960
  castling, written as king takes own rook; `check.py --chess960` compares perft in Chess960 positions.
- SPRT-14 With a reference speed (`[engine] reference_nps` or `--reference-nps`) `start` measures the
  nodes per second of the base program and multiplies base time and increment by reference / measured,
  also for `--ltc`; `status` names the factor. `nps` prints the speed. Without a reference, with
  `--no-scale`, and for `--nodes` or `--depth` nothing changes.

## Spectator page (PAGE)
- PAGE-1 The page shows the runs found below the test folder, with games and results.
- PAGE-2 The project name of the configuration appears on the page; it is escaped.
- PAGE-3 The server only reads (except DASH-13, DASH-14 and QUEUE-1 to 3, off by default); it answers
  requests from private networks only.
- PAGE-4 Without a bot log and bot games the bot section is hidden.
- PAGE-5 A queue entry finds its run by folder name or by ticket number.
- PAGE-7 The pages name a tab icon as SVG and ICO and a home screen icon as PNG, each with the version in its address; the server delivers them.
- PAGE-6 A running Bayesian optimization (`spsa/bayes.py`) is shown as running, with its games so far, and
  never as planned; stopped before its last game it is "stopped", after it "done".

## Tournament page (TOURN)
- TOURN-1 `/tournament` shows every match with three or more engines (round robin or gauntlet), a
  running one first; the address keeps a chosen tournament.
- TOURN-2 The standings give every participant's games, wins, draws, losses, points, score in percent
  and Sonneborn-Berger, also before its first game. A round robin is ordered by points, then
  Sonneborn-Berger, wins and name; in a gauntlet the engine under test comes first and the others
  follow by their score.
- TOURN-3 The crosstable shows for every pairing the points and the number of games they come from,
  the latest 12 single results (marked as such when there are more) and, on pointing at a cell, the
  points by colour; it follows the games while the tournament runs.
- TOURN-4 Games played and planned, whether it runs, the expected end and the games being played are
  shown.
- TOURN-5 The page takes everything from `/api/tournament`: players and results, with no figure that
  only chess has. *(no test)*
- TOURN-7 The tournament page shows the tournaments of one game at a time, chosen with the switch of the
  header (WATCH-45); without a named tournament the default is one of the game asked for (`game=`).
- TOURN-6 The figures of the engine under test (test card, dashboard) count its own games only, also
  in a round robin.

## Go matches (GO)
- GO-1 A folder of the test folder with an `events.ndjson` of `sigo-match` (`--events`, first line a
  `start` event) is a Go match. It is read only, only file growth is read, and it is never listed as a
  chess run that waits to be started. A chess run's event file is not taken for one.
- GO-2 It runs while a `sigo-match` process writes to that file and no `finished` event has come.
- GO-3 The spectator page shows running and recent Go matches: board size, komi, rules, games played,
  for two engines wins, losses, jigo, Elo with its 95 % range, LOS, LLR, its course and the SPRT
  verdict, and the games being played with their move number.
- GO-4 A game reported again (after resuming) counts once; a new match in the same file starts from
  zero.
- GO-5 A Go match of three or more engines is on the tournament page: points, games, wins, losses,
  score, points as Black and as White, the average lead in Go points over the games counted to the end
  (not resignations, time forfeits or failures) and the crosstable. No chess figures (no
  Sonneborn-Berger, no draws column unless there is a jigo). Order: score, then points.

- GO-6 From the `start` event of `sigo-match` 0.6.1: games planned (progress), time per engine, the
  SPRT with its LLR bounds (none shown if it is off), round robin or gauntlet with the seeds on top.
  A file without these fields is shown without them.
- GO-7 A game being played is shown on its board and follows it move by move: the opening (played in
  turns, Black first) and the moves, in GTP coordinates (no column "I", row 1 at the bottom), a pass
  leaving the board as it is. Stones without liberties are taken off, the other side's before the
  mover's own, and counted for the capturing side. The last move is marked.
  A file that does not name the size shows the move numbers only. *(the drawing checked by
  hand)*
- GO-8 A test folder with Go matches and nothing of chess (no run, bot, tuning, queue entry, test
  position or version) shows no chess-only parts: no archive, and no queue view or "Next" on
  the spectator page unless a Go match is waiting (GO-10); on the dashboard an overview of the running match, the
  matches of the last 7 days and the test computer. *(the hiding checked by hand)*
- GO-15 The dashboard view "Games" is always there; for Go it lists the finished games of every Go
  match (black, white, result), and a number opens its replay. *(page checked by hand)*
- GO-16 The dashboard view "Engine" shows for chess and for Go, apart: time per move, game length, the
  share of wins of the first mover (White in chess, Black in Go), draws, and games ended early (adjudicated
  in chess, resigned in Go); weighted by games, and per test or match. No lead in points.
- GO-9 The finished games of a Go match can be replayed in the view "Games": on a Go board, move by
  move from the empty board through the opening, with the captured stones, the last move and the time
  of each move; while no game has finished, an empty Go board of the size of the match. *(the drawing
  checked by hand)*
- GO-10 `gomatch.py prepare` sets up a run of `sigo-match` without starting it (`--state` and
  `--events` are refused, they are set at the start). It waits in the queue like a prepared chess run;
  `queuerun.py` and the control page start it, stop it and continue it from its state file, and nothing
  else is started while it plays. A program that ends at once with an error is reported. Its duration
  is estimated from the number of games, the games at once and the time per move measured in other Go
  matches (same board first), without any from `--time` as an upper limit, else it stays open. A running
  match uses its pace after 10 games.
- GO-11 The dashboard shows Go apart from chess, one game at a time, chosen with the switch of the header
  (WATCH-45); no sum, Elo or rating list joins the two. SPRT: per match with bounds LLR and its course, games, wins and losses, Elo and the
  game pairs. Engine: per match and engine the games, losses on time (`+T`), failures (`+F`), mean
  and longest time per move. Opponents: the pairings of engines from the `stats` events, without
  "neu" against "alt", which are SPRT tests; no Elo if every point went one way. Each pairing also has a
  tile with its latest Elo and the course over its matches, seen from the same engine. Ratings: with Ordo
  over the finished games of engines with their own names (not "neu" and "alt").
- GO-12 `spsa/gotune.py` tunes settings of `sigo` with `--set` by SPSA (`name,value,min,max,c_end[,r_end]`)
  or Bayesian optimization (one to three, `name,min,max,start`); `sigo-match` plays every step, settings may
  be fractions. The state file is written after each step and continues the run. A match that fails or
  whose games are all lost by faults ends it with an error. The dashboard shows these tunings under "Go".

## Queue order (QUEUE)
- QUEUE-1 With `--allow-control` a waiting test can be moved one place up or down, or to the top or the end; the order is
  kept in the queue file, other content of the file stays, and it decides what starts next.
- QUEUE-2 Changing the queue needs `--allow-control` and the token.
- QUEUE-3 A queue file that cannot be read is not overwritten.
- QUEUE-4 `queuerun.py` starts the highest prepared, never started run, one at a time and only while
  nothing else is testing.
- QUEUE-5 Matches, tunings, speed measurements and other BenchLab tools at work count as busy;
  watching a log or the page does not.
- QUEUE-6 The automatic start can be paused; a run that cannot be started pauses it.
- QUEUE-8 A running entry with a known number of games shows a progress bar and the percentage. *(checked by hand)*
- QUEUE-7 Only one `queuerun.py` works on a queue file; the page shows whether it runs.
- QUEUE-9 `server.py --autostart` (with `--queue`, else refused) runs `queuerun.py` for that queue as long
  as the server runs; without the option the server starts nothing by itself. Runs that were started go on
  when the server ends.

## Token (TOKEN)
- TOKEN-1 With `--allow-control` the server prints links that carry the token behind `#`; the page
  takes it over, remembers it and removes it from the address.
- TOKEN-2 `server.py --link` shows the links of the running server, and nothing if none runs.
- TOKEN-3 Every start makes a new token; with `--keep-token` it stays.
- TOKEN-4 The file with the token is readable by its owner only.

## Speed measurement (QUIET)
- QUIET-1 The measurement starts only when `idle_command` succeeds.
- QUIET-2 `restore_command` runs after the measurement, also when the measurement fails.
- QUIET-3 If `quiet_command` fails, nothing is measured.
- QUIET-4 `quiet_command` without `restore_command` is refused.
- QUIET-5 The exit code is that of the measurement.
- QUIET-6 A failing `restore_command` is reported and gives exit code 2.

## Tuning (SPSA)
- SPSA-1 The constants come from the engine's `tune` output or from `--params-file`.
- SPSA-2 A run continues from its state file.
- SPSA-3 Games start from the positions of an EPD or FEN file (default `sprt/openings.epd`) and are
  adjudicated like SPRT games unless switched off. *(partly tested)*
- SPSA-4 Games lost on time, by a crash or by an illegal move count as losses and are reported
  separately.

## Engine check (CHECK)
- CHECK-1 `check.py` runs `fastchess --compliance` and, if installed, `qapla-engine-tester --test`
  and keeps their output and a summary in its own folder.
- CHECK-2 Exit code: 0 passed, 1 the engine failed a check, 2 a check could not run.
- CHECK-3 If the engine counts with `go perft` or `perft`, `check.py` compares six positions with
  the published node counts and reports every difference; otherwise the step is skipped.
- CHECK-4 The stress test fails if the engine ends, stops answering or gives an illegal move after
  broken input, very short time, `stop`, the smallest hash or a long game.

## Test positions (EPD)
- EPD-1 `epd.py run` counts a position as solved if the move is among `bm` (when given) and not among
  `am`, stores the run per suite, limit and label and names the differences to the run before.
- EPD-2 The history is shown by `epd.py history` and on the spectator page. *(page checked by hand)*
- EPD-3 A suite that cannot be read is refused and nothing is stored.

## Games at the same time (PAR)
- PAR-1 `parallel.py` measures `bench` with 1 to n processes and recommends the largest n whose mean
  speed loss is within `--loss`; without a speed in the output it ends with code 2.

## Versions (HIST)
- HIST-1 `history.py bisect` names the first bad commit between `--good` and `--bad` and remembers
  decided commits.
- HIST-2 `history.py series` stores for every revision the Elo to the one before and the sum; the
  spectator page shows them. *(page checked by hand)*

## Bayesian optimization (BAYES)
- BAYES-1 `bayes.py` takes one to three UCI options and moves towards the values with the best score.

## Tuning positions (POS)
- POS-1 `positions.py` writes quiet positions with the result of their game, each once, and leaves out
  games lost on time, by a crash or by an illegal move.

## Events (EVENTS)
- EVENTS-1 Live boards are read from the events of fastchess if it has `-events`, else from its log.
  Scores in events are from White's view; each program's line shows its own view, the curve White's.
- EVENTS-2 `sprt.py` asks for events and leaves the engine communication out of the log only then.

## Spectator page in detail (WATCH)

`watch/server.py` shows in the home network what a test computer is doing. The requirements hold for
fastchess matches of any UCI engines; the names of engine and bot come from `benchlab.ini`. Checked
by `tests/test_watch_page.py` on a made-up test folder, the page also in a browser if Playwright is
installed. The page is in German or English (WATCH-12).

| ID | Requirement | Acceptance criterion |
|---|---|---|
| WATCH-01 | **Server:** `server.py --root <folder> --port <n>` serves page and data. It accepts requests from private networks and the computer itself only, only reads the test folder and starts no engine. The page loads nothing from other computers (links that open on a click are not loads) and starts without looking up the name of the computer. | Page and data with status 200, unknown address 404. Public addresses refused, private ones not. Test folder unchanged after all requests. |
| WATCH-02 | **Matches:** matches below the folder are found by themselves (`games.pgn` with `output.txt`, or `match.pgn` with `match.log`). Per match: games, wins, draws, losses of the new program, draw ratio, game pairs, Elo with 95 % range, nElo, for SPRT bounds and LLR, conditions, results by colour and opening, how games ended, game length, depth and speed per program. | Four games with 2 wins, 1 draw, 1 loss give these figures; Elo from the pairs; SPRT [0, 10] with alpha = beta = 0.05 gives bounds -2.94 and 2.94. |
| WATCH-03 | **Warnings:** time forfeits, crashes, hangs and illegal moves in the log of fastchess are counted per program, also if its name contains spaces. | "White loses on time" gives one time forfeit for White's program; no message, no warning. |
| WATCH-04 | **Replay and PGN:** finished games can be replayed move by move with score (White's view) and depth; all games of a match and each single one can be downloaded. | A Black move with `+0.50/12` shows -0.50. Downloads hold all or exactly one game; unknown match or game gives 404. |
| WATCH-05 | **Live boards:** while fastchess runs, position, last move, clocks, score, depth, speed and variation of each game come from the engine log. Without a log only the games are named. | A stand-in process and log give position, clocks from `wtime`/`btime`, score and variation. |
| WATCH-06 | **Queue:** prepared, running and recently finished runs appear by themselves; a JSON file adds entries. Entries are grouped into Running, Planned and Finished (closed at first); the bar and its legend link to the details of each. Open entries have a duration marked as estimate, as far as an earlier run gives a speed. | A `--dry-run` run is planned (`geplant`), a finished one done (`erledigt`), a file entry without folder is listed too. |
| WATCH-07 | **Tuning:** iteration, total and course of each constant come from the output of `spsa/spsa.py`. | Three lines `iteration k/n:` give iteration 3 and start and current value per constant. |
| WATCH-08 | **Progress and archive:** all stored SPRT tests with Elo and verdict in time order; the archive holds every match. | LLR above the upper bound is accepted, below the lower one rejected. |
| WATCH-09 | **Rating list:** with Ordo a list from the stored games; without Ordo only the list is missing. Programs that cannot be rated (only wins or only losses against the rest) are left out, and Ordo does not outlive the server. Opponents of a match or gauntlet appear under their engine names. | A stand-in Ordo gives a list with its figures; one-sided games give no list; stopping ends a hanging Ordo. |
| WATCH-10 | **Lichess bot:** from the log of lichess-bot the current or last game with position, clocks, side of the own bot and its score from White's view, without any network request. | Bot with Black, +1.00 from its view, shows -1.00 on the curve. |
| WATCH-11 | **Interface:** matches with figures, warnings, queue, replay; if the server is gone the page says so. | In the browser: title and game count, replayed game; server stopped gives "Keine Verbindung". |
| WATCH-12 | **Two languages:** the page is German or English. It takes `?lang=de` or `?lang=en`, else the choice made in the menu on the page (remembered), else `[project] language`, else the language of the browser (German for `de`, otherwise English). The API answers in English without `?lang=`. So that the browser can translate the page into other languages, the page holds only one language, is marked with it, and names, moves and program output carry `translate="no"`. Titles, names and notes written by people are not translated by the page. | An English browser shows the page in English without German texts, the button switches to German and the choice stays; `api/state?lang=en` gives the conditions and reasons in English; a French browser gets English. |
| WATCH-13 | **Layout:** the bar at the top holds the menu Now, Tests, Tournaments, Results, Games, Log (on phones it stands at the bottom); one view shows at a time and the address names it; warnings stand above every view. "Now" shows the running test beside short lists: next planned tests, last results, strength, the bot, messages, and the test computer, always open. Opening a game shows the Games view. | In the browser: five menu entries, the results view is hidden at first, "Show the last finished game" leads to the Games view; at 375 px the menu stands at the bottom and the page does not scroll sideways. |
| WATCH-14 | **Finished tests** are one line with name, verdict, Elo and a mark for problems; the card opens on a click and stays open across renewals. | The line of a finished test has no card until it is clicked. |
| WATCH-15 | **Test computer:** the Now view and the overview of the dashboard show load, cores, memory and the CPU time per program group as bars. | In the browser the Now view has a bar once the CPU time is measured. |
| WATCH-16 | **Messages:** when a test, a parameter tuning or a Bayesian optimization ends, or a running test reports time forfeits, crashes, hangs or illegal moves, the page says so once, and on macOS a notification unless `[project] notifications = no`. A test is only called ended if it is still gone a minute later. Messages are kept in a file. An optimization that stops before its last iteration says how far it came. | A time forfeit gives one warning; the end of the run one message after the second round; a new server still has it. |
| WATCH-17 | **Opening balance:** start positions of all stored games that are almost only drawn (at least 75 %) or one-sided (score 25 points or more from 50 %), from 8 games, with small boards; the page says what this is for and that it may be chance. | Four draws from one position and four White wins from another appear in the right list; a full row of boards fills the width, with room between them. |
| WATCH-18 | **Names of start positions:** the nearest position of `[paths] opening_names` (at most three pieces elsewhere), else what the pawns show. | A position of the file gets its name, in TSV and in C++ form; without a file the pawn structure. |
| WATCH-19 | **Move times:** the replay shows the time of the move and a chart of all, White upwards, Black downwards. | The chart appears with the replayed game. |
| WATCH-20 | **Version:** every page (spectator page, dashboard, tournament page) names the version of BenchLab in the header at the top. | Each page shows the version of README and CHANGELOG. |
| WATCH-21 | **Titles and names:** a test that has a title in the queue shows it instead of its folder name, also in messages and Bayesian optimizations; in a match against other engines games and replays name the engines, not `opp1`; German messages have a decimal comma; the dashboard overview names a running Bayesian optimization or SPSA tuning when no match runs. | The queue title appears in a message; `opp1` is shown by its name; "+101,8" in German. |
| WATCH-22 | **Losses of the Lichess bot:** from the saved games the Results view shows where the bot's (`[bot] account`) lost games turned: the turning move is the last own move before its own score stayed at or below −1.5 pawns; counted by phase (opening up to move 15, endgame from at most 6 pieces other than kings and pawns, else middlegame) and by time left (with the share of all moves for comparison), with the openings of the lost games, a list that opens each game, and the positions before the turning moves as EPD. `watch/losses.py` gives the same on the command line. | A game lost as White with scores 0.2, −0.3, −2.0, −5.0 after its moves has its turning move at the second; won and drawn games do not count among the losses; a loss whose score never fell is listed as without warning; the EPD holds the position before the turning move and the move played as `sm`. Without an account or bot games the section is absent. |
| WATCH-23 | **Finished tests in the queue:** a switch beside the heading of the queue leaves them out of bar, list and groups; the browser keeps the choice. Without finished tests there is no switch. | Switching it off removes the group "Finished"; after a reload it stays away. |
| WATCH-24 | **Phones** (up to 600 px): the header buttons stand in one row; the menu stands at the bottom, warnings above every view; no table of the dashboard or standings of a tournament is cut off. | At 375 px the queue starts below the view names; the page does not scroll sideways. |
| WATCH-25 | **Estimated times** more than a day ahead name the date and the part of the day, not the minute. | An end in three days reads "Sat, 02/01, evening". |
| WATCH-26 | **Live figures:** while a search is below depth 8 and below the depth of the last move, the figures of the last move stay. | A first line at depth 1 does not replace depth 20. |
| WATCH-27 | **Scores of the Lichess bot:** the Results view gives the bot's score with its 95 % range and number of games by colour, time class (base + 40 × increment: under 180 s bullet, under 480 s blitz, under 1500 s rapid, else classical), opponent rating (more than 100 below, within 100, more than 100 above), its first own score (below −0.5, level, above +0.5) and the number of own moves before that score (book moves). | A win as White at 180+2 against a rating 200 lower with first score +0.8 after no score for one move counts under White, blitz, more than 100 weaker, better, 1 to 6 moves. |
| WATCH-28 | **All measurements:** the Results view lists every finished match of at least 100 games with its Elo and 95 % range as a chart and a table, oldest first: matches of two versions or settings, rejected ones included, and separately the strength against engines of known rating. False starts, parameter tunings and prepared runs are left out. | A rejected SPRT and an accepted one appear with their verdicts; a match of 50 games and one in a folder with `fehlstart` do not appear; a match against a rated engine appears under strength only. |
| WATCH-29 | **Openings of the engine:** from the games against other engines and the bot's games, per opening (PGN tag `Opening` without the variation, else the name of the start position): games, score with 95 % range (from 10 games), score as White and as Black; the 20 most frequent. A game stored twice counts once; matches of two own versions do not count. | Two copies of one gauntlet give the same figures as one. |
| WATCH-30 | **Influence in a Bayesian optimization:** the dashboard view Bayes compares the parameters by how much the estimate differs between their best and worst value, says when no difference is larger than the uncertainty, and draws the measured iterations as dots in each curve. | In the browser: one bar per parameter, and dots in the curves. |
| WATCH-31 | **Language menu:** every page has a button in the header that names the shown language (`DE ▾`, `EN ▾`); it opens a list with EN and DE, the shown one marked. A click elsewhere or Escape closes it. | The list has EN and DE with the current one marked; choosing the other one changes the language. |
| WATCH-32 | **Game on Lichess and replay, compact:** the board is at most 340 px wide and the moves are running text with move numbers, not a table with one row per move. | At 1200 px several move pairs stand in one line. |
| WATCH-33 | **Durations:** spectator page and dashboard name every duration in days, hours and minutes; without a whole day in hours and minutes, under an hour in minutes. | 2403 minutes read "1 day 16 h 3 min", 436 minutes "7 h 16 min". |
| WATCH-34 | **Evaluation of start positions:** with `[paths] evaluation_engine` every position shown in the opening balance carries the engine\'s evaluation seen from White (depth 18, one thread, lowest priority, kept in `evaluations.json` beside the cache, none while a speed measurement runs). Without it none is shown. | An engine reporting +30 with Black to move gives −30; a second start asks no engine. |
| WATCH-35 | **Lichess in one section:** scores and losses of the bot stand in one section of the Results view, key figures first, then blocks with the same three columns (name, bar, value); five openings show, the others are folded. | At 375 px the page does not scroll sideways and no block is cut off. |
| WATCH-36 | **Thrown advantages of the Lichess bot:** beside the losses the Results view counts the games in which the bot's own score reached +1.5 pawns, split into won, drawn and lost. For the drawn and lost ones it shows the phase and time left at the last move with such a score, the openings (games with the advantage, not won) and a list that opens each game; how often the bot still saw the advantage at its last move is named. The openings of the losses name won, drawn and lost games. | A draw after scores 0.2, 2.5, 0.1, 0.0 counts as thrown at the second move; a won game with such a score counts only for comparison; a game that never reached +1.5 does not count. |
| WATCH-37 | **Lost games analysed again:** `watch/losses.py … --analyse ENGINE` has qapla-engine-tester compute the lost games from the last move back to the first, keeps the figures in `games.pgn.analysis.json` and computes only games that are missing there. The turning move of the analysis is the last own move before the computed score stayed at or below −1.5 pawns; the page shows it beside the one from the bot's score, with the better move. | With computed scores that stay lost after the bot's second move, that move is named with the engine's choice; a second call computes nothing; without qapla the command ends with exit code 2. |
| WATCH-38 | **Test list:** the queue is the list of tests. Buttons show all, running, waiting or finished tests, and a test with measurements opens its charts below its entry: LLR and Elo with the 95 % range, or the parameter curves of a Bayesian or SPSA search with their measured rounds. | In the browser: four filter buttons; "Finished" shows finished entries only; "Charts" of a finished SPRT draws curves. |
| WATCH-39 | **Tournaments in the menu:** the tournament page carries the same menu as the spectator page, and below standings and crosstable a chess tournament lists its latest finished games, newest first; a click replays one on the spectator page. | The page data holds the finished games with their numbers, newest first; the menu has five entries. |
| WATCH-40 | **Results in tabs:** the results show one of five tabs: strength, opponents, engine health, Lichess, openings. Opponents and engine health carry what the dashboard showed, and below the replay every game of a chess test can be listed and filtered by side, result and ending. | In the browser: five tabs, one kind of section at a time; a click on a game number in the list replays it. |
| WATCH-41 | **Flat buttons:** buttons on every page are flat, without a raised or 3D look. | In the browser: no button has an outset border or a shadow. |
| WATCH-42 | **SiGo on OGS:** from the folder of its games (`[ogs] games`, default `ogs/games`) the page shows the running or latest game with board, clocks, last search and win-chance curve, a note while it plays, the finished games to replay (the SGF file decides about the moves) and the wins and losses by colour, speed and ranking, apart from chess. Without the collector a game shows without names; without the folder nothing appears. `gtp2ogs` counts as a bot in the load. | `tests/test_ogs.py`: running game, finished game with record and replay, missing folder. |
| WATCH-43 | **Calm running test:** the figures of a running match stand in at most three columns and do not wrap; the filter buttons of the queue look like the other buttons and lead to their part of the list; the bar of the queue has straight edges; there is no big screen. The server builds the state about every 30 seconds by itself. | In the browser. |
| WATCH-44 | **All tests at a glance:** the Tests view begins with one line per stored match, running ones first, then by latest game: LLR with its bounds (or Elo), name, date, code comparison, time control, games, wins, losses, draws and game pairs; green passed or clearly better, red failed or clearly worse, yellow running. The name opens the match. Go matches stand in the same kind of list: LLR with its bounds or Elo, board size and time, games, wins, losses, draws and pairs; the name of a finished one opens its games for replay. | `tests/test_dense.py`: the archive holds what a line needs; the lines in the browser. |
| WATCH-45 | **One game at a time:** if there is something of chess and something of Go (tests, bot, queue), the header of every page has a switch "Chess \| Go" before the language menu; the browser keeps the choice. Spectator page, tournament page and dashboard then show only what belongs to the chosen game, and the queue counts and sums only its tests. With one game only there is no switch and everything is shown. | With Go runs only: no switch. With both: switching hides every list, board and figure of the other game. |
| WATCH-46 | **Win rates of Go games:** with `[go] analyze` set, the page lets that GTP engine (`lz-analyze`) go through every finished Go game by itself, the game somebody looks at first. It does nothing while a test or a speed measurement runs and keeps the results beside the archive cache. The replay shows the win rate of Black as a curve and per move, and says so while it is still missing. | With Go runs only: no switch. With both: switching hides every list, board and figure of the other game. |
| WATCH-47 | **Buttons of a test in the queue:** with `--allow-control`, a test that `sprt.py` or `gomatch.py` made can be started or continued, paused, reset to the beginning and deleted, each after a question (delete: two). Start is refused while something else tests or measures. A reset test is not started by the automatic start until Start is pressed. Results of a reset and folders of deleted tests are moved to `<root>/.geloescht`, not erased. Runs of other scripts have no buttons. | A prepared run is launched, paused, reset and deleted from the page; its games are found in the trash; another running test refuses the start. |
| WATCH-48 | **Pairing:** with `--allow-control`, a browser on the test computer itself (its own address and name, not forwarded) and a device that sends the token get the button "Pair a device", which shows the home network link with the token as a QR code. Every other caller is refused. | The request from the computer itself returns link and code; one from another address, under a foreign host name, forwarded or without control is refused; the code reads back as the link. |
| WATCH-49 | **No token on the test computer:** with `--allow-control`, the server accepts a change without the token only from its own page in a browser on the computer itself: the computer's address and name, not forwarded, the page's own origin, sent as JSON. No page may show it in a frame. | The own page without a token is accepted; another origin, no origin, another content type, a foreign host name or a forwarded request is refused. |
| WATCH-50 | **Log:** the last entry of the menu, "Log" (German "Protokoll"), lists what has happened, newest first, with time, event, device, test and comment: a test created, started, stopped, reset, moved, deleted or finished (with its result), crashes, hangs, illegal moves and time forfeits, an error of the automatic start and its being switched on or off, a device that uses the token for the first time, and a new version of BenchLab. The device is the kind of device that did it on the page, never its address. Single games are not listed. The entries are grouped by day; a coloured label says what happened (a test passed or failed by name). The list can be narrowed by kind and searched and shows 25 entries a page; on narrow screens each entry stands below the one before. A test that still has games is a link to it. An entry about a result or a problem unfolds on a click: games, wins, draws, losses, Elo, LLR with its bounds, game pairs, time control and versions, for trouble the games that ended badly or the last lines of the output; this is kept with the entry, so it stays when the folder is gone. The server keeps the last 5,000 entries (`journal.ndjson` beside the file of the messages); the page offers nothing to delete them. The logs of the single runs stay as they are; what happened before the log existed is not added, except the messages kept so far. |
| WATCH-51 | **Finding a test:** "All tests at a glance" can be narrowed by result (all, running, passed, failed, open, as the colour of the line says) and searched by title, folder, commit and date. It shows 25 tests a page, running ones first, then the newest; the buttons to page appear only when the list is longer than a page. The number of tests found is named. |

## Dashboards (DASH)

| Id | Requirement | Acceptance |
|---|---|---|
| DASH-01 | **Page:** `/dashboard` has the views overview, SPRT, SPSA, engine, opponents, games, ratings and Bayes, German or English, also on a phone, linked with the spectator page; both have the same bar at the top with the BenchLab logo, so it does not jump when changing. It loads nothing from other computers. | Page, script and style are served with status 200; every view renders without script errors and without sideways scrolling at 390 px width. |
| DASH-02 | **Overview and SPRT:** overview with the running test, strength over the versions, tests of the last 7 days, speed, gains and setbacks and what comes next. Per SPRT the LLR curve with both bounds, games, Elo and a rough forecast while it runs. | A stored run with LLR above the upper bound is shown as accepted. |
| DASH-03 | **SPSA:** per parameter start and current value, its course and whether it is settling (in the last fifth of the run it moved by at most 15 % of its whole range). | Three lines `iteration k/n:` give a curve per parameter. |
| DASH-04 | **Engine health:** per stored test nodes per second, depth, time forfeits, crashes, hangs and illegal moves of the version under test. Without a console output the failures are unknown, not zero. | A match with "White loses on time" for the new program counts one time forfeit; without a log the count is empty. |
| DASH-06 | **SPRT details:** game pairs (pentanomial), balanced pairs, LOS, nElo and draw ratio; time, depth and nodes by move number and program. | Means per move number are computed from the move comments. |
| DASH-07 | **Both scores:** replay and live board show the score of each program as its own line and mark differences above 1.5 pawns; a click on the replay curve chooses the move. | Both lines in the browser without script errors. |
| DASH-08 | **Games:** all games of a test with filters by side, result and ending; the number opens the replay. | `api/games` gives one row per finished game. |
| DASH-09 | **Crosstable:** with several opponents the results of every pair and the score over time. | Three engines give a 3 x 3 table with mirrored results. |
| DASH-10 | **SPSA overview:** distance from the start per parameter, in step sizes if the state file of spsa.py is in the same folder, otherwise in percent; values and an SPRT command to copy. | `c_end` is read from the state file only if it has all parameters. |
| DASH-11 | **Bayes:** best values, one cut of the estimated score per parameter with its 95 % range, importance and course, from state files whose name contains `bayes`. | A better score at high values puts the best value high; other JSON files are ignored. |
| DASH-12 | **Ratings:** error bars, CFS over the next rank, White's score and draw ratio. | A clear gap gives CFS 100 %. |
| DASH-13 | **Control is off:** without `--allow-control` the server accepts no change. | POST is refused with 403. |
| DASH-14 | **Control:** with it, existing runs below the test folder can be started, stopped and continued with `sprt.py`, only with the token. | Without or with a wrong token 401; paths outside the folder and other actions are refused. |
| DASH-16 | **Current Elo:** the overview of the dashboard and of the spectator page name the rating of the engine under test from its newest finished match with at least 40 games against opponents of known rating: version, value with 95 % range, date; the dashboard also opponents with their ratings, games and time control. The rating of an opponent comes from the run (`sprt.py --levels`) or from `[reference]` in benchlab.ini (engine name = rating). Opponents without one do not count, nor does a match in which the engine under test was held back on purpose (`UCI_LimitStrength=true`, a node speed or evaluation blur limit, a lowered skill level); there is no value without such a match or if every point went one way. | 30 wins and 20 losses against an opponent of 3000 give 3070 with a range of 98; without a known rating no value. |
| DASH-05 | **Opponents:** per match against other engines and per opponent games, wins, draws, losses, score and Elo with 95 % range; no Elo if all points went one way. | A run with `opponents` in run.json and 1 win, 1 draw against one opponent gives score 75 % and Elo +190.8; a run without gives no rows. |

## Tools (TOOL)

| Id | Requirement | Acceptance |
|---|---|---|
| TOOL-01 | **Calibration:** `sprt.py start --calibrate` plays a program against itself; `status` says whether the result is within the noise (exit 0) or not (1). | Two wins and two draws pass (within the noise); the report names a suspicious result otherwise. |
| TOOL-02 | **Levels:** `--levels` plays one opponent limited to each `UCI_Elo` and estimates the rating with its range. It refuses `--base`. | One win against 1500 and one loss against 2000 give 1750. |
| TOOL-03 | **Foreign load:** during a run the CPU use of programs that do not belong to it is sampled and reported. | Processes below fastchess do not count, others do. |
| TOOL-04 | **Speed A/B:** `speed.py` runs both builds in turns at fixed nodes and gives the difference with its 95 % range. | Two runs give a result in JSON. |
| TOOL-05 | **Perft narrowing:** a wrong count is followed down to the position and the missing or illegal move. | An engine without queen side castling: "misses e1c1". |
| TOOL-06 | **Opening check:** unreadable, duplicate, finished and one-sided positions; material is counted after the captures. | A position where a pawn can be taken back is no finding. |
| TOOL-07 | **First difference:** per game pair the first position where new and base chose differently. | The third half move with its result difference. |
| TOOL-08 | **Training positions:** self-play with fixed nodes; positions with result and score; continues after a stop. | A cut off line is removed, earlier positions stay. |
| TOOL-09 | **JSON:** with `--json` the commands print one object with `exit`, `output` and their figures. | `status --json` of a run parses. |
| TOOL-10 | **GitHub Action:** `action.yml` builds fastchess, checks the engine and optionally runs a short SPRT that fails only on rejection or an unusable run. | The workflow `action.yml`: SiCE passes with and without SPRT, an engine that moves illegally fails. | |

## AI access (MCP)
- MCP-1 `mcp/benchlab_mcp.py` is a Model Context Protocol server on standard input and output: protocol
  2026-07-28 with `server/discover`, and the older versions with `initialize`. A broken or unknown
  request gets an error and the server goes on.
- MCP-2 It lists the matches, shows the state of one, gives the figures over all tests and previews an
  SPRT.
- MCP-3 Starting, stopping and resuming matches is offered only with `--allow-control`.
- MCP-4 Only programs inside the test folder or a folder named with `--engines` can be started, run and
  folder names cannot leave the test folder or the runs folder, and no argument chooses fastchess, the
  settings or the queue file. Only matches in the runs folder can be stopped and resumed.
- MCP-5 `current_tests` names everything that is running: matches anywhere up to four levels below the
  test folder, Bayesian optimizations, SPSA tunings and Go matches, each with its progress, and whether a
  speed measurement is running. If nothing runs, it says so with an empty list.
- MCP-6 `list_runs` and `run_status` cover every match up to four levels below the test folder, not only
  those in the runs folder; a match outside it is named by its path from the test folder.
- MCP-7 `tuning_status` lists the optimizations and, for one, gives its progress and the best values so
  far (Bayes: as the spectator page estimates them), with the note that only an SPRT confirms them.
- MCP-8 With `--queue <file>`, `queue` gives the tests of that queue file in order, with state and
  estimated times, as the spectator page does. It changes nothing in the file.

## Documentation (DOC)
- DOC-1 README, installation guide and help exist in English and German.
- DOC-2 The help names every command line option and every key of `benchlab.ini`.
- DOC-3 The help explains the purpose of each kind of test, SPRT and SPSA in plain words. *(checked by hand)*
