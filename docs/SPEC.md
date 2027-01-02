# Requirements

Version 0.52.0. Tests in `tests/` are written against these statements and name them. Statements
marked *(no test)* describe behaviour that no test checks yet.

State (31.12.2026): every statement is implemented except those marked *planned*, which are specified
but not built yet. Behind each one, ✓ means done, followed by the
version that introduced it and the Linear issues that introduced or later changed it. Open issues that
are not yet requirements are listed in `docs/FEATURE_Request.md`.

## Purpose and scope
Test tools for UCI chess engines on one computer: SPRT and fixed matches, a spectator page with
dashboards for the home network, SPSA and Bayesian tuning, speed measurements, a behaviour check of
the engine, test positions, version history, tuning positions and access for AI assistants. Not in scope: native Windows, access from the internet,
distributing games over several computers.

## General (GEN)
- GEN-1 Python 3.9 or newer; only the standard library, except `spsa.py` and `bayes.py` (`python-chess`). *(no test)* **[✓ 0.1.1 · ME-481]**
- GEN-2 macOS and Linux. Checked on Linux and on macOS (Apple silicon). *(no test)* **[✓ 0.1.1 · ME-481, ME-509]**
- GEN-3 No tool depends on one particular engine or computer. *(no test)* **[✓ 0.1.1 · ME-481]**

## Configuration (CFG)
- CFG-1 Every key of `benchlab.ini` is optional; without the file the defaults apply. **[✓ 0.1.0 · ME-472]**
- CFG-2 An unknown section or key, an invalid pattern or a named file that does not exist is an error. **[✓ 0.1.0 · ME-472]**
- CFG-3 Relative paths are relative to the folder of the file. **[✓ 0.1.0 · ME-472]**

## SPRT matches (SPRT)
- SPRT-1 `start` creates its own run folder with copies of both programs. **[✓ 0.1.0 · ME-472]**
- SPRT-2 `start` refuses a time control that is not `seconds+increment` or `st=seconds`, bounds that are not ordered,
  and missing files. **[✓ 0.1.0 · ME-472, ME-838, ME-839, ME-840]**
- SPRT-3 The engine arguments of the configuration are used for both engines. **[✓ 0.1.0 · ME-472]**
- SPRT-4 Exit code of `status`: 0 passed, 1 failed, 2 not usable (crash, hang, illegal move),
  3 no decision. **[✓ 0.1.0 · ME-472]**

- SPRT-5 A run continues after the terminal is closed; `stop` keeps its results, `resume` continues
  it, and `resume` starts a run prepared with `--dry-run`. *(no test)* **[✓ 0.1.1 · ME-481]**
- SPRT-6 Each opening is played with both colours; adjudication can be switched off. **[✓ 0.1.1 · ME-481, ME-526]**
- SPRT-7 `start` runs `bench` for both programs and records the node counts; a program without them
  is accepted. It stops before creating a run folder if a number given with `--new-bench` or
  `--base-bench` does not match, and notes when both numbers are equal. **[✓ 0.3.0 · ME-489]**
- SPRT-8 With `--games` a fixed number of games is played; `status` reports wins, draws, losses and
  Elo per opponent and exits with 0 once all games are played. **[✓ 0.4.0 · ME-491]**
- SPRT-9 With `--opponent` other engines play instead of `--base` (several: gauntlet), started in
  their folder without the engine arguments of the configuration; `--games` is required. **[✓ 0.4.0 · ME-491]**
- SPRT-16 With `--round-robin` everyone plays everyone: `--new` and two or more `--opponent`, with
  `--games` as the number of all games (equal for every pairing, each opening with both colours).
  `status` shows the standings and exits with 0 once all games are played. **[✓ 0.16.0 · ME-734]**
- SPRT-17 `tournament ENGINE ENGINE ENGINE …` starts a round robin of three or more engines without
  further options: the first is the engine under test, 100 games per pairing, no `bench`.
  `--games` changes the number of all games, `--gauntlet` lets the first engine play each other one,
  and the match options of `start` apply. A program may be given by its name on the `PATH`. **[✓ 0.16.1 · ME-735]**
- SPRT-10 `--nodes` or `--depth` limit each move (without `--tc` there is no clock), `--openings`
  takes EPD or PGN, `--tb` ends games by Syzygy tables. **[✓ 0.4.0 · ME-493, ME-497, ME-498]**
- SPRT-11 With `--ltc` a passed SPRT is repeated at that time control in a new run folder. **[✓ 0.4.0 · ME-492]**
- SPRT-18 `--new-tc` and `--base-tc` give one side its own time control; `st=SECONDS`, in any time
  control, is a fixed time per move (with 50 ms margin). `--ltc` excludes a time control per side. **[✓ 0.29.0 · ME-838, ME-839, ME-840]**
- SPRT-19 `--resign MOVES,SCORE` and `--draw FROM,MOVES,SCORE` (score in centipawns, or `off`) set
  the rules that end a game early; without them 3,600 and 40,8,10. `adjudication [run|PGN]` applies
  such rules to games played to their end and reports how many they would have ended, how many of
  these with another result, and the moves saved (exit code 1 if any result differs, 0 if none,
  2 without a usable game). Games already ended early are left out. **[✓ 0.29.0 · ME-838, ME-839, ME-840]**
- SPRT-12 `preview` gives chance to pass, expected games and hours per assumed difference. **[✓ 0.4.0 · ME-494]**
- SPRT-13 Latency and the smallest time left per program are reported. **[✓ 0.4.0 · ME-499, ME-526]**
- SPRT-15 With `--chess960` the match is a Fischer Random match: variant and `UCI_Chess960` for every
  engine, openings from `sprt/chess960.epd` (960 different start positions) unless `--openings` is
  given. An engine without the option `UCI_Chess960` is refused. The board of BenchLab knows Chess960
  castling, written as king takes own rook; `check.py --chess960` compares perft in Chess960 positions. **[✓ 0.12.0 · ME-544]**
- SPRT-14 With a reference speed (`[engine] reference_nps` or `--reference-nps`) `start` measures the
  nodes per second of the base program and multiplies base time and increment by reference / measured,
  also for `--ltc`; `status` names the factor. `nps` prints the speed. Without a reference, with
  `--no-scale`, and for `--nodes` or `--depth` nothing changes. **[✓ 0.10.0 · ME-549]**

## Spectator page (PAGE)
- PAGE-1 The page shows the runs found below the test folder, with games and results. **[✓ 0.1.0 · ME-472]**
- PAGE-2 The project name of the configuration appears on the page; it is escaped. **[✓ 0.1.0 · ME-472]**
- PAGE-3 The server only reads (except DASH-13, DASH-14, QUEUE-1 to 3 and FORM-5, off by default); it answers
  requests from private networks only. **[✓ 0.1.0 · ME-472, ME-545, ME-600]**
- PAGE-4 Without a bot log and bot games the bot section is hidden. **[✓ 0.1.0 · ME-472]**
- PAGE-5 A queue entry finds its run by folder name or by ticket number. **[✓ 0.1.0 · ME-472]**
- PAGE-7 The pages name a tab icon as SVG and ICO and a home screen icon as PNG, each with the version in its address; the server delivers them. **[✓ 0.16.6 · ME-742]**
- PAGE-6 A running Bayesian optimization (`spsa/bayes.py`) is shown as running, with its games so far, and
  never as planned; stopped before its last game it is "stopped", after it "done". **[✓ 0.16.2 · ME-736]**
- PAGE-9 On the SPRT view the figures LLR and Elo of every test have a "?" of their own; where the Elo
  names an LOS, its box explains it too. **[✓ 0.47.14 · ME-1060]**
- PAGE-8 On the dashboard a "?" behind the heading of every test of the views SPRT and SPSA explains the method
  in the language of the page, with content and without.
  An empty view is headed like its tab, not with the name of the game. **[✓ 0.47.11 · ME-1056]**

- PAGE-10 Text is sent compressed to a browser that asks for it (gzip); style sheets, scripts and pictures are
  kept by the browser and checked with an ETag; one connection serves several requests. **[✓ 0.49.2 · ME-1071]**
- PAGE-11 With `--cache`, the server keeps its last answers beside the cache. After a restart it shows them while
  it reads the games again in the background. **[✓ 0.49.2 · ME-1071]**
- PAGE-12 A page that shows such a kept answer says from when it is; the note goes away with the first new
  answer. **[✓ 0.49.2 · ME-1071]**

- PAGE-13 With `--cache`, the figures of each games file are kept beside the cache, with the place up to which
  they were read and a format number. After a restart only games added since are read; a file written anew, or
  figures of another format, are read from the start. The games files stay the original. **[✓ 0.50.3 · ME-1087]**
- PAGE-14 The names of start positions are kept there too, until the list of names changes. **[✓ 0.50.3 · ME-1087]**

## Tournament page (TOURN)
- TOURN-1 `/tournament` shows every match with three or more engines (round robin or gauntlet), a
  running one first; the address keeps a chosen tournament. **[✓ 0.16.0 · ME-734]**
- TOURN-2 The standings give every participant's games, wins, draws, losses, points, score in percent
  and Sonneborn-Berger, also before its first game. A round robin is ordered by points, then
  Sonneborn-Berger, wins and name; in a gauntlet the engine under test comes first and the others
  follow by their score. **[✓ 0.16.0 · ME-734]**
- TOURN-11 A "?" behind SB in the standings opens an explanation of Sonneborn-Berger in the language of
  the page, which also says what SB decides in this kind of tournament. A second click, a click elsewhere
  or Escape closes it; drawing the page anew does not. On a phone, which has no table head, the "?"
  stands below the table. **[✓ 0.47.4 · ME-1047]**
- TOURN-3 The crosstable shows for every pairing the points and the number of games they come from,
  the latest 12 single results (marked as such when there are more) and, on pointing at a cell, the
  points by colour; it follows the games while the tournament runs. **[✓ 0.16.0 · ME-734, ME-818]**
- TOURN-4 Games played and planned, whether it runs, the expected end and the games being played are
  shown. **[✓ 0.16.0 · ME-734]**
- TOURN-5 The page takes everything from `/api/tournament`: players and results, with no figure that
  only chess has. *(no test)* **[✓ 0.16.0 · ME-734]**
- TOURN-7 The tournament page shows the tournaments of one game at a time, chosen with the switch of the
  header (WATCH-45); without a named tournament the default is one of the game asked for (`game=`). **[✓ 0.25.2 · ME-775, ME-866]**
- TOURN-6 The figures of the engine under test (test card, dashboard) count its own games only, also
  in a round robin. **[✓ 0.16.0 · ME-734]**
- TOURN-8 A knockout shows a tree instead of the crosstable: one column per round, per match both
  engines, their points and single results; who advanced is bold, the running match is highlighted,
  tie-breaks and byes are named. On a phone the rounds stand one below the other. **[✓ 0.45.0 · ME-950]**
- TOURN-9 A Swiss tournament shows standings with points, games, wins, draws, losses, Buchholz and
  Sonneborn-Berger, and below them the pairings round by round (board, White, Black, result or state),
  chosen with one button per round; the running or latest round is shown first. **[✓ 0.45.0 · ME-950]**
- TOURN-10 Knockout and Swiss tournaments keep the progress of TOURN-4, the list of finished games
  with replay (WATCH-39) and the PGN download of all games; the list names round and match or board. **[✓ 0.45.0 · ME-950]**

## Knockout tournaments (KO)

BenchLab seeds, draws and scores; fastchess only plays the single matches. For Go see GOCUP.

- KO-1 `tournament ENGINE ENGINE ENGINE … --knockout` starts a knockout of 3 to 64 engines; the first
  one named is the engine under test. The match options of `start` apply. `--games` is the number of
  games per match, even, 4 by default. `--knockout`, `--swiss` and `--gauntlet` exclude each other. **[✓ 0.45.0 · ME-948]**
- KO-2 Engines are seeded by their rating in `[reference]`; those without one follow in the order
  named. The draw is the usual one (1 against the last, 1 and 2 can only meet in the final). If the
  number is not a power of two, the highest seeds have a bye in the first round. **[✓ 0.45.0 · ME-948]**
- KO-3 All games of a match are played, each opening with both colours. Who has more points advances.
  On a tie two more games with a new opening follow, at most three times; if it is still a tie, the
  higher seed advances, and status and page say so. **[✓ 0.45.0 · ME-948]**
- KO-4 A round starts when every match of the round before is decided. `--concurrency` is the number
  of games at the same time. The final decides the winner; there is no match for third place. **[✓ 0.45.0 · ME-948]**
- KO-5 The tournament is one run: one run folder with a copy of the engine under test (the others stay
  where they are, as in SPRT-17) and one `games.pgn` with
  every game, tagged with round and match. `status` shows the rounds and exits with 0 once the winner
  is known. `stop` and `resume` (SPRT-5) continue without playing a finished game again. **[✓ 0.45.0 · ME-948]**
- KO-6 `--dry-run` prepares the tournament; it waits in the queue like any prepared run, with duration
  estimated from the games without tie-breaks, and the queue buttons (WATCH-47) work on it. **[✓ 0.45.0 · ME-948]**
- KO-7 Every game of a knockout or Swiss tournament counts in the rating list (WATCH-09). For the
  current Elo (DASH-16) a tournament counts as one match of the engine under test: its games against
  opponents of known rating, at least 40. Byes are not games. **[✓ 0.45.0 · ME-952]**

## Swiss tournaments (SWISS)

- SWISS-1 `tournament ENGINE ENGINE ENGINE … --swiss ROUNDS` starts a Swiss tournament of 3 or more
  engines over 1 to (engines − 1) rounds. `--games` is the number of games per pairing, 2 by default.
  KO-5 and KO-6 apply; `status` shows the standings and exits with 0 after the last round. **[✓ 0.45.0 · ME-949]**
- SWISS-2 The first round pairs the upper half of the seeding (KO-2) with the lower half. Later rounds
  pair within equal points, upper half against lower half, moving an engine down where needed. No two
  engines meet twice; if no such pairing exists, the tournament ends early and says so. **[✓ 0.45.0 · ME-949]**
- SWISS-3 With two or more games per pairing the colours alternate on the same opening. With one game
  per pairing the engine that had White less often gets White (at equal counts the higher seed
  alternates), and nobody gets the same colour three times in a row where another pairing allows it. **[✓ 0.45.0 · ME-949]**
- SWISS-4 With an odd number the lowest placed engine without a bye so far sits out and gets the
  points of a won pairing. **[✓ 0.45.0 · ME-949]**
- SWISS-5 Order: points, Buchholz (sum of the opponents' points), Sonneborn-Berger, wins, name. The
  next round is drawn when the round before is complete; the same results give the same draw. **[✓ 0.45.0 · ME-949]**

## Tournament form (FORM)

- FORM-1 With `--allow-control` and the token the tournament page has a form "New tournament": name,
  kind (round robin, gauntlet, knockout, Swiss), engines, rounds (Swiss only), games per pairing or
  match (Swiss: 2 by default), time control, openings, games at the same time, threads and hash, the
  settings per engine (SET) and the adjudication rules (FORM-6). Without control there is
  no form and the server refuses the request (DASH-13, DASH-14). A device without the token sees how to
  pair it instead of the form. **[✓ 0.45.0 · ME-951, 0.45.2 · ME-966]**
- FORM-2 The engines offered are the executable files in the folder `engines/` of the test folder
  (`[paths] engines` changes it, relative to the configuration file it stands in): those of chess are in
  `engines/chess/` or directly in `engines/`, those of Go in `engines/go/` (FORM-7). The page takes no other path and uploads nothing; the server accepts
  names from that list only. The first engine chosen is the engine under test, and the form shows which. **[✓ 0.45.0 · ME-951, 0.45.1 · ME-963]**
- FORM-3 The form says before the start how many rounds and games come out. The server checks every
  value as `sprt.py` does (SPRT-2) and within limits, passes it as a single argument without a shell,
  and names what is wrong. **[✓ 0.45.0 · ME-951]**
- FORM-4 "Start now" is refused while something else tests or measures (WATCH-47); "Add to the queue"
  prepares the run (KO-6). **[✓ 0.45.0 · ME-951]**
- FORM-5 The form is the only way the page creates a run; it is an exception to PAGE-3 and WATCH-01
  ("starts no engine") that exists only with `--allow-control`. **[✓ 0.45.0 · ME-951]**
- FORM-6 The form sets the rules that end a game early (SPRT-19): resign (moves, score) or off, draw
  (from move, moves, score) or off, preset to the defaults of `start`; and Syzygy tables (SPRT-10) on or
  off, using the folder `[paths] tablebases`. Without that folder the switch is not offered. **[✓ 0.45.0 · ME-955]**

- FORM-7 Chess and Go have separate engine folders. With at least one engine in `engines/go/` the form
  has a switch Schach | Go. A chess tournament offers only chess engines, a Go tournament only Go
  engines; an engine in `engines/chess/` goes before one of the same name directly in `engines/`. **[✓ 0.46.0 · ME-964]**
- FORM-8 For Go the form has name, kind, engines, rounds (Swiss only), games per pairing or match (even,
  2 by default, knockout 4), board (9, 13, 19), komi (7.5), time control (`st=S`, `MAIN+INCREMENT`,
  `MAIN,PERIOD,STONES` or `byoyomi:MAIN,PERIOD,N`, whole seconds, `st=1` by default), openings (SGF and
  text files of `books/`, else random ones) with their depth, games at the same time and per engine an own
  time control. The rules are chosen (GOCUP-6), Chinese by default; changing them sets their komi unless another one
  was typed. There is no hash, no threads and no adjudication; every engine
  sets its rules in its own start script. "Add to the queue" and "Start now" work as for chess (FORM-4). **[✓ 0.46.0 · ME-964]**
- FORM-9 Where the header has the switch Chess \| Go (WATCH-45), it chooses the game of the form too: the
  form is there in the chosen game and has no switch of its own. *(no test)* **[✓ 0.46.1 · ME-971]**

## Settings per engine (SET)

For round robin, gauntlet, knockout and Swiss tournaments.

- SET-1 Every engine of a tournament can have its own threads, hash, time control, node or depth
  limit and opening book; what is not set comes from the settings of the tournament. On the command
  line `--set "ENGINE:threads=2,hash=128,tc=10+0.1"` (also `nodes=`, `depth=`, `book=`), once per
  engine; the form has the same fields per chosen engine. **[✓ 0.45.0 · ME-954]**
- SET-2 A book is used through the engine's own UCI options `OwnBook` and `BookFile` (or `MainBookFile`); an engine
  without them is refused. The form offers the files of the folder `books/` of the test folder only. **[✓ 0.45.0 · ME-954]**
- SET-3 An unknown engine or setting, or a value outside its limits, ends the start with an error
  before a run folder is created. Threads of all games at the same time beyond the cores of the
  computer are warned about. **[✓ 0.45.0 · ME-954]**
- SET-4 Status, page and PGN name the settings that differ. The rating list shows an engine with its
  own settings apart from the same engine without them; if the engine under test has its own time
  control or node or depth limit, the tournament does not count for the current Elo (DASH-16). **[✓ 0.45.0 · ME-954]**

## Openings from Polyglot books (OPEN)

For round robin, gauntlet, knockout and Swiss tournaments; a book of a single engine is SET-2.

- OPEN-1 `--openings FILE.bin` of a tournament takes a Polyglot book. BenchLab itself draws the start
  positions from it (fastchess reads EPD and PGN only): from the start position, each move by its
  weight in the book, up to `--book-depth` plies (16 by default) or until the book has no move. Every
  pairing and pair of games gets its position as with an EPD file (SPRT-6). **[✓ 0.45.0 · ME-956]**
- OPEN-2 The positions are different from each other as long as the book allows; if it has fewer than
  needed, they repeat and `start` says so. The draw uses a seed kept with the run, so `resume`, tie-breaks
  and a repeated run with that seed get the same positions. A file that is not a Polyglot book or has
  no move for the start position ends the start with an error. **[✓ 0.45.0 · ME-956]**
- OPEN-3 The tournament form offers the `.bin` files of the folder `books/` of the test folder beside
  the built-in openings, with the depth; it takes no other path (FORM-2). **[✓ 0.45.0 · ME-956]**

## Go matches (GO)
- GO-1 A folder of the test folder with an `events.ndjson` of `sigo-match` (`--events`, first line a
  `start` event) is a Go match. It is read only, only file growth is read, and it is never listed as a
  chess run that waits to be started. A chess run's event file is not taken for one. **[✓ 0.18.0 · ME-752, ME-753]**
- GO-2 It runs while a `sigo-match` process writes to that file and no `finished` event has come. **[✓ 0.18.0 · ME-752, ME-753]**
- GO-3 The spectator page shows running and recent Go matches: board size, komi, rules, games played,
  for two engines wins, losses, jigo, Elo with its 95 % range, LOS, LLR, its course and the SPRT
  verdict, and the games being played with their move number. **[✓ 0.18.0 · ME-752, ME-753, ME-757]**
- GO-4 A game reported again (after resuming) counts once; a new match in the same file starts from
  zero. **[✓ 0.18.0 · ME-752, ME-753]**
- GO-5 A Go match of three or more engines is on the tournament page: points, games, wins, losses,
  score, points as Black and as White, the average lead in Go points over the games counted to the end
  (not resignations, time forfeits or failures) and the crosstable. No chess figures (no
  Sonneborn-Berger, no draws column unless there is a jigo). Order: score, then points. **[✓ 0.18.0 · ME-752, ME-753]**

- GO-6 From the `start` event of `sigo-match` 0.6.1: games planned (progress), time per engine, the
  SPRT with its LLR bounds (none shown if it is off), round robin or gauntlet with the seeds on top.
  A file without these fields is shown without them. **[✓ 0.18.1 · ME-756]**
- GO-7 A game being played is shown on its board and follows it move by move: the opening (played in
  turns, Black first) and the moves, in GTP coordinates (no column "I", row 1 at the bottom), a pass
  leaving the board as it is. Stones without liberties are taken off, the other side's before the
  mover's own, and counted for the capturing side. The last move is marked.
  A file that does not name the size shows the move numbers only. *(the drawing checked by
  hand)* **[✓ 0.19.0 · ME-757, ME-856]**
- GO-8 A test folder with Go matches and nothing of chess (no run, bot, tuning, queue entry, test
  position or version) shows no chess-only parts: no archive, and no queue view or "Next" on
  the spectator page unless a Go match is waiting (GO-10); on the dashboard an overview of the running match, the
  matches of the last 7 days and the test computer. *(the hiding checked by hand)* **[✓ 0.20.1 · ME-759, ME-765, ME-771]**
- GO-15 The dashboard view "Games" is always there; for Go it lists the finished games of every Go
  match (black, white, result), and a number opens its replay. *(page checked by hand)* **[✓ 0.24.4 · ME-771, ME-774]**
- GO-16 The dashboard view "Engine" shows for chess and for Go, apart: time per move, game length, the
  share of wins of the first mover (White in chess, Black in Go), draws, and games ended early (adjudicated
  in chess, resigned in Go); weighted by games, and per test or match. No lead in points. **[✓ 0.25.0 · ME-772]**
- GO-18 "Engine health" of Go looks like that of chess, on the spectator page and on the dashboard:
  one bar per match for time per move, longest move and game length of the first engine of the match,
  a table of the matches, and one colour per board size and time control; time losses and failures are
  counted over all engines. *(the drawing checked by hand)* **[✓ 0.49.0 · ME-1069]**
- GO-19 Where `sigo-match` records `visits` and `winrate` (of the side that moved) with a move, the
  engine health also shows simulations per second (visits of all such moves by their time) and visits
  per move, and the replay shows the win rate of Black from these values until the win rates of GO-9
  (WATCH-46) are computed. A match without them shows neither. **[✓ 0.49.0 · ME-1069]**
- GO-9 The finished games of a Go match can be replayed in the view "Games": on a Go board, move by
  move from the empty board through the opening, with the captured stones, the last move and the time
  of each move; while no game has finished, an empty Go board of the size of the match. *(the drawing
  checked by hand)* **[✓ 0.20.1 · ME-759]**
- GO-10 `gomatch.py prepare` sets up a run of `sigo-match` without starting it (`--state` and
  `--events` are refused, they are set at the start). It waits in the queue like a prepared chess run;
  `queuerun.py` and the control page start it, stop it and continue it from its state file, and nothing
  else is started while it plays. A program that ends at once with an error is reported. Its duration
  is estimated from the number of games, the games at once and the time per move measured in other Go
  matches (same board first), without any from `--time` as an upper limit, else it stays open. A running
  match uses its pace after 10 games. **[✓ 0.22.0 · ME-765, ME-768]**
- GO-11 The dashboard shows Go apart from chess, one game at a time, chosen with the switch of the header
  (WATCH-45); no sum, Elo or rating list joins the two. SPRT: per match with bounds LLR and its course, games, wins and losses, Elo and the
  game pairs. Engine: per match and engine the games, losses on time (`+T`), failures (`+F`), mean
  and longest time per move. Opponents: the pairings of engines from the `stats` events, without
  "neu" against "alt", which are SPRT tests; no Elo if every point went one way. Each pairing also has a
  tile with its latest Elo and the course over its matches, seen from the same engine. Ratings: with Ordo
  over the finished games of engines with their own names (not "neu" and "alt"). **[✓ 0.23.0 · ME-766, ME-774, ME-777, ME-866]**
- GO-12 `spsa/gotune.py` tunes settings of `sigo` with `--set` by SPSA (`name,value,min,max,c_end[,r_end]`)
  or Bayesian optimization (at most eight, `name,min,max,start[,log]`); `sigo-match` plays every step, settings may
  be fractions. The state file is written after each step and continues the run. A match that fails or
  whose games are all lost by faults ends it with an error. The dashboard shows these tunings under "Go". **[✓ 0.24.0 · ME-767]**
- GO-17 The strength of GO is shown as for chess (DASH-16), on the spectator page and in the Go overview
  of the dashboard, never summed or mixed with chess. The engine under test is the first engine of a
  match; running matches and tests of "neu" against "alt" do not count. With an opponent of known rating
  (`[reference]` in benchlab.ini) and at least 40 such games the value is the rating, computed as in
  DASH-16. Without one it is the difference to the opponent of the newest match with at least 40 games
  against it, named as such, with the Elo and range of that match; no value if every point went one way.
  **[✓ 0.42.1 · ME-923]**

## Go tournaments (GOCUP)

A Go engine is a program that speaks GTP, or a start script for one. `sigo-match` plays the games
(`[paths] sigo_match`, else from the PATH); SiGo is used as it is.

- GOCUP-1 `gomatch.py tournament ENGINE ENGINE ENGINE …` starts a round robin, with `--gauntlet` a
  gauntlet of the first engine, both played by one `sigo-match`; `--dry-run` prepares only. The number of
  games per pairing or match is even, as every opening is played with both colours. **[✓ 0.46.0 · ME-964]**
- GOCUP-2 `--knockout` and `--swiss ROUNDS` follow KO-1 to KO-4 and SWISS-1, 2, 4 and 5; the first mover
  of KO and SWISS is Black. A jigo is a draw. Each pair of games has its own opening. **[✓ 0.46.0 · ME-964]**
- GOCUP-3 The tournament is one run in the queue with duration, start, stop, continue, reset and delete
  like any Go run. A finished game is never played again after a stop; the one missing game of a pair
  is played alone. The run ends with an error if `sigo-match` gives no result. **[✓ 0.46.0 · ME-964]**
- GOCUP-4 The tournament page shows a Go tournament like a chess one: progress and expected end, the
  games being played, standings and crosstable (GO-5), the latest finished games with replay; knockout
  and Swiss as TOURN-8 and 9 with Black named first. The games of a run are saved as SGF and can be
  downloaded from the page. **[✓ 0.46.0 · ME-964]**
- GOCUP-5 The games count for the Go rating list, opponents and strength as those of every Go match
  (GO-11, GO-17). **[✓ 0.46.0 · ME-964]**
- GOCUP-6 `gomatch.py tournament --rules` chooses chinese (default), japanese, korean, aga, new-zealand or
  tromp-taylor; without `--komi` the komi is the usual one of the rules (7.5, japanese and korean 6.5,
  new-zealand 7). The engines get the rules in the variable `BENCHLAB_GO_RULES`. **[✓ 0.47.0 · ME-972]**

## Queue order (QUEUE)
- QUEUE-1 With `--allow-control` a waiting test can be moved one place up or down, or to the top or the end; the order is
  kept in the queue file, other content of the file stays, and it decides what starts next. **[✓ 0.15.0 · ME-600, ME-872]**
- QUEUE-2 Changing the queue needs `--allow-control` and the token. **[✓ 0.15.0 · ME-600]**
- QUEUE-3 A queue file that cannot be read is not overwritten. **[✓ 0.15.0 · ME-600]**
- QUEUE-4 `queuerun.py` starts the highest prepared, never started run, one at a time and only while
  nothing else is testing. **[✓ 0.15.0 · ME-600]**
- QUEUE-5 Matches, tunings, speed measurements and other BenchLab tools at work count as busy;
  watching a log or the page does not. **[✓ 0.15.0 · ME-600]**
- QUEUE-6 The automatic start can be paused; a run that cannot be started pauses it. **[✓ 0.15.0 · ME-600]**
- QUEUE-8 A running entry with a known number of games shows a progress bar and the percentage. *(checked by hand)* **[✓ 0.16.4 · ME-736]**
- QUEUE-7 Only one `queuerun.py` works on a queue file; the page shows whether it runs. **[✓ 0.15.0 · ME-600]**
- QUEUE-9 `server.py --autostart` (with `--queue`, else refused) runs `queuerun.py` for that queue as long
  as the server runs; without the option the server starts nothing by itself. Runs that were started go on
  when the server ends. **[✓ 0.24.3 · ME-770]**

## Token (TOKEN)
- TOKEN-1 With `--allow-control` the server prints links that carry the token behind `#`; the page
  takes it over, remembers it and removes it from the address. **[✓ 0.15.2 · ME-602]**
- TOKEN-2 `server.py --link` shows the links of the running server, and nothing if none runs. **[✓ 0.15.2 · ME-602]**
- TOKEN-3 Every start makes a new token; with `--keep-token` it stays. **[✓ 0.15.2 · ME-602]**
- TOKEN-4 The file with the token is readable by its owner only. **[✓ 0.15.2 · ME-602]**

## Speed measurement (QUIET)
- QUIET-1 The measurement starts only when `idle_command` succeeds. **[✓ 0.1.0 · ME-472]**
- QUIET-2 `restore_command` runs after the measurement, also when the measurement fails. **[✓ 0.1.0 · ME-472]**
- QUIET-3 If `quiet_command` fails, nothing is measured. **[✓ 0.1.0 · ME-472]**
- QUIET-4 `quiet_command` without `restore_command` is refused. **[✓ 0.1.0 · ME-472]**
- QUIET-5 The exit code is that of the measurement. **[✓ 0.1.0 · ME-472]**
- QUIET-6 A failing `restore_command` is reported and gives exit code 2. **[✓ 0.1.1 · ME-481, ME-526]**

## Tuning (SPSA)
- SPSA-1 The constants come from the engine's `tune` output or from `--params-file`. **[✓ 0.1.0 · ME-472]**
- SPSA-2 A run continues from its state file. **[✓ 0.1.0 · ME-472]**
- SPSA-3 Games start from the positions of an EPD or FEN file (default `sprt/openings.epd`) and are
  adjudicated like SPRT games unless switched off. *(partly tested)* **[✓ 0.3.0 · ME-490]**
- SPSA-4 Games lost on time, by a crash or by an illegal move count as losses and are reported
  separately. **[✓ 0.3.0 · ME-490]**

## Engine check (CHECK)
- CHECK-1 `check.py` runs `fastchess --compliance` and, if installed, `qapla-engine-tester --test`
  and keeps their output and a summary in its own folder. **[✓ 0.3.0 · ME-488]**
- CHECK-2 Exit code: 0 passed, 1 the engine failed a check, 2 a check could not run. **[✓ 0.3.0 · ME-488]**
- CHECK-3 If the engine counts with `go perft` or `perft`, `check.py` compares six positions with
  the published node counts and reports every difference; otherwise the step is skipped. A count that
  is printed after `readyok`, as Stockfish does it, counts too. **[✓ 0.5.0, 0.42.0 · ME-504, ME-909]**
- CHECK-4 The stress test fails if the engine ends, stops answering or gives an illegal move after
  broken input, very short time, `stop`, the smallest hash or a long game. **[✓ 0.5.0 · ME-505]**
- CHECK-5 A report of AddressSanitizer, LeakSanitizer, UndefinedBehaviorSanitizer, ThreadSanitizer or
  MemorySanitizer anywhere in the engine's output, also after `quit`, fails the check and is quoted in
  the summary, even if the engine goes on working. BenchLab does not build the engine. **[✓ 0.42.0 · ME-906]**
- CHECK-6 The folder of the check keeps what was sent to the engine and what it answered during perft
  (`perft.log`, `perft960.log`) and the stress test (`stress.log`). **[✓ 0.42.0 · ME-906]**
- CHECK-7 If the engine shows its static evaluation with `eval` (a line `Eval (side to move): N` or
  Stockfish's `Final evaluation … (white side)`), `check.py` compares a set of positions with their
  mirror images (ranks flipped, colours and side to move swapped): the value for the side to move must
  be the same, and every difference is reported with both FENs. Otherwise the step is skipped;
  `--no-eval` leaves it out. The exchange is kept in `eval.log`. **[✓ 0.42.0 · ME-907]**

## Test positions (EPD)
- EPD-1 `epd.py run` counts a position as solved if the move is among `bm` (when given) and not among
  `am`, stores the run per suite, limit and label and names the differences to the run before. **[✓ 0.5.0 · ME-496]**
- EPD-2 The history is shown by `epd.py history` and on the spectator page. *(page checked by hand)* **[✓ 0.5.0 · ME-496]**
- EPD-3 A suite that cannot be read is refused and nothing is stored. **[✓ 0.5.0 · ME-496]**
- EPD-4 `dm N` (mate in N) is evaluated: the position is solved if the last exact score of the search
  is `score mate N` and the move agrees with `bm` and `am`, if given. The summary counts found, longer,
  shorter and missed mates. `--go-mate` searches these positions with `go mate N`. A `dm` that is not a
  positive whole number is refused as in EPD-3. **[✓ 0.42.0 · ME-905]**

## Games at the same time (PAR)
- PAR-1 `parallel.py` measures `bench` with 1 to n processes and recommends the largest n whose mean
  speed loss is within `--loss`; without a speed in the output it ends with code 2. **[✓ 0.5.0 · ME-495]**

## Search comparison of two builds (DEPTH)
- DEPTH-1 `bench/depth.py --new A --base B` lets both programs search the same positions with
  `go depth N` on one thread, each position after `ucinewgame`, and reports per position and in total
  the nodes, the time, the selective depth and the best move of both, the ratio of the nodes new to base
  and the number of positions with a different best move. **[✓ 0.42.0 · ME-908]**
- DEPTH-2 The positions are BenchLab's own perft positions or, with `--positions`, an EPD or FEN file.
  A program that reports no node count or a file that cannot be read ends with exit code 2. **[✓ 0.42.0 · ME-908]**

## Versions (HIST)
- HIST-1 `history.py bisect` names the first bad commit between `--good` and `--bad` and remembers
  decided commits. **[✓ 0.6.0 · ME-500]**
- HIST-2 `history.py series` stores for every revision the Elo to the one before and the sum; the
  spectator page shows them. *(page checked by hand)* **[✓ 0.6.0 · ME-500]**

## Bayesian optimization (BAYES)
- BAYES-1 `bayes.py` takes UCI options (at most eight) and moves towards the values with the best score. **[✓ 0.6.0 · ME-501, ME-911]**
- BAYES-2 The two games of one opening with swapped colours count as one measurement: the uncertainty of
  an iteration comes from its game pairs, so pairs that cancel out leave less of it than pairs that are
  won or lost as a whole. State files without pairs can be continued and shown. The same holds for
  `gotune.py bayes`. **[✓ 0.41.0 · ME-910]**
- BAYES-3 A range can be logarithmic (`name,min,max[,start],log`, `min` above 0): equal factors weigh
  the same, so 16 to 64 counts as much as 64 to 256. **[✓ 0.41.0 · ME-911]**
- BAYES-4 A setting can be a choice (`name,a|b|c[,start]`), also a check (`true|false`) or combo option;
  a value the engine does not take is refused. Page, dashboard and MCP show choices by their names. **[✓ 0.41.0 · ME-911]**
- BAYES-5 Four to eight settings are accepted and searched; more are refused. **[✓ 0.41.0 · ME-911]**

- BAYES-6 On the dashboard a "?" behind the heading of an optimization explains the method. A value has a
  "?" when the file `<state without .json>.help.json` beside the state file names it:
  `{"Name": {"de": "…", "en": "…"}, "": {"de": "…"}}`; `""` adds a text to the heading. The page shows
  its language, else the other one, and shows the texts as text, never as markup. Without the file or
  with an unreadable one the values have no "?". **[✓ 0.47.7 · ME-1055]**

## Tuning positions (POS)
- POS-1 `positions.py` writes quiet positions with the result of their game, each once, and leaves out
  games lost on time, by a crash or by an illegal move. **[✓ 0.6.0 · ME-502]**

## Events (EVENTS)
- EVENTS-1 Live boards are read from the events of fastchess if it has `-events`, else from its log.
  Scores in events are from White's view; each program's line shows its own view, the curve White's. **[✓ 0.6.0 · ME-503, ME-552]**
- EVENTS-2 `sprt.py` asks for events and leaves the engine communication out of the log only then. **[✓ 0.6.0 · ME-503]**

## Spectator page in detail (WATCH)

`watch/server.py` shows in the home network what a test computer is doing. The requirements hold for
fastchess matches of any UCI engines; the names of engine and bot come from `benchlab.ini`. Checked
by `tests/test_watch_page.py` on a made-up test folder, the page also in a browser if Playwright is
installed. The page is in German or English (WATCH-12).

| ID | Requirement | Acceptance criterion | Done · Linear |
|---|---|---|---|
| WATCH-01 | **Server:** `server.py --root <folder> --port <n>` serves page and data. It accepts requests from private networks and the computer itself only, only reads the test folder and starts no engine. The page loads nothing from other computers (links that open on a click are not loads) and starts without looking up the name of the computer. | Page and data with status 200, unknown address 404. Public addresses refused, private ones not. Test folder unchanged after all requests. | ✓ 0.1.0 · ME-472, ME-481, ME-509, ME-885, ME-887 |
| WATCH-02 | **Matches:** matches below the folder are found by themselves (`games.pgn` with `output.txt`, or `match.pgn` with `match.log`). Per match: games, wins, draws, losses of the new program, draw ratio, game pairs, Elo with 95 % range, nElo, for SPRT bounds and LLR, conditions, results by colour and opening, how games ended, game length, depth and speed per program. | Four games with 2 wins, 1 draw, 1 loss give these figures; Elo from the pairs; SPRT [0, 10] with alpha = beta = 0.05 gives bounds -2.94 and 2.94. | ✓ 0.1.0 · ME-472, ME-481 |
| WATCH-03 | **Warnings:** time forfeits, crashes, hangs and illegal moves in the log of fastchess are counted per program, also if its name contains spaces. | "White loses on time" gives one time forfeit for White's program; no message, no warning. | ✓ 0.1.0 · ME-472, ME-481 |
| WATCH-04 | **Replay and PGN:** finished games can be replayed move by move with score (White's view) and depth; all games of a match and each single one can be downloaded. | A Black move with `+0.50/12` shows -0.50. Downloads hold all or exactly one game; unknown match or game gives 404. | ✓ 0.1.0 · ME-472, ME-481 |
| WATCH-05 | **Live boards:** while fastchess runs, position, last move, clocks, score, depth, speed and variation of each game come from the engine log. Without a log only the games are named. | A stand-in process and log give position, clocks from `wtime`/`btime`, score and variation. | ✓ 0.1.0 · ME-472, ME-481 |
| WATCH-06 | **Queue:** prepared, running and recently finished runs appear by themselves; a JSON file adds entries. Entries are grouped into Running, Planned and Finished (closed at first); the bar and its legend link to the details of each. Open entries have a duration marked as estimate, as far as an earlier run gives a speed. | A `--dry-run` run is planned (`geplant`), a finished one done (`erledigt`), a file entry without folder is listed too. | ✓ 0.1.0 · ME-472, ME-481, ME-580 |
| WATCH-07 | **Tuning:** iteration, total and course of each constant come from the output of `spsa/spsa.py`. | Three lines `iteration k/n:` give iteration 3 and start and current value per constant. | ✓ 0.1.0 · ME-472, ME-481 |
| WATCH-08 | **Progress and archive:** all stored SPRT tests with Elo and verdict in time order; the archive holds every match. | LLR above the upper bound is accepted, below the lower one rejected. | ✓ 0.1.0 · ME-472, ME-481 |
| WATCH-09 | **Rating list:** with Ordo a list from the stored games; without Ordo only the list is missing. Programs that cannot be rated (only wins or only losses against the rest) are left out, and Ordo does not outlive the server. Opponents of a match or gauntlet appear under their engine names. | A stand-in Ordo gives a list with its figures; one-sided games give no list; stopping ends a hanging Ordo. | ✓ 0.1.0 · ME-472, ME-481, ME-509, ME-551 |
| WATCH-10 | **Lichess bot:** from the log of lichess-bot the current or last game with position, clocks, side of the own bot and its score from White's view, without any network request. | Bot with Black, +1.00 from its view, shows -1.00 on the curve. | ✓ 0.1.0 · ME-472, ME-481 |
| WATCH-11 | **Interface:** matches with figures, warnings, queue, replay; if the server is gone the page says so. | In the browser: title and game count, replayed game; server stopped gives "Keine Verbindung". | ✓ 0.1.0 · ME-472, ME-481, ME-856 |
| WATCH-12 | **Two languages:** the page is German or English. It takes `?lang=de` or `?lang=en`, else the choice made in the menu on the page (remembered), else `[project] language`, else the language of the browser (German for `de`, otherwise English). The API answers in English without `?lang=`. So that the browser can translate the page into other languages, the page holds only one language, is marked with it, and names, moves and program output carry `translate="no"`. Titles, names and notes written by people are not translated by the page. | An English browser shows the page in English without German texts, the button switches to German and the choice stays; `api/state?lang=en` gives the conditions and reasons in English; a French browser gets English. | ✓ 0.2.0 · ME-484, ME-547, ME-828 |
| WATCH-13 | **Layout:** the bar at the top holds the menu Now, Tests, Tournaments, Results, Games, Log (on phones it stands at the bottom); one view shows at a time and the address names it; warnings stand above every view. "Now" shows the running test beside short lists: next planned tests, last results, strength, the bot, messages, and the test computer, always open. Opening a game shows the Games view. | In the browser: six menu entries, the results view is hidden at first, "Show the last finished game" leads to the Games view; at 375 px the menu stands at the bottom and the page does not scroll sideways. | ✓ 0.11.0 · ME-553, ME-820, ME-821, ME-822, ME-845, ME-846, ME-854, ME-888, ME-890, ME-891, ME-901 |
| WATCH-14 | **Finished tests** are one line with name, verdict, Elo and a mark for problems; the card opens on a click and stays open across renewals. | The line of a finished test has no card until it is clicked. | ✓ 0.11.0 · ME-553 |
| WATCH-15 | **Test computer:** the Now view and the overview of the dashboard show load, cores, memory and the CPU time per program group as bars. | In the browser the Now view has a bar once the CPU time is measured. | ✓ 0.12.1 · ME-557 |
| WATCH-16 | **Messages:** when a test, a parameter tuning or a Bayesian optimization ends, or a running test reports time forfeits, crashes, hangs or illegal moves, the page says so once, and on macOS a notification unless `[project] notifications = no`. A test is only called ended if it is still gone a minute later. Messages are kept in a file. An optimization that stops before its last iteration says how far it came. | A time forfeit gives one warning; the end of the run one message after the second round; a new server still has it. | ✓ 0.13.0 · ME-577, ME-819 |
| WATCH-17 | **Opening balance:** start positions of all stored games that are almost only drawn (at least 75 %) or one-sided (score 25 points or more from 50 %), from 8 games, with small boards; the page says what this is for and that it may be chance. | Four draws from one position and four White wins from another appear in the right list; a full row of boards fills the width, with room between them. | ✓ 0.13.0 · ME-577, ME-835 |
| WATCH-18 | **Names of start positions:** the nearest position of `[paths] opening_names` (at most three pieces elsewhere), else what the pawns show. | A position of the file gets its name, in TSV and in C++ form; without a file the pawn structure. | ✓ 0.13.0 · ME-577 |
| WATCH-19 | **Move times:** the replay shows the time of the move and a chart of all, White upwards, Black downwards. | The chart appears with the replayed game. | ✓ 0.13.0 · ME-577 |
| WATCH-20 | **Version:** every page (spectator page, dashboard, tournament page) names the version of BenchLab in the header at the top. | Each page shows the version of README and CHANGELOG. | ✓ 0.15.1 · ME-601, ME-745, ME-749 |
| WATCH-21 | **Titles and names:** a test that has a title in the queue shows it instead of its folder name, also in messages and Bayesian optimizations; in a match against other engines games and replays name the engines, not `opp1`; German messages have a decimal comma; the dashboard overview names a running Bayesian optimization or SPSA tuning when no match runs. | The queue title appears in a message; `opp1` is shown by its name; "+101,8" in German. | ✓ 0.24.2 · ME-769 |
| WATCH-22 | **Losses of the Lichess bot:** from the saved games the Results view shows where the bot's (`[bot] account`) lost games turned: the turning move is the last own move before its own score stayed at or below −1.5 pawns; counted by phase (opening up to move 15, endgame from at most 6 pieces other than kings and pawns, else middlegame) and by time left (with the share of all moves for comparison), with the openings of the lost games, a list that opens each game, and the positions before the turning moves as EPD. `watch/losses.py` gives the same on the command line. | A game lost as White with scores 0.2, −0.3, −2.0, −5.0 after its moves has its turning move at the second; won and drawn games do not count among the losses; a loss whose score never fell is listed as without warning; the EPD holds the position before the turning move and the move played as `sm`. Without an account or bot games the section is absent. | ✓ 0.26.0 · ME-823 |
| WATCH-23 | **Finished tests in the queue:** a switch beside the heading of the queue leaves them out of bar, list and groups; the browser keeps the choice. Without finished tests there is no switch. | Switching it off removes the group "Finished"; after a reload it stays away. | ✓ 0.26.1 · ME-820, ME-821, ME-822, ME-828 |
| WATCH-24 | **Phones** (up to 600 px): the header buttons stand in one row; the menu stands at the bottom, warnings above every view; no table of the dashboard or standings of a tournament is cut off. | At 375 px the queue starts below the view names; the page does not scroll sideways. | ✓ 0.26.1 · ME-820, ME-821, ME-822, ME-845 |
| WATCH-25 | **Estimated times** more than a day ahead name the date and the part of the day, not the minute. | An end in three days reads "Sat, 02/01, evening". | ✓ 0.26.1 · ME-820, ME-821, ME-822 |
| WATCH-26 | **Live figures:** while a search is below depth 8 and below the depth of the last move, the figures of the last move stay. | A first line at depth 1 does not replace depth 20. | ✓ 0.26.1 · ME-820, ME-821, ME-822 |
| WATCH-27 | **Scores of the Lichess bot:** the Results view gives the bot's score with its 95 % range and number of games by colour, time class (base + 40 × increment: under 180 s bullet, under 480 s blitz, under 1500 s rapid, else classical), opponent rating (more than 100 below, within 100, more than 100 above), its first own score (below −0.5, level, above +0.5) and the number of own moves before that score (book moves). | A win as White at 180+2 against a rating 200 lower with first score +0.8 after no score for one move counts under White, blitz, more than 100 weaker, better, 1 to 6 moves. | ✓ 0.26.1 · ME-820, ME-821, ME-822, ME-828 |
| WATCH-28 | **All measurements:** the Results view lists every finished match of at least 100 games with its Elo and 95 % range as a chart and a table, oldest first: matches of two versions or settings, rejected ones included, and separately the strength against engines of known rating. False starts, parameter tunings and prepared runs are left out. | A rejected SPRT and an accepted one appear with their verdicts; a match of 50 games and one in a folder with `fehlstart` do not appear; a match against a rated engine appears under strength only. | ✓ 0.26.1 · ME-820, ME-821, ME-822, ME-845 |
| WATCH-29 | **Openings of the engine:** from the games against other engines and the bot's games, per opening (PGN tag `Opening` without the variation, else the name of the start position): games, score with 95 % range (from 10 games), score as White and as Black; the 20 most frequent. A game stored twice counts once; matches of two own versions do not count. | Two copies of one gauntlet give the same figures as one. | ✓ 0.26.1 · ME-820, ME-821, ME-822 |
| WATCH-30 | **Influence in a Bayesian optimization:** the dashboard view Bayes compares the parameters by how much the estimate differs between their best and worst value, says when no difference is larger than the uncertainty, and draws the measured iterations as dots in each curve. | In the browser: one bar per parameter, and dots in the curves. | ✓ 0.26.1 · ME-820, ME-821, ME-822 |
| WATCH-31 | **Language menu:** every page has a button in the header that names the shown language (`DE ▾`, `EN ▾`); it opens a list with EN and DE, the shown one marked. A click elsewhere or Escape closes it. | The list has EN and DE with the current one marked; choosing the other one changes the language. | ✓ 0.27.1 · ME-828 |
| WATCH-32 | **Game on Lichess and replay, compact:** the board is at most 340 px wide (replay: 440 px, WATCH-75) and the moves are running text with move numbers, not a table with one row per move. | At 1200 px several move pairs stand in one line. | ✓ 0.27.2 · ME-831 |
| WATCH-33 | **Durations:** spectator page and dashboard name every duration in days, hours and minutes; without a whole day in hours and minutes, under an hour in minutes. | 2403 minutes read "1 day 16 h 3 min", 436 minutes "7 h 16 min". | ✓ 0.27.3 · ME-833 |
| WATCH-34 | **Evaluation of start positions:** with `[paths] evaluation_engine` every position shown in the opening balance carries the engine\'s evaluation seen from White (depth 18, one thread, lowest priority, kept in `evaluations.json` beside the cache, none while a speed measurement runs). Without it none is shown. | An engine reporting +30 with Black to move gives −30; a second start asks no engine. | ✓ 0.27.5 · ME-835 |
| WATCH-35 | **Lichess in one section:** scores and losses of the bot stand in one section of the Results view, key figures first, then blocks with the same three columns (name, bar, value); five openings show, the others are folded. | At 375 px the page does not scroll sideways and no block is cut off. | ✓ 0.27.6 · ME-837 |
| WATCH-36 | **Thrown advantages of the Lichess bot:** beside the losses the Results view counts the games in which the bot's own score reached +1.5 pawns, split into won, drawn and lost. For the drawn and lost ones it shows the phase and time left at the last move with such a score, the openings (games with the advantage, not won) and a list that opens each game; how often the bot still saw the advantage at its last move is named. The openings of the losses name won, drawn and lost games. | A draw after scores 0.2, 2.5, 0.1, 0.0 counts as thrown at the second move; a won game with such a score counts only for comparison; a game that never reached +1.5 does not count. | ✓ 0.28.0 · ME-832, ME-841 |
| WATCH-37 | **Lost games analysed again:** `watch/losses.py … --analyse ENGINE` has the engine compute the lost games from the last move back to the first, one engine process per game and no new game in between, keeps the figures in `games.pgn.analysis.json` and computes only games that are missing there. No other program is needed; with `--qapla PROGRAM` qapla-engine-tester does the computing. The turning move of the analysis is the last own move before the computed score stayed at or below −1.5 pawns; the page shows it beside the one from the bot's score, with the better move. | A stub engine is asked for the positions from the last to the first with one `ucinewgame`; with computed scores that stay lost after the bot's second move, that move is named with the engine's choice; a second call asks nothing; an engine that ends gives exit code 2. | ✓ 0.29.0, 0.40.9 · ME-838, ME-839, ME-840, ME-903 |
| WATCH-38 | **Test list:** the queue is the list of tests. Buttons show all, running, waiting or finished tests, and a test with measurements opens its charts below its entry: LLR and Elo with the 95 % range, or the parameter curves of a Bayesian or SPSA search with their measured rounds. | In the browser: four filter buttons; "Finished" shows finished entries only; "Charts" of a finished SPRT draws curves. | ✓ 0.31.0 · ME-846 |
| WATCH-39 | **Tournaments in the menu:** the tournament page carries the same menu as the spectator page, and below standings and crosstable a chess tournament lists its latest finished games, newest first; a click replays one on the spectator page. | The page data holds the finished games with their numbers, newest first; the menu has six entries. | ✓ 0.32.0 · ME-847 |
| WATCH-40 | **Results in tabs:** the results show one of five tabs: strength, opponents, engine health, Lichess, openings. Opponents and engine health carry what the dashboard showed, and below the replay every game of a chess test can be listed and filtered by side, result and ending. | In the browser: five tabs, one kind of section at a time; a click on a game number in the list replays it. | ✓ 0.33.0 · ME-848 |
| WATCH-41 | **Flat buttons:** buttons on every page are flat, without a raised or 3D look. | In the browser: no button has an outset border or a shadow. | ✓ 0.33.0 · ME-848 |
| WATCH-42 | **SiGo on OGS:** from the folder of its games (`[ogs] games`, default `ogs/games`) the page shows the running or latest game with board, clocks, last search and win-chance curve, a note while it plays, the finished games to replay (the SGF file decides about the moves) and the wins and losses by colour, speed and ranking, apart from chess. Without the collector a game shows without names; without the folder nothing appears. `gtp2ogs` counts as a bot in the load. | `tests/test_ogs.py`: running game, finished game with record and replay, missing folder. | ✓ 0.34.0 · ME-842 |
| WATCH-43 | **Calm running test:** the figures of a running match stand in at most three columns and do not wrap; the filter buttons of the queue look like the other buttons and lead to their part of the list; the bar of the queue has straight edges; there is no big screen. The server builds the state about every 30 seconds by itself. | In the browser. | ✓ 0.34.1 · ME-856 |
| WATCH-44 | **All tests at a glance:** the Tests view begins with one line per stored match, running ones first, then by latest game: LLR with its bounds (or Elo), name, date, code comparison, time control, games, wins, losses, draws and game pairs; green passed or clearly better, red failed or clearly worse, yellow running. The name opens the match. Go matches stand in the same kind of list: LLR with its bounds or Elo, board size and time, games, wins, losses, draws and pairs; the name of a finished one opens its games for replay. | `tests/test_dense.py`: the archive holds what a line needs; the lines in the browser. | ✓ 0.35.0 · ME-857, ME-867 |
| WATCH-45 | **One game at a time:** if there is something of chess and something of Go (tests, bot, queue), the header of every page has a switch "Chess \| Go" before the language menu; the browser keeps the choice. Spectator page, tournament page and dashboard then show only what belongs to the chosen game, and the queue counts and sums only its tests. With one game only there is no switch and everything is shown. While a test of the other game runs, the queue says so and offers the switch. | With Go runs only: no switch. With both: switching hides every list, board and figure of the other game. | ✓ 0.36.0 · ME-866, 0.45.3 · ME-967 |
| WATCH-46 | **Win rates of Go games:** with `[go] analyze` set, the page lets that GTP engine (`lz-analyze`) go through every finished Go game by itself, the game somebody looks at first. It does nothing while a test or a speed measurement runs and keeps the results beside the archive cache. The replay shows the win rate of Black as a curve and per move, and says so while it is still missing. | With Go runs only: no switch. With both: switching hides every list, board and figure of the other game. | ✓ 0.37.0 · ME-869 |
| WATCH-47 | **Buttons of a test in the queue:** with `--allow-control`, a test that `sprt.py` or `gomatch.py` made can be started or continued, paused, reset to the beginning and deleted, each after a question (delete: two). Start is refused while something else tests or measures. A reset test is not started by the automatic start until Start is pressed. Results of a reset and folders of deleted tests are moved to `<root>/.geloescht`, not erased. Runs of other scripts have no buttons. The buttons, those to reorder and the switch of the automatic start show only on the test computer and on a paired device. | A prepared run is launched, paused, reset and deleted from the page; its games are found in the trash; another running test refuses the start. | ✓ 0.38.0 · ME-872 |
| WATCH-48 | **Pairing:** with `--allow-control`, a browser on the test computer itself (its own address and name, not forwarded) and a device that sends the token get the button "Pair a device", which shows the home network link with the token as a QR code. Every other caller is refused. | The request from the computer itself returns link and code; one from another address, under a foreign host name, forwarded or without control is refused; the code reads back as the link. | ✓ 0.39.0 · ME-873, ME-874, ME-875 |
| WATCH-49 | **No token on the test computer:** with `--allow-control`, the server accepts a change without the token only from its own page in a browser on the computer itself: the computer's address and name, not forwarded, the page's own origin, sent as JSON. No page may show it in a frame. | The own page without a token is accepted; another origin, no origin, another content type, a foreign host name or a forwarded request is refused. | ✓ 0.39.2 · ME-878, ME-879 |
| WATCH-50 | **Log:** the last entry of the menu, "Log" (German "Protokoll"), lists what has happened, newest first, with time, event, device, test and comment: a test created, started, stopped, reset, moved, deleted or finished (with its result), aborted ("Test aborted" only if it stopped without reaching its end; a Go match has reached it when `sigo-match` wrote `finished`), crashes, hangs, illegal moves and time forfeits, an error of the automatic start and its being switched on or off, a device that uses the token for the first time, and a new version of BenchLab. The device is the kind of device that did it on the page, never its address. Single games are not listed. The entries are grouped by day; a coloured label says what happened (a test passed or failed by name). The list can be narrowed by kind and searched and shows 25 entries a page (the chosen page stays while the page refreshes itself); on narrow screens each entry stands below the one before. A test that still has games is a link to it. An entry about a result or a problem unfolds on a click: games, wins, draws, losses, Elo, LLR with its bounds, game pairs, time control and versions, for trouble the games that ended badly or the last lines of the output; this is kept with the entry, so it stays when the folder is gone. The server keeps the last 5,000 entries (`journal.ndjson` beside the file of the messages); the page offers nothing to delete them. The logs of the single runs stay as they are; what happened before the log existed is not added, except the messages kept so far. |  | ✓ 0.40.0 · ME-888, ME-890, ME-891, ME-901, ME-957, ME-958 |
| WATCH-51 | **Finding a test:** "All tests at a glance" can be narrowed by result (all, running, accepted, rejected, open, as the colour of the line says) and searched by title, folder, commit and date. It shows 10 tests a page unless another number is chosen (5, 10, 25, 50, 100 or all, WATCH-65; the browser keeps the choice, and the number of pages follows it), running ones first, then the newest; the buttons to page appear only when the list is longer than a page. The number of tests found is named. |  | ✓ 0.40.1 · ME-889 |
| WATCH-52 | **Go beside the running match:** "Finished last" names for a Go match its verdict (accepted, rejected, no decision, or "Match" without SPRT) and the Elo of the two engines, unless every point went one way; without a finished test in the last three days it lists the latest older Go matches. With games of OGS a box beside it says whether SiGo plays now, or how its last game ended, and leads to it. | A match finished long ago is still listed; an SPRT that passed reads as accepted; with a running OGS game the box says so. | ✓ 0.42.1 · ME-924 |
| WATCH-53 | **Order of the opponents:** Results → Opponents and Dashboard → Opponents have a row of buttons, "Sort by" (one choice for both): name (preset), strongest first, weakest first, newest first. Strong and weak go by the Elo of the latest match against the opponent (a low Elo of your engine means a strong opponent), one without an Elo comes last. The browser keeps the choice. The cards are the same on both pages (WATCH-54). The table below follows the same order: the matches against one opponent stay together, newest first; with newest first the table goes purely by date. | `tests/oppsort_browser.js`: the order of the cards and of the table for each choice, and after reloading. | ✓ 0.47.5 · ME-1052 |
| WATCH-54 | **Opponent cards:** the Elo of the latest match is large, green only if it lies clearly above zero, orange if clearly below, grey within its range of error. Below it the change since the latest earlier match with the same settings of the own engine ("first measurement" with one match, "new settings" without such a match), a bar for wins, draws and losses, the engine's own settings and one line per match with Elo and range on a scale per card; a line opens its test. | `tests/oppsort_browser.js`: colour, change, lines and link of a card. | ✓ 0.47.15 · ME-1061, 0.47.16 · ME-1062 |
| WATCH-54 | **Engine health under comparable conditions:** the tab shows for nodes per second and depth the newest value, an axis from zero and one bar per stored test, coloured by the conditions of the test (time control or fixed limit, threads, engine options such as NpsLimit, games at once; the six used last, others grey), with a legend; pointing at or tapping a bar names the test. The table below, newest first, names the conditions, the change against the last earlier test with the same conditions (none without one) and the failures of the program in one column, unknown without a console output. | `tests/watch_page_test.py`: the conditions of a test; `tests/watch_page_browser.js`: three tests under two sets of conditions, wide and narrow. | ✓ 0.47.9 · ME-1053 |
| WATCH-55 | **Table of the results against other engines:** on the spectator page (Results → Opponents) and on the dashboard the same table, in the order chosen for the opponents (WATCH-53): opponent with date and games, version with the settings it had, a bar of wins, draws and losses with their numbers, the score, the Elo with its error and a picture of the 95 % range on one scale around zero. The Elo is coloured only if the whole range is on one side of zero. Without an Elo there is no point in the picture. On a narrow screen each match is a block; nothing scrolls sideways. | `tests/opptable_browser.js`: four matches on both pages, wide and narrow. | ✓ 0.47.10 · ME-1057 |
| WATCH-56 | **Test games in the computer time:** fastchess, sigo-match (also named after its version) and the tournament runners and everything they start count as test games, whatever the program is called. | `tests/test_pages_047.py`: a made-up process list. | ✓ 0.47.17 · ME-1063, 0.47.18 · ME-1065 |
| WATCH-57 | **Nothing empty or hidden:** Results → Lichess without games of a bot says so; "Now" names a running test of the other game with a button to switch. | `tests/pages047_browser.js` | ✓ 0.47.17 · ME-1063 |
| WATCH-58 | **Names of matches:** a match without a title in the queue or its `run.json` is named after who played (with several opponents their number), plus day and time where known. SPRT, tunings and matches of "new" against "base" keep the folder name. | `tests/test_pages_047.py` | ✓ 0.47.17 · ME-1063 |
| WATCH-59 | **Wide tables on a phone:** a table of the spectator page with more than four columns shows each row as a block with labelled values. | `tests/pages047_browser.js`: the Elo of all measurements is on the screen at 375 px. | ✓ 0.47.17 · ME-1063 |
| WATCH-60 | **One look on all pages:** spectator page, dashboard and tournament page share one table style, one card style and one kind of figure tile; SPRT figures, opponent results, engine health, rating list, game list and test computer are the same parts on the spectator page and the dashboard. Go shows the same views as chess wherever there are figures: on the spectator page also progress, opponents, engine health and all games of a match, in the dashboard overview also the sum of accepted changes with gains and setbacks. | `tests/watch_page_browser.js`, `tests/opptable_browser.js`, `tests/oppsort_browser.js` | ✓ 0.48.0 · ME-1066 |
| WATCH-61 | **Room between things:** a long entry in another column does not squeeze the column with the name; long entries wrap; on a phone no word is broken apart. Buttons, texts and blocks do not touch each other, at phone, tablet and desktop width. | `tests/tables_browser.js`, the rest checked by hand | ✓ 0.49.1 · ME-1070 |
| WATCH-62 | **Lichess game on a wide screen:** from 901 px the Lichess section takes the whole width below the two columns, at the same place whether it is folded open or closed: board and clocks on the left, beside them the figures, the expected line and the score curve, and below both the moves so far as running text with the last move marked. Narrower screens keep it in the column. | `tests/watch_page_browser.js`: width, order and place at 1200 and 390 px. | ✓ 0.49.5 · ME-1077 |
| WATCH-63 | **No doubled note:** the Now view shows a running game itself, so it shows no "is playing on Lichess" or "on OGS" note; the other views keep it. | `tests/watch_page_browser.js` | ✓ 0.49.5 · ME-1079 |
| WATCH-64 | **Long lists page by page:** tables and game lists with more than ten lines show one page with "Back", "Next" and "Per page" (5, 10, 25, 50, 100, all). The choice holds for all of them and is kept in the browser; without a choice it is 10 lines (the log 25). Standings, crosstable and test conditions stay whole. | `tests/tables_browser.js` | ✓ 0.49.5 · ME-1078 |
| WATCH-65 | **One choice of lines everywhere:** the numbers per page (5, 10, 25, 50, 100, all) stand side by side below every long list, also below "All tests at a glance" and the log; no list folds out. The search field above a list reaches to the right edge of the lines below. | `tests/watch_page_browser.js`, `tests/tables_browser.js` | ✓ 0.49.6 · ME-1080 |
| WATCH-66 | **Game list:** each game shows its number as a link to the replay, both engines with the colour of their pieces, the result as a coloured mark seen from the chosen engine (green won, orange lost, grey drawn; named above the list), the ending, the number of moves with a bar against the longest game of the list, and the opening. Go lists show both players with their stones and the result. |
| WATCH-67 | **Test conditions by colour:** the colours of the engine's health charts are explained in a table (time control, node speed limit, threads, other settings, games at once; Go: board and time control). A column without any value is left out; settings that all conditions share are named once below the table. |
| WATCH-68 | **From the blocks to the test:** the heading of the next tests leads to the queue, to the same place as "Whole queue" on "Now"; the name of a waiting test leads to its entry there, which is marked; the name of a finished test (gains and setbacks, last finished) opens that test. Links look like the other links of the tables. |
| WATCH-69 | **Lichess first:** on "Now" the tile about the Lichess bot stands at the top of the column beside the running test. |
| WATCH-70 | **Verdict in a box:** the card of a test shows its result as a short headline (stronger green, weaker orange, otherwise neutral) with a badge "So far", "Final" or "Decided", the explanation small below it, and for a running test the expected end below a line. | `tests/verdict_browser.js` | ✓ 0.50.4 · ME-1090 |
| WATCH-71 | **Blocks apart:** on the card of a test the game pairs (with the engine whose points they are), the note that the log holds no failure and the games in progress (with their number) each stand in a framed block of their own. | `tests/verdict_browser.js` | ✓ 0.50.4 · ME-1090 |
| WATCH-72 | **Progress bar with words:** a running Go match or tournament without SPRT shows a bar of the games played with "x of y games" beside it; a finished one shows no bar. | `tests/verdict_browser.js` | ✓ 0.50.6 · ME-1094 |
| WATCH-74 | **Both sides end level:** on a wide screen the test computer stands below the running test. "Next", "Finished last" and "Messages" beside them show as many lines as it takes for both sides to end at the same height, three at least, and follow at once when something is folded open or shut on the left; what is left, less than a line, draws the last box of the shorter side down (on the right a list, never "Strength" while a list is there). For Go the messages are the entries of the log about Go matches, the latest 30. "Finished last" goes on with older stored tests when there is room. |
| WATCH-73 | **Progress as bars:** "Progress of …" shows every stored SPRT test as one line, oldest at the top: name, date, games, Elo with its error and a bar on one axis. The bar of an accepted test starts at the sum reached before it (orange if its Elo is negative); a rejected or undecided test has a hollow mark at the sum and does not change it. Below the lines stands the total. A long list shows the newest tests first page (WATCH-64), the total always counts all. On a phone the bar stands below name and Elo. | `tests/waterfall_browser.js` | ✓ 0.50.8 · ME-1092 |
| WATCH-75 | **Replay in blocks (chess and Go):** source and game stand in the line of the heading. Board, both players with the result (chess `1`, `0`, `½`; Go: how the winner won), the clocks where the game records them, four flat buttons and the material or the captured stones form one block, the board at most 440 px wide. Beside it stand the figures of the move as fields (chess: move, score from White, depth, move time; Go: move, win rate of Black, move time, board size), then the curve of the score or win rate, the move times and the moves, each in a frame of its own; the PGN downloads stand at the head of the moves. No headline repeats the result, and a missing opening name is not mentioned. On a narrow screen all stands one below the other. | `tests/replay_browser.js` | ✓ 0.51.0 · ME-1095 |
| WATCH-76 | **LLR chart:** the LLR curve of a test (chess and Go) stands in a frame of its own and shows the values of both bounds, of half of each and of zero on the left and the games from 0 below; the zone beyond a bound is tinted and named, the curve and its area are green above zero and orange below, the latest value stands at the latest point, and the heading gives that game and the share of the way to the bound on that side. | `tests/llrchart_browser.js` | ✓ 0.51.7 · ME-1105 |

## Dashboards (DASH)

| Id | Requirement | Acceptance | Done · Linear |
|---|---|---|---|
| DASH-01 | **Page:** `/dashboard` has the views overview, SPRT, SPSA, engine, opponents, games, ratings and Bayes, German or English, also on a phone, linked with the spectator page; both have the same bar at the top with the BenchLab logo, so it does not jump when changing (on wide screens the spectator page adds its menu as a second line of the bar). It loads nothing from other computers. | Page, script and style are served with status 200; every view renders without script errors and without sideways scrolling at 390 px width. | ✓ 0.7.0 · ME-519, ME-573, ME-882, ME-883, ME-901 |
| DASH-02 | **Overview and SPRT:** overview with the running test, strength over the versions, tests of the last 7 days, speed, gains and setbacks and what comes next. Per SPRT the LLR curve with both bounds, games, Elo and a rough forecast while it runs. | A stored run with LLR above the upper bound is shown as accepted. | ✓ 0.7.0 · ME-520 |
| DASH-03 | **SPSA:** per parameter start and current value, its course and whether it is settling (in the last fifth of the run it moved by at most 15 % of its whole range). | Three lines `iteration k/n:` give a curve per parameter. | ✓ 0.7.0 · ME-521 |
| DASH-04 | **Engine health:** per stored test nodes per second, depth, time forfeits, crashes, hangs and illegal moves of the version under test. Without a console output the failures are unknown, not zero. | A match with "White loses on time" for the new program counts one time forfeit; without a log the count is empty. | ✓ 0.7.0 · ME-522 |
| DASH-06 | **SPRT details:** game pairs (pentanomial), balanced pairs, LOS, nElo and draw ratio; time, depth and nodes by move number and program. | Means per move number are computed from the move comments. | ✓ 0.9.0 · ME-527, ME-529 |
| DASH-07 | **Both scores:** replay and live board show the score of each program as its own line and mark differences above 1.5 pawns; a click on the replay curve chooses the move. | Both lines in the browser without script errors. | ✓ 0.9.0 · ME-528 |
| DASH-08 | **Games:** all games of a test with filters by side, result and ending; the number opens the replay. | `api/games` gives one row per finished game. | ✓ 0.9.0 · ME-530 |
| DASH-09 | **Crosstable:** with several opponents the results of every pair and the score over time. | Three engines give a 3 x 3 table with mirrored results. | ✓ 0.9.0 · ME-531 |
| DASH-10 | **SPSA overview:** distance from the start per parameter, in step sizes if the state file of spsa.py is in the same folder, otherwise in percent; values and an SPRT command to copy. | `c_end` is read from the state file only if it has all parameters. | ✓ 0.9.0 · ME-532 |
| DASH-11 | **Bayes:** best values, one cut of the estimated score per parameter with its 95 % range, importance and course, from state files whose name contains `bayes`. | A better score at high values puts the best value high; other JSON files are ignored. | ✓ 0.9.0 · ME-533 |
| DASH-12 | **Ratings:** error bars, CFS over the next rank, White's score and draw ratio. | A clear gap gives CFS 100 %. | ✓ 0.9.0 · ME-534 |
| DASH-13 | **Control is off:** without `--allow-control` the server accepts no change. | POST is refused with 403. | ✓ 0.9.0 · ME-545 |
| DASH-14 | **Control:** with it, existing runs below the test folder can be started, stopped and continued with `sprt.py`, only with the token. | Without or with a wrong token 401; paths outside the folder and other actions are refused. | ✓ 0.9.0 · ME-545 |
| DASH-16 | **Current Elo:** the overview of the dashboard and of the spectator page name the rating of the engine under test from its newest finished match with at least 40 games against opponents of known rating: version and value with 95 % range, and when it was measured (date and time). The opponents stand in the Opponents view. The rating of an opponent comes from the run (`sprt.py --levels`) or from `[reference]` in benchlab.ini (engine name = rating). Opponents without one do not count, nor does a match in which the engine under test was held back on purpose (`UCI_LimitStrength=true`, a node speed or evaluation blur limit, a lowered skill level); there is no value without such a match or if every point went one way. | 30 wins and 20 losses against an opponent of 3000 give 3070 with a range of 98; without a known rating no value. | ✓ 0.17.0 · ME-744, ME-898 |
| DASH-17 | **Pointing at a chart:** pointing, tapping or the arrow keys show the nearest value of a dashboard chart with what belongs to it (name or game, value, 95 % range, games); where one test stands behind it, a click, Enter or the link in the tooltip opens that test. | On the overview the tooltip of a test names it and its link leads to `?test=<run>`; the tooltip stays when the page is drawn again. | ✓ 0.44.0 · ME-930 |
| DASH-18 | **Version curve:** the sum over the versions (or over the accepted tests) has its 95 % range as a band, errors added as squares; releases (a tag like `v1.2` on the commit, or such a label) have a large ring; a switch shows the step of each version with its own range instead. A click opens the match of `series` that measured the version, if its folder is there. | `series` notes the release of a tagged commit; the page gets it and the match folder. | ✓ 0.44.0 · ME-931 |
| DASH-19 | **Regression search:** the overview shows the search of `history.py bisect` from the `bisect*.json` of the test folder: every commit of the range as good, bad, still open, being tested or first bad one, and a list of the tested ones. | Half-way through, the tested commits and the open ones are told apart; at the end the first bad commit is named. | ✓ 0.44.0 · ME-932 |
| DASH-20 | **No large empty areas:** the figures at the top of the overview fill every row. From 960 px width "Gains and setbacks" stands beside the graph, the queue, a regression search and the test computer, shows at least 8 decided tests and as many more as fit next to them; narrower, it follows the graph and shows 8. | `tests/overview_browser.js`: 1920, 1243, 1024, 820, 768 and 390 px. | ✓ 0.47.12 · ME-1058 |
| DASH-05 | **Opponents:** per match against other engines and per opponent games, wins, draws, losses, score and Elo with 95 % range; no Elo if all points went one way. | A run with `opponents` in run.json and 1 win, 1 draw against one opponent gives score 75 % and Elo +190.8; a run without gives no rows. | ✓ 0.7.0 · ME-523 |

## Tools (TOOL)

| Id | Requirement | Acceptance | Done · Linear |
|---|---|---|---|
| TOOL-01 | **Calibration:** `sprt.py start --calibrate` plays a program against itself; `status` says whether the result is within the noise (exit 0) or not (1). | Two wins and two draws pass (within the noise); the report names a suspicious result otherwise. | ✓ 0.9.0 · ME-536 |
| TOOL-02 | **Levels:** `--levels` plays one opponent limited to each `UCI_Elo` and estimates the rating with its range. It refuses `--base`. | One win against 1500 and one loss against 2000 give 1750. | ✓ 0.9.0 · ME-539 |
| TOOL-03 | **Foreign load:** during a run the CPU use of programs that do not belong to it is sampled and reported. | Processes below fastchess do not count, others do. | ✓ 0.9.0 · ME-535 |
| TOOL-04 | **Speed A/B:** `speed.py` runs both builds in turns at fixed nodes and gives the difference with its 95 % range. | Two runs give a result in JSON. | ✓ 0.9.0 · ME-537 |
| TOOL-05 | **Perft narrowing:** a wrong count is followed down to the position and the missing or illegal move. | An engine without queen side castling: "misses e1c1". | ✓ 0.9.0 · ME-538 |
| TOOL-06 | **Opening check:** unreadable, duplicate, finished and one-sided positions; material is counted after the captures. | A position where a pawn can be taken back is no finding. | ✓ 0.9.0 · ME-541 |
| TOOL-07 | **First difference:** per game pair the first position where new and base chose differently. | The third half move with its result difference. | ✓ 0.9.0 · ME-540 |
| TOOL-08 | **Training positions:** self-play with fixed nodes; positions with result and score; continues after a stop. | A cut off line is removed, earlier positions stay. | ✓ 0.9.0 · ME-546 |
| TOOL-09 | **JSON:** with `--json` the commands print one object with `exit`, `output` and their figures. | `status --json` of a run parses. | ✓ 0.9.0 · ME-542 |
| TOOL-10 | **GitHub Action:** `action.yml` builds fastchess, checks the engine and optionally runs a short SPRT that fails only on rejection or an unusable run. | The workflow `action.yml`: SiCE passes with and without SPRT, an engine that moves illegally fails. | ✓ 0.9.0 · ME-543, ME-759 |
| TOOL-11 | **Ready-made package:** each release has a ZIP per platform (macOS and Linux, x86_64 and arm64) with BenchLab and fastchess; `start.sh` (macOS also `start.command`) creates the test folder, starts the page and opens it. Python 3.9 or newer is the only requirement. | Unpacked as a user does it, the page answers and a short match runs with the fastchess of the package (`packaging/smoke.sh`). | ✓ 0.43.0 · ME-912 |

## AI access (MCP)
- MCP-1 `mcp/benchlab_mcp.py` is a Model Context Protocol server on standard input and output: protocol
  2026-07-28 with `server/discover`, and the older versions with `initialize`. A broken or unknown
  request gets an error and the server goes on. **[✓ 0.8.0 · ME-518]**
- MCP-2 It lists the matches, shows the state of one, gives the figures over all tests and previews an
  SPRT. **[✓ 0.8.0 · ME-518]**
- MCP-3 Everything that starts, stops or changes something is offered only with `--allow-control`.
  **[✓ 0.8.0 · ME-518, ME-1084]**
- MCP-4 Only programs inside the test folder or a folder named with `--engines` can be started, run and
  folder names cannot leave the test folder or the runs folder, and no argument chooses fastchess, the
  settings or the queue file. Only matches in the runs folder can be stopped and resumed. **[✓ 0.8.0 · ME-518, ME-760, ME-761, ME-762, ME-763]**
- MCP-5 `current_tests` names everything that is running: matches anywhere up to four levels below the
  test folder, Bayesian optimizations, SPSA tunings and Go matches, each with its progress, and whether a
  speed measurement is running. If nothing runs, it says so with an empty list. **[✓ 0.21.0 · ME-760, ME-761, ME-762, ME-763]**
- MCP-6 `list_runs` and `run_status` cover every match up to four levels below the test folder, not only
  those in the runs folder; a match outside it is named by its path from the test folder. **[✓ 0.21.0 · ME-760, ME-761, ME-762, ME-763]**
- MCP-7 `tuning_status` lists the optimizations and, for one, gives its progress and the best values so
  far (Bayes: as the spectator page estimates them), with the note that only an SPRT confirms them. **[✓ 0.21.0 · ME-760, ME-761, ME-762, ME-763]**
- MCP-8 With `--queue <file>`, `queue` gives the tests of that queue file in order, with state and
  estimated times, as the spectator page does. It changes nothing in the file. **[✓ 0.21.0 · ME-760, ME-761, ME-762, ME-763]**
- MCP-9 With `--queue` and `--allow-control` a prepared run or a planned test can be added, a waiting entry
  moved, one entry or the whole automatic start held, and an entry removed. No run folder is changed; a
  prepared run cannot be removed, only held. **[✓ 0.50.0 · ME-1084]**
- MCP-10 `games` lists the finished games of a match or of the Lichess bot, newest first, filtered by the
  result of one engine, by the ending or to the conspicuous ones (with ply and reason); `game` gives the
  moves of one with their comments. **[✓ 0.50.0 · ME-1084]**
- MCP-11 `lichess` gives the current or last game of the bot, its latest games and its record from its
  files, without any network request. **[✓ 0.50.0 · ME-1084]**
- MCP-12 Tournaments take only engines of the engine folder; a Go match takes programs as MCP-4 says.
  Both can be stopped and resumed. **[✓ 0.50.0 · ME-1084]**
- MCP-13 An optimization runs in `tuning/<name>` below the test folder, is refused while something else
  tests or measures, and `stop_tuning` stops only a process that this tool started. **[✓ 0.50.0 · ME-1084]**
- MCP-14 `machine_status` tells the state of the computer without the arguments of other programs,
  `run_log` the failures and output of a run, `report` a test as Markdown. **[✓ 0.50.0 · ME-1085]**
- MCP-15 Go matches, also a folder with only an `events.ndjson`: `list_runs` names them and whether they
  run, `run_status` gives the table of the engines, `games` and `game` work as for chess (conspicuous: lost
  on time or by a failure, or not won although a search saw at least 85 %), `report` names conditions,
  figures, failures and table, `results` with game `go` gives progress, health and opponents, and a
  prepared Go match can be queued. **[✓ 0.52.0 · ME-1107]**

## Documentation (DOC)
- DOC-1 README, installation guide and help exist in English and German. **[✓ 0.1.1 · ME-481, ME-526]**
- DOC-2 The help names every command line option and every key of `benchlab.ini`. **[✓ 0.1.1 · ME-481, ME-526]**
- DOC-3 The help explains the purpose of each kind of test, SPRT and SPSA in plain words. *(checked by hand)* **[✓ 0.1.2 · ME-482]**
