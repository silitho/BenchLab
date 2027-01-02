# Changelog

Everything listed here is done. The Linear issue of each change stands in brackets.

## 0.52.1 (2027-01-02)

- The MCP server no longer takes a chess run for a Go run because fastchess wrote an `events.ndjson` into
  its folder (ME-1108).

## 0.52.0 (2027-01-02)

- The MCP server reads Go matches as it reads chess: single games with moves, win rates and final board, the
  conspicuous ones, the table of a tournament, a full report and the figures over all Go matches. Folders
  with only the event file of `sigo-match` are listed, and running Go matches are shown as running (ME-1107).

## 0.51.9 (2027-01-02)

- The line that marks the point under the pointer in a chart is thin again; it had become a wide grey bar (ME-1106).

## 0.51.8 (2027-01-02)

- The LLR chart stands in a frame of its own, as the other blocks of a test do (ME-1105).

## 0.51.7 (2027-01-02)

- The chart "LLR on its way to a bound" (chess and Go) has values on both axes, a tinted zone for accepted and rejected, a colour for each side of zero, the latest value at the latest point and the share of the way to a bound in its heading (ME-1105).

## 0.51.6 (2027-01-02)

- Go: the games of a test decided by its SPRT all count in wins and losses, also those finished after the last figures of sigo-match (ME-1104).
- "Striking games" of stored tests are read again once, so that their numbers have the decimal comma in German; nodes of the Lichess bot too (ME-1104).
- Narrow screens: a segment of the queue bar that is too small has no number (ME-1104).

## 0.51.5 (2027-01-02)

- A test with a verdict is called "accepted" or "rejected" everywhere ("angenommen", "abgelehnt"): filter of "All tests", log, messages, help of the dashboard and website; "passed" and "failed" are gone for verdicts. Older log entries read the same way (ME-1102).

## 0.51.4 (2027-01-02)

Fixes from a check of all pages with chess and Go (ME-1100).

- A chess tournament in "All tests" shows the games played instead of "0 / 72" with zero wins and pairs, and is called "Tournament", not "Match".
- A Go match that was broken off is called "broken off", a Go tournament "tournament", not "Match".
- Go: wins, draws and losses include a game whose pair is not finished, so they add up to the number of games.
- "Tests in 7 days" of Go counts tests with an SPRT only, as chess does.
- The rating list calls only its anchor "anchor".
- German pages write decimal commas in time controls, komi, score jumps and the speed of the Lichess bot; the rules of Go are translated.
- Large numbers have thousands separators; wins, draws and losses stand in the same order everywhere.
- The share of the test computer names the "match runner" instead of fastchess.
- Narrow screens: numbers in the bar of the queue no longer overlap, names of opponents wrap instead of being cut.

## 0.51.3 (2027-01-02)

- The Go pages no longer report "No connection to the test computer" while the games of a match are loaded or when it has no finished game yet; 0.51.0 broke this (ME-1099).

## 0.51.2 (2027-01-02)

- The cards of the tests and of the queue show their durations and times again; 0.51.0 showed "undefined" there (ME-1098).

## 0.51.1 (2027-01-02)

- On "Now" of Go, "Messages" lists what happened to Go matches (started, ended, aborted), and "Finished last" goes on with up to 20 older matches (ME-1097).
- A large gap beside the running test is taken by a list, no longer by the box "Strength" (ME-1097).

## 0.51.0 (2027-01-02)

- "Replay a game" is laid out anew for chess and Go: source and game in the line of the heading, a larger board in one block with the players, the result, flat buttons and material or captured stones, and beside it the figures of the move, curve, move times and moves in frames of their own (ME-1095).

## 0.50.9 (2027-01-02)

- Under "Progress of …" the key, the note and the rating list no longer touch each other (ME-1096).
- The rating list on the spectator page shows its error bars again; only names and numbers stood there in one line (ME-1096).

## 0.50.8 (2027-01-02)

- "Progress of …" shows one bar per SPRT test instead of a line and a table: each bar starts at the sum reached before it, rejected and undecided tests are marked and not counted, the total stands below (ME-1092).

## 0.50.7 (2027-01-02)

- On "Now" the test computer stands below the running test, and the lists beside them are as long as it takes for both sides to end level, also while something is folded open (ME-1093).

## 0.50.6 (2027-01-02)

- The green progress bar of a Go match without SPRT is shown only while the match runs, with "x of y games" beside it (ME-1094).

## 0.50.5 (2027-01-02)

- The tabs of "Results" and the notes above them start where the boxes below start (ME-1091).

## 0.50.4 (2027-01-02)

- The verdict of a test stands in its own box instead of one long bold sentence: a short coloured headline, the explanation small below it, and the expected end in the same box (ME-1090).
- Below the figures, the game pairs, the check of the log and the games in progress each stand in a framed block of their own (ME-1090).

## 0.50.3 (2027-01-02)

- After a restart the page server no longer works for minutes on what it had already found out: the names of start positions and the figures of each games file are kept on disk, and only new games are read (ME-1087).

## 0.50.2 (2027-01-02)

- On "Now" the Lichess tile stands at the top of the right column (ME-1089).

## 0.50.1 (2027-01-02)

- "Next in the queue" on the dashboard leads straight to the queue, like "Whole queue" on "Now" (ME-1083).

## 0.50.0 (2027-01-02)

The MCP server for AI assistants can do much more (ME-1084, ME-1085):

- Reading: finished games of a match or of the Lichess bot, by result, ending or only the conspicuous ones, with their moves; the current game of the Lichess bot; the test computer; the failures and output of a run; a test as a short report in English or German.
- With `--allow-control`: add, move, hold, pause and remove queue entries; start and stop SPSA and Bayesian optimizations; start tournaments and Go matches; stop and resume also works for Go matches.

## 0.49.8 (2027-01-02)

- The heading of the next tests leads to the queue, and the names of tests in the blocks of the dashboard and of "Now" lead to their queue entry or to the finished test (ME-1083).

## 0.49.7 (2027-01-02)

- The list of games is easier to read: engines with the colour of their pieces, the result as a coloured mark from the chosen engine's side, a bar for the length of the game, and the number as a link in the look of the other links (ME-1082).
- The test conditions behind the colours of the health charts stand in a table; settings that all of them share are named only once (ME-1082).

## 0.49.6 (2027-01-02)

- The lines per page stand side by side below every long list, also below "All tests at a glance" and the log, instead of in a list that folds out and is cut off at the foot of the page. The search field reaches to the right edge (ME-1080).
- Under the current Elo only the time of the measurement is named, so the tiles stay low (ME-1081).

## 0.49.5 (2027-01-02)

- Long lists (all games of a test, archive, opponents, pairings, finished tests of the queue and others) show one page at a time; the number of lines per page is chosen and kept in the browser. The list of all games is no longer cut after the latest 200 (ME-1078).
- The Lichess section stands at the same place folded open or closed, on wide screens across both columns below them (ME-1077).
- The "Now" view no longer shows a note that a game is being played; the game stands there itself (ME-1079).

## 0.49.4 (2027-01-01)

- The open Lichess game uses the whole width on a tablet held sideways and on a computer: board on the left, beside it the figures, the expected line and the score curve; the moves so far stand at the bottom under their own heading, the last move marked (ME-1077).

## No new version (2027-01-01)

- Website: new pictures, a button for the ready-made package and news on the release; release notes for 0.49.3 (ME-1076).

## 0.49.3 (2027-01-01)

- The groups "running", "planned" and "done" of the queue, its entries, the rows of "All tests at a glance" and the time key have a frame all round again; it was lost with 0.48.0 (ME-1072).
- Figure tiles: a long value such as "1 Tag 1 Std. 29 Min." wraps instead of running out of its box, and the line under the figure is smaller (ME-1073).
- A single running game uses the whole width, with its curve and evaluations beside the board, and the curve has its grey box again, lost with 0.48.0 (ME-1074).
- The expected line of a live game stays after a move as long as the game follows it; in fast games it had hardly ever been shown (ME-1074).
- "Striking games" is a table in the style of the other tables (ME-1075).

## No new version (2027-01-01)

- Website: the text on tournaments names knockout, Swiss system and the form; news on 0.45 to 0.49 (ME-1076).
- Docs: feature requests and comparison brought to 0.49.2 (ME-1076).

## 0.49.2 (2027-01-01)

- After a restart of the server the page shows its last figures at once, with their time, while the games are read again; before, it could stand at "Loading" for minutes on a busy computer (ME-1071).
- Pages load faster over Wi-Fi: text is compressed, the browser keeps style sheets and scripts, and one connection serves several requests (ME-1071).

## 0.49.1 (2027-01-01)

- Tables: a long version no longer squeezes the test name, and on a phone words such as "angenommen" are no longer broken apart; names in the crosstable stay whole (ME-1070).
- The move list of the replay and of Lichess games is set compactly, no longer with a line of empty space between the rows (ME-1070).
- More room where things touched: replay and Lichess game, opening balance, engine figures, log, forest chart and the queue filter (ME-1070).

## 0.49.0 (2027-01-01)

- Engine health of Go looks like that of chess: bars per match for time per move, longest move and game length, coloured by board size and time control, and a table of the matches (ME-1069).
- With a newer sigo-match (SiGo, ME-1068) also simulations per second and visits per move, and the replay shows the win rate from the engines' own search (ME-1069).
- "Newest first" under Opponents orders the table purely by date, whatever order the matches arrive in (ME-1069).

## 0.48.0 (2027-01-01)

- One look on all pages: the same framed table, the same cards and figure tiles on the spectator page, the dashboard and the tournament page. SPRT, opponents, engine health, ratings, game list and test computer look the same on both (ME-1066).
- Go like chess: the spectator page shows progress, opponents, engine health and all games for Go too; the Go overview of the dashboard has the sum of accepted changes with gains and setbacks (ME-1066).
- The table "All results" under Opponents follows the "Sort by" buttons: the matches against one opponent stay together, newest first; "newest first" goes purely by date (ME-1066).

## 0.47.18 (2027-01-01)

- A sigo-match named after its version ("sigo-match-0.12.0-dev") is recognised: its games count as test games, and the automatic start sees that the computer is busy (ME-1065).

## 0.47.17 (2027-01-01)

- Computer time: everything that sigo-match, fastchess and the tournament runners start counts as test games, whatever the program is called; Go matches no longer appear under "Everything else" (ME-1063).
- Engine health: speed and depth are only compared between tests with the same engine options (for example NpsLimit or UCI_Elo); the options stand with the conditions (ME-1063).
- Results → Lichess without games of a bot says so instead of staying empty (ME-1063).
- "Now" names the running test of the other game, with a button to switch (ME-1063).
- The buttons to start, pause, stop, delete and reorder show only on the test computer and on a paired device (ME-1063).
- A match without a title is named after the players and the time, not after its folder (ME-1063).
- Phones: tables with more than four columns on the spectator page show each row as a block, nothing is cut off (ME-1063).
- Games → All games of this test: the linked game numbers stand in line with the rest of their row, the rows are no longer tall (ME-1063).

## 0.47.16 (2027-01-01)

- Opponent cards: the change is only shown against an earlier match with the same settings of your engine; without one it says "new settings". A different limit no longer looks like a setback (ME-1062).

## 0.47.15 (2027-01-01)

- Opponent cards, on the spectator page and on the dashboard: large Elo (green or orange only outside its range of error), the change since the match before, a bar for wins, draws and losses, and one line per match with Elo and range that opens the test; it replaces the line chart (ME-1061).

## 0.47.14 (2027-01-01)

- Dashboard, SPRT: the "?" stands behind the heading of every test, not only the first one, and LLR and Elo have their own (ME-1060). The same for every run under SPSA.

## 0.47.13 (2027-01-01)

- Results → Opponents: the order is chosen with the same row of buttons as on the dashboard, instead of a list that folds out (ME-1052).
- Dashboard → Opponents: the cards look like those under Results → Opponents (Elo with its range, boxes for wins, draws and losses, version and settings). The course over several matches stays; a single match has no chart any more (ME-1052).

## 0.47.12 (2027-01-01)

- Dashboard → Overview without large empty areas: the figures at the top fill every row, the queue and the test computer stand beside "Gains and setbacks", and that list shows as many tests as fit next to them (8 on a narrow screen) (ME-1058).

## 0.47.11 (2027-01-01)

- Dashboard: a small "?" behind the first heading of SPRT and SPSA explains the method, also when the view is still empty (ME-1056).
- Dashboard: an empty view is headed like its tab ("SPSA", not "Go") (ME-1056).

## 0.47.10 (2027-01-01)

- Results → Opponents and "All results" on the dashboard: a new table with a bar of wins, draws and losses, the Elo large and coloured, and its 95 % range drawn around zero; settings of the version stand as a small label (ME-1057).

## 0.47.9 (2027-01-01)

- "Engine health" in the results: the two graphs show the newest value, an axis and one bar per test in the colour of its conditions (time control, threads, games at once); the table shows the conditions, the change against the last test with the same ones, and failures in one column (ME-1053).

## 0.47.8 (2027-01-01)

- Dashboard → Opponents: the same choice of order as under Results → Opponents; both pages share it (ME-1052).

## 0.47.7 (2027-01-01)

- Dashboard, Bayes: a small "?" behind the heading explains the method. A value gets a "?" too when the run has a help file beside its state file (`bayes_x.help.json`) with texts in German and English (ME-1055).

## 0.47.6 (2027-01-01)

- Results, tab "Openings": the opening balance and the openings of the engine stand on white instead of grey (ME-1054).

## 0.47.5 (2027-01-01)

- Results → Opponents: you choose the order of the opponent cards (name, strongest, weakest or newest first), and the browser keeps the choice. Name is preset, as before (ME-1052).

## 0.47.4 (2027-01-01)

- Tournament tables: a small "?" behind SB opens a short explanation of Sonneborn-Berger, in German and English; on a phone it stands below the table (ME-1047).

## 0.47.3 (2027-01-01)

- "All tests at a glance": the buttons to page keep the same distance from the list as the line above it (ME-1042).

## 0.47.2 (2027-01-01)

- "All tests at a glance": "Per page" is a list that folds out, like the language menu, and takes less room (ME-1042).

## 0.47.1 (2027-01-01)

- "All tests at a glance": you choose how many tests a page shows (5, 10, 25, 50, 100 or all), the number of pages follows it, and the browser keeps the choice. 10 is preset, before it was 25 (ME-1042).

## 0.47.0 (2027-01-01)

- Go tournaments: the rules can be chosen (Chinese, Japanese, Korean, AGA, New Zealand, Tromp-Taylor) in the form and with `gomatch.py tournament --rules`; the komi follows them, and the engines' start scripts get them as `BENCHLAB_GO_RULES` (ME-972).

## 0.46.1 (2027-01-01)

- Tournament page: "New tournament" was missing in the Go view; the switch of the header now chooses the game of the form too (ME-971).

## 0.46.0 (2027-01-01)

- Go tournaments: `gomatch.py tournament` with round robin, gauntlet, knockout and Swiss system; the tournament page shows them like the chess ones, with expected end, bracket or rounds, latest games, replay and SGF download (ME-964).
- The form "New tournament" has a switch Schach | Go with board, komi, time control and openings for Go (ME-964).
- Engines of chess and Go have folders of their own, `engines/chess/` and `engines/go/`; what lies directly in `engines/` still counts as chess (ME-964).
- A Go game opened from another page stays chosen in the replay (ME-964).

## 0.45.3 (2027-01-01)

- Queue: while a test of the other game runs (Go in the chess view, chess in the Go view), it says so and offers the switch (ME-967).

## 0.45.2 (2027-01-01)

- Tournament page: a device that is not paired sees how to pair it, instead of no form at all (ME-966).

## 0.45.1 (2027-01-01)

- Form "New tournament": new layout with a tile per kind of tournament, engines to tap with their order, buttons for counts, switches for the rules and a bar with rounds, games and the start buttons; also in the dark and on phones (ME-963).
- Without `[paths] engines` the form offers the engines in `engines/` of the test folder, also when the configuration file stands elsewhere (ME-963).

## 0.45.0 (2026-12-31)

- Knockout tournaments: `tournament … --knockout` with seeding, byes, tie-breaks and one run folder (ME-948).
- Swiss tournaments: `tournament … --swiss ROUNDS` with pairings by points, byes and Buchholz (ME-949).
- Tournament page: bracket for a knockout, standings and pairings per round for a Swiss tournament, all games with replay and PGN (ME-950).
- Tournament page: form "New tournament" with `--allow-control`, to start a tournament or add it to the queue (ME-951), with the rules for resignation, draw and Syzygy tables (ME-955).
- Every engine of a tournament can have its own threads, hash, time control, node or depth limit and book (`--set`, ME-954).
- Openings of a tournament from a Polyglot book (`--openings FILE.bin`, `--book-depth`, `--seed`, ME-956).
- Current Elo and rating list count these tournaments; a time, node or depth handicap of the engine under test is left out (ME-952).

## 0.44.2 (2026-12-31)

- Log: a Go match that ends normally now says "Test finished" (or passed, failed) instead of "Test no longer running". A test that was cut off says "Test aborted". Old entries are renamed too (ME-958).

## 0.44.1 (2026-12-31)

- Log: it no longer jumps back to the first page while you read older entries. This happened when there was something of chess and of Go (ME-957).

## No new version (2026-12-31)

- Specification: knockout and Swiss tournaments and a form for new tournaments are specified (KO, SWISS, FORM, TOURN-8 to TOURN-10), not built yet (ME-948 to ME-953).
- Specification: settings per engine (SET), adjudication rules in the tournament form (FORM-6) and two games per pairing as the Swiss default, not built yet (ME-954, ME-955, ME-949).
- Specification: Polyglot books as openings of tournaments (OPEN), not built yet (ME-956).

## 0.44.0 (2026-12-31)

- Dashboard: pointing at a chart or tapping it shows name, value, 95 % range and games; a click leads to the test (ME-930).
- Dashboard: the curve of the versions has its 95 % range as a band, marks releases and can show the step of each version instead of the sum. The spectator page shows the band too (ME-931).
- Dashboard: new card "Regression search" for `history.py bisect`: which commits are good, bad or still open, and the first bad one (ME-932).

## No new version (2026-12-31)

- Wiki: `tools/build_wiki.py` builds again; a link to the requirements section of the installation guide now leads to its wiki page (ME-925).

## 0.43.0 (2026-12-31)

- Ready-made package: each release now has a ZIP for macOS and Linux with BenchLab and fastchess. Unpack, start `start.sh` (on macOS `start.command`), done; only Python 3.9 or newer is needed (ME-912).
- The start script uses `server.py --open`, which opens the page in the browser (ME-912).

## 0.42.1 (2026-12-31)

- Go has its strength figure too: on the spectator page and in the Go overview of the dashboard. With the opponent's rating in `[reference]` it is the engine's Elo, otherwise the Elo difference to that opponent (ME-923).
- Start page for Go: "Finished last" shows verdict and Elo, older matches stand there when nothing is new, and a box beside it shows the game of SiGo on OGS (ME-924).

## 0.42.0 (2026-12-31)

- Test positions: mates in N (`dm`) are evaluated and counted as found, longer, shorter or missed; `--go-mate` searches them with `go mate N` (ME-905).
- Engine check: a sanitizer report in the engine's output fails the check; what perft and the stress test exchanged with the engine is kept (ME-906).
- Engine check: mirrored positions must get the same static evaluation from `eval`; `--no-eval` leaves it out (ME-907).
- New `bench/depth.py`: compares nodes, time, selective depth and best moves of two builds at a fixed depth (ME-908).
- Engine check: the perft comparison works with Stockfish, which answers `isready` before the count is printed (ME-909).

## 0.41.1 (2026-12-31)

- Tournament page: the last column of the crosstable is no longer cut off. Long engine names and results wrap; if very many engines make the table scroll anyway, the points stay in sight (ME-913).

## 0.41.0 (2026-12-31)

- Bayesian optimization (`bayes.py`, `gotune.py bayes`): the uncertainty of an iteration comes from its game pairs (both games of an opening), not from single games. Older state files are continued and shown as before (ME-910).
- Bayesian optimization: up to eight settings instead of three, logarithmic ranges (`name,min,max[,start],log`) and choices (`name,a|b|c`, also check and combo options of the engine). Page and dashboard show them (ME-911).

## 0.40.9 (2026-12-31)

- Lost games of the Lichess bot: `watch/losses.py --analyse ENGINE` no longer needs qapla-engine-tester. BenchLab has the engine compute each game from the last move back to the first itself. `--qapla PROGRAM` still lets qapla do it; `[paths] qapla` and the `PATH` are not used for this any more (ME-903).

## No new version (2026-12-31)

- Website: all pictures taken anew with the new layout, Go among the pictures of the home page and of the Features page, news on the new layout, the texts on the token brought up to date (ME-900).

## 0.40.8 (2026-12-31)

- Spectator page: a link to a section (such as "playing on Lichess") now lands right below the bar at the top, not with a wide gap under it (ME-901).
- Tests: the browser test of the spectator page follows the six menu entries, the opening balance in its own tab and the menu line in the bar (ME-901).

## No new version (2026-12-31)

- Docs: requirements and feature requests name the Linear issue and the state of every entry; the changelog names the missing issues (ME-899).
- Docs: README (both languages) describes the menu, the log, the queue buttons and pairing; the help lists `--autostart`; the comparison names the Linear issues (ME-899).
- Wiki: `tools/build_wiki.py` builds again with the help sections on Go win rates and Chess or Go (ME-899).

## 0.40.7 (2026-12-31)

- The Elo of your engine no longer comes from a match in which it was held back on purpose (limited strength, node speed, evaluation blur, skill level) (ME-898).

## 0.40.6 (2026-12-31)

- "Now": the page no longer jumps while you watch a game: the section you look at stays where it is, and the cards of the running games keep their height (ME-897).

## 0.40.5 (2026-12-31)

- The clocks above and below the boards stay inside their boxes; a long player name takes two lines, a limited strength reads "@ 1600"; on narrow boards the word for the colour is left out, the dot shows it (ME-894).
- The score curves of the running games stand at the same height and no longer jump: they come before the engines' lines (ME-895).

## 0.40.4 (2026-12-31)

- "All tests at a glance": on a tablet held sideways the figures stand next to the name of the test, no longer at the far right (ME-893).

## 0.40.3 (2026-12-30)

- The BenchLab card on the start view says "Tests laufen mit BenchLab" ("Powered by BenchLab"), its two lines as high as the logo (ME-892).

## 0.40.2 (2026-12-30)

- The buttons of the header always stand at the top right, the menu in a row below (ME-890).
- "Events" is now called "Log" ("Protokoll"), so that it does not look like "Results", and is easier to read: grouped by day, coloured labels (passed, failed, problem), the filter as buttons beside the search, the test in its own column and the figures in the comment. Messages taken over from before are split up the same way, and a parameter search outside the test folder is no longer reported. An entry of a new result or problem unfolds to the figures of the test and, for trouble, the lines about it (ME-891).

## 0.40.1 (2026-12-30)

- "All tests at a glance" can be narrowed by result (running, passed, failed, open) and searched, and shows 25 tests a page (ME-889).

## 0.40.0 (2026-12-30)

- New page "Events" in the menu: a log with time, event, device, test and comment (tests created, started, stopped, moved, deleted and finished, problems, paired devices, automatic start, new BenchLab versions), with a filter by kind, a search and 25 entries a page; the last 5,000 entries are kept. The header makes room for the sixth menu entry on tablets and small screens (ME-888).

## 0.39.7 (2026-12-30)

- The start view ends with a card that says the page is BenchLab, with links to the website and to GitHub (ME-885). The test of WATCH-01 lets links through (ME-887).

## 0.39.6 (2026-12-30)

- Losses: more room between "All lost games" and the EPD link; the explanations of the turning move and of the thrown advantages stand under the summary of their section (ME-884).

## 0.39.5 (2026-12-30)

- The dashboard view "Control" with its token field is gone; the Queue view does its work (ME-882).
- Losses: "More openings" and "All lost games" look like buttons that open, and the openings card has a row of its own, without the gap above them (ME-883).

## 0.39.4 (2026-12-30)

- Results, Opponents: one card per opponent with Elo, wins, draws and losses; the engine's own UCI settings are written out in words (ME-881).

## 0.39.3 (2026-12-30)

- A prepared test (a Go match) with a running one behind it in the queue is no longer shown as presumably finished (ME-880).

## 0.39.2 (2026-12-30)

- A browser on the test computer itself needs no token for the buttons; other web sites open in it stay outside (ME-879).
- Queue view: the automatic start is a switch with its state beside it; the text stands beside the QR code; the token field is gone, pairing replaces it (ME-878).

## 0.39.1 (2026-12-30)

- A device that is already paired can pair further devices (ME-875).
- "Pair a device" also appears when the page is opened under the Mac's ".local" name; other devices get a line saying where to pair (ME-874).

## 0.39.0 (2026-12-30)

- "Pair a device": on the test computer itself the Queue view shows the link with the token as a QR code, to scan with a phone or tablet (ME-873).

## 0.38.0 (2026-12-30)

- Waiting tests also move to the top or to the end of the queue with one click; the buttons are now "first", "up", "down", "last" (ME-872).
- With `--allow-control`, each prepared, running or paused test in the queue has buttons to start or continue, pause, stop (reset) and delete it, each after a question. Nothing is erased: results and deleted folders go to `<root>/.geloescht` (ME-872).

## 0.37.1 (2026-12-30)

- The section with the planned tests is headed "Queue" again (ME-871).

## 0.37.0 (2026-12-30)

- Go games are evaluated by themselves: with `[go] analyze` set, an engine goes through every finished game while no test runs, and the replay shows the win rate as a curve (ME-869).

## 0.36.2 (2026-12-30)

- Replay of a Go game: curve of the time per move, and the move list in number–Black–White blocks as in chess (ME-868).

## 0.36.1 (2026-12-30)

- "All tests at a glance" lists the Go matches too (ME-867).

## 0.36.0 (2026-12-30)

- One switch "Chess | Go" in the header of all pages, shown only if there is something of both games; all pages then show the chosen game only (ME-866).

## 0.35.5 (2026-12-30)

- "All games of this test" is built like the archive: heading and a button that loads the games (ME-864).
- No period after "Still open: … tests" (ME-865).

## 0.35.4 (2026-12-30)

- Figures and times no longer leave their tiles, for example on an iPad under "More figures" (ME-861).
- A click on the BenchLab logo or name leads to the start page (ME-862).
- "Still open" has room around it (ME-863).
- "Whole queue" leads straight to the queue (ME-863).

## 0.35.3 (2026-12-30)

- The list of all games of a test with its filters stands below the replay across the page again, not inside the narrow column of the board (ME-860).

## 0.35.2 (2026-12-30)

- On wide screens the figures of the compact test list stand beside the name in columns, and the note about the times has room above it (ME-859).

## 0.35.1 (2026-12-30)

- On a phone the number of games of a running test stays inside its tile: the limit stands below it (ME-858).

## 0.35.0 (2026-12-30)

- The Tests view begins with a compact list of all tests, one line each, as on OpenBench (ME-857).

## 0.34.1 (2026-12-30)

- The running test has more room and its figures no longer wrap; the big screen is gone; the filter buttons of the queue lead to their part of the list; the queue bar has straight edges again; the page answers quickly after a quiet time (ME-856).

## 0.34.0 (2026-12-30)

- The games of SiGo on OGS are shown like those of the Lichess bot: running game, replay, record, note and load (ME-842). Set `[ogs] games` to the folder of the games.

## 0.33.1 (2026-12-30)

- The box "Test computer" is always open (ME-854).

## 0.33.0 (2026-12-30)

- Spectator page, new layout, part 4: "Results" has the tabs strength, opponents, engine, Lichess and openings; opponents and engine health are now there too, and "Games" lists every game of a test with filters (ME-848).
- Buttons on all pages are flat (ME-848).

## 0.32.0 (2026-12-30)

- Spectator page, new layout, part 3: the tournament page has the same menu, and lists the latest games of a chess tournament to replay (ME-847).

## 0.31.0 (2026-12-30)

- Spectator page, new layout, part 2: the queue is now "Tests", with buttons for all, running, waiting and finished tests; "Charts" on a test opens its LLR and Elo curves or the parameter curves of its search, with their range (ME-846).

## 0.30.0 (2026-12-30)

- Spectator page, new layout, part 1: the menu is in the bar at the top (on phones at the bottom); "Now" shows the running test beside next tests, last results, strength, the bot and messages; the overview figures above the views are gone (ME-845).

## 0.29.0 (2026-12-30)

- Lost games of the Lichess bot can be analysed again with qapla-engine-tester, from the last move back; the page shows this turning move and the better move beside the one from the bot's score (ME-838).
- SPRT and matches: `--new-tc` and `--base-tc` give one side its own time control, `st=SECONDS` is a fixed time per move (ME-839).
- `--resign` and `--draw` set the rules that end games early; `sprt.py adjudication` says what a rule would have done with games played to the end (ME-840).

## 0.28.0 (2026-12-30)

- Results on Lichess: thrown advantages, i.e. draws and losses after an own score of +1.5 pawns or more, with phase, time left, openings and a list to replay, with the games won from there as comparison (ME-832).
- Openings with losses also name the games won and drawn. (ME-832)

## 0.27.6 (2026-12-30)

- Results on Lichess and losses on Lichess are one section: key figures first, then blocks side by side with a bar per row; the list of openings shows five and folds up the rest (ME-837).

## 0.27.5 (2026-12-30)

- Opening balance: two sentences say what it shows and what for; positions count from 8 games instead of 4 and are called striking, not proven (ME-835).
- Opening balance: with `[paths] evaluation_engine` every shown position carries the engine's evaluation (ME-835).

## 0.27.4 (2026-12-30)

- Spectator page: the moves of the game on Lichess and of the replay are set in a smaller type (ME-834).

## 0.27.3 (2026-12-30)

- Spectator page and dashboard: every duration reads the same, in days, hours and minutes, or hours and minutes without a whole day (ME-833).

## 0.27.2 (2026-12-30)

- Spectator page, game on Lichess and replay: a smaller board, and the moves as running text instead of a table (ME-831).
- The language menu uses the colours of the page: green with the shown language marked in the light green of the views (ME-831).

## 0.27.1 (2026-12-30)

- All pages: the language is chosen from a menu in the header (`DE ▾` with EN and DE) instead of a button with the name of the other language (ME-828).
- Queue: "Show finished tests" is a switch beside the heading instead of a check box (ME-828).

## 0.27.0 (2026-12-30)

- Spectator page, Results: the Lichess bot's score by colour, time class, opponent rating and book (ME-824).
- Spectator page, Results: every finished match with its Elo and 95 % range, rejected changes included (ME-825).
- Spectator page, Results: the engine's score per opening in games against other engines, each game counted once (ME-826).
- Dashboard, Bayes: the parameters side by side by their influence, and the measured iterations in the curves (ME-827).

## 0.26.1 (2026-12-30)

- Queue: a check box leaves out the finished tests, also in the bar; the browser keeps the choice (ME-820).
- Phones: the header buttons stand in one row, the figures of the overview are compact and show on "Now" only (warnings everywhere), and the tables of the dashboard and the standings become one block per row (ME-821).
- Estimated ends more than a day ahead name the part of the day; the dashboard adds the date (ME-822).
- Older messages show test titles and, in German, a decimal comma; the Lichess part and finished tests are named correctly; live boards keep the figures of the last move while a search has only just begun; the progress curve names its ends (ME-822).

## 0.26.0 (2026-12-30)

- Spectator page, view Results: where the lost games of the Lichess bot turned, by phase and time left, with openings, a list that opens each game and the positions as EPD; also on the command line with `watch/losses.py` (ME-823).

## 0.25.5 (2026-12-30)

- Messages: the end of a Bayesian optimization is reported too, also one that stops before its last iteration (ME-819).

## 0.25.4 (2026-12-30)

- Tournament page: each crosstable cell shows the points and the number of games, says when only the latest 12 results are listed, and the name column is narrower on a phone (ME-818).

## 0.25.3 (2026-12-29)

- Dashboard "Opponents" for Go: one tile per pairing with Elo and its course over the matches, as for chess (ME-777).

## 0.25.2 (2026-12-29)

- Tournament page: the same switch "Chess | Go" as on the dashboard, shown only if there are tournaments of both; the list then has those of one game (ME-775).

## 0.25.1 (2026-12-29)

- Dashboard: chess and Go no longer stand below each other. A switch "Chess | Go" at the top shows one game at a time; it appears only on views that have figures of both (ME-774).

## 0.25.0 (2026-12-29)

- Dashboard engine view, for chess and Go apart: time per move, game length, how often White or Black wins, draws, and the share of games adjudicated or resigned, in tiles and per test (ME-772).

## 0.24.4 (2026-12-29)

- Dashboard: the view "Games" is back in Go folders and lists the finished Go games, below those of chess in a mixed folder; a number opens the replay (ME-771).

## 0.24.3 (2026-12-29)

- Queued tests start by themselves with `server.py --queue queue.json --autostart`: the server runs `queuerun.py` with it and ends it with itself (ME-770).

## 0.24.2 (2026-12-29)

- Dashboard overview: a running Bayesian optimization or SPSA tuning is named instead of "Nothing" (ME-769).
- Titles from the queue instead of folder names, also in messages and Bayesian optimizations; matches against other engines name the engines instead of `opp1`; German messages have a decimal comma; on a phone words no longer break in the middle in the tiles (ME-769).

## 0.24.1 (2026-12-29)

- Go matches in the queue now have a duration and their part of the timeline: estimated from the number of games and the measured time per move, without one from the time control; a running match from its pace after 10 games, before that the same way (ME-768).

## 0.24.0 (2026-12-29)

- Tuning for Go: `spsa/gotune.py` tunes the settings of SiGo (`sigo --set`) by SPSA or Bayesian optimization, with `sigo-match` playing the games; the dashboard views SPSA and Bayes show them in their part "Go" (ME-767).

## 0.23.0 (2026-12-29)

- Dashboard with Go: the views overview, SPRT, engine, opponents and ratings show the figures of the Go matches in their own part "Go" below those of chess; nothing is added up across the two games, and a running Go test is shown in a mixed folder too (ME-766).

## 0.22.0 (2026-12-29)

- Go matches in the queue: `sprt/gomatch.py prepare` sets up a `sigo-match` run; `queuerun.py` and the start buttons start, stop and continue it; the queue view shows its progress (ME-765).

## 0.21.0 (2026-12-29)

- MCP server: `current_tests` names everything that is running, also Bayesian optimizations, SPSA tunings and Go matches (ME-760).
- MCP server: `list_runs` and `run_status` also cover matches outside the runs folder, up to four levels below the test folder (ME-761).
- MCP server: `tuning_status` gives the progress and the best values of an optimization (ME-762).
- MCP server: with `--queue <file>`, `queue` lists the queued tests with state and estimated times (ME-763).

## 0.20.1 (2026-12-29)

- View "Games": finished Go games are replayed on a Go board, move by move (ME-759).
- A test folder with Go matches only shows no chess-only parts: queue, archive, Elo, speed and chart cards (ME-759).
- Go boards in a row stay level while the games go on; 13×13 has its five star points (ME-757).

## 0.20.0 (2026-12-29)

- GitHub Action: tried on GitHub for the first time, with SiCE (engine check alone and with SPRT) and with a broken engine that fails; the help names the running times. The workflow `action.yml` repeats this when the action or the tests it runs change (ME-543).

## 0.19.0 (2026-12-29)

- Go board: the games of a running Go match are followed move by move on the spectator page and the big screen, with the last move, who is to move and the captured stones (ME-757).

## 0.18.1 (2026-12-29)

- Go matches of `sigo-match` 0.6.1: games planned with progress, time control, LLR with the SPRT bounds, and gauntlets with the seeds on top (ME-756).

## No new version (2026-12-29)

- Wiki: `tools/build_wiki.py` knows the new help section on Go matches and builds again. (no Linear issue)

## 0.18.0 (2026-12-29)

- Go matches of `sigo-match` (SiGo) show on the spectator page: results, Elo, LLR and the games being played, read from the event file (`--events`). No Go board yet (ME-752).
- Tournament page: Go tournaments with points by colour and the average lead in Go points, without the chess figures (ME-753).

## No new version (2026-12-29)

- Docs and website: the current Elo among the features, `test_strength.py` in the list of self-tests, feature requests brought up to 0.17.3. (no Linear issue)

## 0.17.3 (2026-12-29)

- Header: the version number is written thinner and finer than the name BenchLab before it (ME-750).

## 0.17.2 (2026-12-29)

- Spectator page, dashboard and tournament page: the version of BenchLab is in the header next to the name instead of at the bottom, where it was only seen after scrolling (ME-749).

## 0.17.1 (2026-12-29)

- Dashboard and tournament page name the version of BenchLab at the bottom, as the spectator page already did (ME-745).

## 0.17.0 (2026-12-29)

- Dashboard and spectator page: the current Elo of the engine under test with its 95 % range and date, from its newest match against engines of known rating (`sprt.py --levels`, or the new section `[reference]` in benchlab.ini) (ME-744).

## 0.16.7 (2026-12-29)

- Spectator page: the addresses of the icons carry the version, so that Safari fetches them again instead of keeping an older one (ME-742).

## 0.16.6 (2026-12-29)

- Spectator page: tab and home screen icons as ICO and PNG, so that Safari on iPad and iPhone shows the BenchLab icon; it does not use the SVG icon and kept an older one (ME-742).

## 0.16.5 (2026-12-29)

- Spectator page: under "Now" a running tuning or Bayesian optimization showed only the word "card" instead of its name and progress; with a Bayesian optimization that is not in the queue file, the English page did not load (ME-736).

## No new version (2026-12-29)

- Docs: the help describes the progress bar of a running test in the queue, and how to add the MCP server to Mistral Vibe. (no Linear issue)
- Releases: the release notes come from `docs/releases/<tag>.md` if there is one (ME-741).

## 0.16.4 (2026-12-29)

- Queue: every running test with a known number of games has its own progress bar with the percentage (ME-736).

## 0.16.3 (2026-12-29)

- Queue: a running Bayesian optimization stayed "planned" when other entries followed it in the queue file (ME-736).

## 0.16.2 (2026-12-29)

- Spectator page: a running Bayesian optimization (`spsa/bayes.py`) is shown as running, in the queue, in the overview and under "Now", instead of "planned" and "no test" (ME-736).

## No new version (2026-12-29)

- Docs: fixed the command list of the SPRT matches in the help, listed all self-test files and brought the feature list up to 0.16.1. (no Linear issue)

## 0.16.1 (2026-12-29)

- `sprt.py tournament ENGINE ENGINE ENGINE`: a tournament with the engines only, everyone against everyone with 100 games per pairing; `--games`, `--tc` and `--gauntlet` change it (ME-735).

## No new version (2026-12-29)

- Docs: how to set up a tournament, step by step, in both READMEs, both help files and the wiki (ME-734).
- Website: tournaments among the features with a picture, news on 0.16.0 (ME-734).

## 0.16.0 (2026-12-29)

- New tournament page `/tournament`: every match with three or more engines with progress, standings (points, wins, draws, losses, score, Sonneborn-Berger) and a live crosstable (ME-734).
- `sprt.py start --round-robin`: everyone plays everyone; `status` prints the standings (ME-734).
- Fixed: figures of the engine under test count only its own games, planned games of a gauntlet in the queue count every opponent, and a match of fixed length names its game total before the first game starts (ME-734).

## No new version (2026-12-28)

- Website: new picture of the live boards, news on release 0.15.5 and the WSL2 guide, links to the releases (ME-685).
- Releases: a tag `v*` runs the tests and publishes the GitHub release (`.github/workflows/release.yml`, ME-683).
- Docs: guide for Windows with WSL2 in INSTALL.md and INSTALL_de.md, marked as untested (ME-605).
- Website: new picture of the queue, news on reordering it and starting tests automatically (ME-655).
- Website: the picture of the queue shows the coloured bar of all open tests (ME-684).

## 0.15.5 (2026-12-28)

- Spectator page: smaller live boards, up to four side by side (ME-657).
- Spectator page: the score curve under the live boards shows both lines clearly again; the colours of the pieces had been applied to it (ME-657).

## 0.15.4 (2026-12-28)

- Spectator page: space between an open "Striking games" or "More figures" button and what follows (ME-654).

## 0.15.3 (2026-12-28)

- Spectator page: "Striking games" and "More figures" are now buttons with a green frame and an arrow, so they are seen (ME-653).

## 0.15.2 (2026-12-27)

- `server.py --allow-control` prints links that enter the token; `--link` shows them again, `--keep-token` keeps the token over restarts; the browser remembers it (ME-602).

## 0.15.1 (2026-12-27)

- Spectator page: the BenchLab version at the bottom (ME-601).

## 0.15.0 (2026-12-27)

- Queue: waiting tests can be moved earlier and later on the spectator page (`--allow-control`, FR-41, ME-600).
- New `watch/queuerun.py` starts prepared runs in the order of the queue while the computer is free; the page shows the next one and can pause the automatic start. (ME-600)

## No new version (2026-12-27)

- Website: the board in the "Watching" card on the About page shows chess pieces instead of circles (ME-595).

## No new version (2026-12-27)

- Website: the comparison text on the Features page looks like the feature descriptions, without the link (ME-594).

## No new version (2026-12-27)

- Website: the Features page shows live boards, the queue and tuning with pictures, five more features and a short comparison; the Contribute page is new (ME-593).

## No new version (2026-12-27)

- Website: no links in the introduction of the home page (ME-591).
- Website: no link in the footer text; browsers no longer keep an old style sheet, which had made "As ZIP" unreadable for a few minutes (ME-592).

## No new version (2026-12-27)

- Website: the MCP server is listed on the Features page, and every mention of it links to the docs (ME-590).

## No new version (2026-12-27)

- Website: the "Get BenchLab" section of the home page has two buttons instead of the large cards (ME-589).

## No new version (2026-12-27)

- help: a list of abbreviations; the website links UCI, GPL, MIT, PGN and the others to it (ME-588).

## No new version (2026-12-27)

- Website: abbreviations in headings link to the docs too (ME-587).

## No new version (2026-12-27)

- Website: abbreviations such as SPRT, SPSA, LLR and Elo link to their explanation in the docs (ME-586).

## No new version (2026-12-27)

- Website: a flatter footer with the links in one row (ME-585).

## No new version (2026-12-27)

- Website: the Features page shows four features with screenshots, the others as tiles (ME-584).

## No new version (2026-12-27)

- Website: on the Install page two buttons in the header replace the two large download cards (ME-583).

## No new version (2026-12-27)

- Website: new About page with the decision to build for the home network only; the GitHub link in the footer is now the GitHub logo (ME-582).

## No new version (2026-12-27)

- Website: News now comes before Features in the menu, as on the SiCE website. (ME-581)

## 0.14.0 (2026-12-27)

- The queue: the legend lists every entry and links to its details, as the fields of the bar do. The details are grouped into Running, Planned and Finished, each of which can be closed; Finished starts closed (ME-580).

## No new version (2026-12-27)

- Website brought up to 0.13.3: new screenshots, the opening balance, messages and move times. (no Linear issue)

## 0.13.3 (2026-12-27)

- The bar and the legend of the queue use shades of the page's green. (no Linear issue)

## 0.13.2 (2026-12-27)

- The note that a game is being played on Lichess now goes to that game. (no Linear issue)
- Long test names no longer run out of their cards in the dashboards. (no Linear issue)

## 0.13.1 (2026-12-27)

- Opening balance: more room between the boards, and a row fills the whole width. (no Linear issue)

## 0.13.0 (2026-12-27)

- Messages when a test ends or goes wrong, on the page and as macOS notifications
  (`[project] notifications`). (ME-577)
- Opening balance over all stored games, with small boards; names from `[paths] opening_names`. (ME-577)
- The replay shows a chart of the time per move. (ME-577)

## No new version (2026-12-27)

- Website: the About page says that BenchLab was built to test SiCE and links to it. (ME-575)

## 0.12.5 (2026-12-27)

- The buttons of the spectator page and its big screen are flat like the rest of the page; they had the
  raised border of the browser. (no Linear issue)

## 0.12.4 (2026-12-27)

- The spectator page and the dashboards have the same bar at the top, with the same height and the
  buttons in the same place, so nothing jumps when changing between them. (ME-573)
- The bar shows the BenchLab logo (the flask); the browser tab keeps "BL". (ME-573)

## 0.12.3 (2026-12-27)

- The program is now called just "BenchLab", in the documentation, the dashboard, the MCP server and
  the GitHub Action. (ME-560)

## No new version (2026-12-27)

- The repository is now `silitho/BenchLab`: links, the website address
  (<https://silitho.github.io/BenchLab/>), the GitHub Action (`silitho/BenchLab@main`) and the folder
  in the instructions (`~/benchlab`) follow. (ME-560)

## No new version (2026-12-27)

- Website: new logo, an Erlenmeyer flask instead of the letters "BL". The icon in the browser tab
  stays "BL". (ME-559)

## 0.12.2 (2026-12-27)

- Spectator page and dashboards in green instead of orange, with the icon "BL". Warnings stay orange. (ME-555)
- New screenshots on the website. (ME-555)

## 0.12.1 (2026-12-27)

- Fixed: the CPU time bars of the test computer, lost in 0.11.0, are back in the "Now" view; the
  dashboard shows them as bars too. (ME-557)

## No new version (2026-12-27)

- New website in English and German (`website/`, published with GitHub Pages). (ME-555)

## 0.12.0 (2026-12-27)

- Chess960: `sprt.py start --chess960` (with the 960 start positions in `sprt/chess960.epd`),
  `check.py --chess960` (perft in six positions), castling in replay and live boards. (ME-544)

## 0.11.0 (2026-12-27)

- Spectator page restructured: a short overview on top and four views (Now, Queue, Results, Games);
  finished tests are one line that opens on a click. (ME-553)
- The test computer moved to the overview of the dashboard; the tuning curves are on its SPSA tab. (ME-553)

## 0.10.2 (2026-12-27)

- Fixed: with the events of fastchess, the live board showed the score of the program with Black with
  the wrong sign, on its line and in the curve. (ME-552)
- Fixed: `sprt.py confirm` wrote the long run into the folder of the short one if that folder was
  reached through a symbolic link or had been moved. (ME-552)
- Tests run under macOS, where the temporary folder is a link. (ME-552)

## 0.10.1 (2026-12-27)

- Fixed: the filters "seen from", "result" and "ending" of the game list in the dashboards had no effect. (ME-551)
- Fixed: the rating list named the opponents of a gauntlet `opp1`, `opp2` instead of by their engines. (ME-551)
- Fixed: SPSA distances close to zero were drawn as long bars. (ME-551)

## 0.10.0 (2026-12-27)

- The time control can follow the speed of the computer: `sprt.py nps` prints the reference,
  `[engine] reference_nps` or `--reference-nps` switches it on, `--no-scale` off. (ME-549)

## 0.9.1 (2026-12-27)

- Spectator page and dashboards can be translated by the browser: the page holds one language only
  and is marked with it; names, moves and program output are marked as not to be translated. (ME-547)
- English is the default: without `?lang=`, the API now answers in English (it was German). The page
  still follows the browser: German for a German browser, else English. (ME-547)

## 0.9.0 (2026-12-27)

- New in the dashboards: game pairs, LOS and nElo per SPRT; time, depth and nodes by move number; game
  list with filters; crosstable and score over time; SPSA distance from the start in step sizes with
  buttons to copy the values; views for Bayesian optimization and the rating list (error bars, CFS,
  White's score, draw ratio). (ME-527, ME-529, ME-530, ME-531, ME-532, ME-533, ME-534)
- Replay and live boards show the scores of both programs and mark where they disagree. (ME-528)
- `server.py --allow-control`: start, stop and continue existing runs from the dashboard, with a token. (ME-545)
- `sprt.py`: `--calibrate` (engine against itself), `--levels` (rating against `UCI_Elo` levels),
  warning about foreign load on the computer (`--no-load-check`). (ME-536, ME-539)
- New: `bench/speed.py` (two builds at fixed nodes), `sprt/openings.py` (check an opening file),
  `history/diverge.py` (first different move), `tune/datagen.py` (training positions from self-play). (ME-537, ME-540, ME-541, ME-546)
- The engine check narrows a wrong perft count down to the missing or illegal move. (ME-538)
- `--json` on the commands (not `quiet.py`), and a GitHub Action (`action.yml`). (ME-542, ME-543)

## 0.8.0 (2026-12-27)

- New: `mcp/benchlab_mcp.py`, an MCP server: an AI assistant can list matches, read their state and the
  results, preview an SPRT and, with `--allow-control`, start, stop and resume matches. (ME-518)

## 0.7.1 (2026-12-27)

Findings of the test of 0.6.0 on macOS.

- Page: an Elo range also when every game pair ended alike; older runs can be chosen for a replay
  without loading the archive; tables fit better on a phone. (ME-525)
- `history.py series` no longer stops when one version wins every game. (ME-525)
- `sprt.py`: an LLR that cannot be computed is said so; `resume` shows the error of fastchess;
  `preview --nelo` also takes several values at once. (ME-525)

## 0.7.0 (2026-12-27)

- New: dashboards on `/dashboard` of the spectator page: overview, running SPRT (LLR curve to the
  bounds and a rough forecast), SPSA (how each parameter settles), engine health (speed, depth,
  time forfeits, crashes per test) and results against other engines. (ME-519, ME-520, ME-521, ME-522, ME-523)

## 0.6.0 (2026-12-27)

- New: `history/history.py series` measures the Elo from version to version (shown on the spectator
  page), `bisect` finds the first bad commit with a match or your own check. (ME-500)
- New: `spsa/bayes.py` optimizes one to three UCI options with a Gaussian process. (ME-501)
- New: `tune/positions.py` collects tuning positions from played games. (ME-502)
- With a fastchess that has `-events` (1.8 or newer) the live boards are read from `events.ndjson`
  and `fastchess.log` stays small. (ME-503)

## 0.5.0 (2026-12-27)

- `check.py` also compares perft node counts with published values (`go perft` or `perft`,
  `--perft-depth`) and stresses the engine with broken input, very short time, immediate stop, the
  smallest hash and a 400 move game (`--no-stress`). It now runs without fastchess too. (ME-504, ME-505)
- New: `epd/epd.py` runs EPD test suites (`bm`, `am`) and keeps the history per version; the
  spectator page shows it. (ME-496)
- New: `bench/parallel.py` measures how much `bench` slows down with several runs at once and
  recommends a `--concurrency`. (ME-495)

## 0.4.0 (2026-12-27)

- `sprt.py`: matches with a fixed number of games (`--games`), against other engines and as a
  gauntlet (`--opponent`), fixed nodes or depth (`--nodes`, `--depth`), openings from PGN
  (`--openings`, `--plies`), Syzygy adjudication (`--tb`), repetition of a passed test at a long time
  control (`--ltc`), `preview` of games and duration, latency and smallest time left. (ME-491, ME-492, ME-493, ME-494, ME-497, ME-498, ME-499)
- The spectator page shows results per opponent, latency, time left and the new conditions. (ME-491, ME-499)

## 0.3.0 (2026-12-27)

- New: `check/check.py` checks protocol, options and time handling of an engine with
  `fastchess --compliance` and, if installed, qapla-engine-tester (`[paths] qapla`). (ME-488)
- `sprt.py start` runs `bench` on both programs, records and shows the node counts, and can require
  them (`--new-bench`, `--base-bench`, `--no-bench`). (ME-489)
- `spsa.py`: openings from an EPD file (`--openings`) instead of 12 fixed lines, adjudication like
  the SPRT match, `--time-margin`; time losses, crashes and illegal moves are counted and reported,
  and a hanging or crashing engine no longer ends the tuning. (ME-490)

## 0.2.1 (2026-12-27)

Findings of the first test on macOS.

- The spectator page starts at once; on macOS it took about 35 seconds because the name of the
  computer was looked up. (ME-509)
- Ordo could loop forever on games that only one side won. Programs without a finite rating are
  left out, and Ordo ends with the server. (ME-509)
- Installation guide: command to build Ordo on macOS, the macOS question about the local network. (ME-509)

## No new version (2026-12-27)

- Comparison of test frameworks: Banksia (command line tool behind BanksiaGUI) added (ME-506).

## 0.2.0 (2026-12-27)

- `tools/build_wiki.py` builds the GitHub wiki from the documentation; the installation guide
  names the clone address. (ME-487)
- The spectator page is in English or German: button on the page, `?lang=`, `[project] language`
  in `benchlab.ini`, otherwise the language of the browser. The API takes `?lang=en`. (ME-484)
- Times are shown in the time zone of the viewing device instead of fixed German time. (ME-484)

## 0.1.2 (2026-12-27)

Documentation only.

- Help (English and German) explains what the tests are for, SPRT, SPSA, speed measurement and the
  self-tests; README has a short version. (ME-482)

## 0.1.1 (2026-12-27)

Documentation only, no change in behaviour.

- Help rewritten and now also in German (`help_de.md`): all functions, every section of the
  spectator page, all options, the queue file and `benchlab.ini`, troubleshooting. (ME-481)
- Installation guide with more detail, including Ordo, now in two files (`INSTALL.md`, `INSTALL_de.md`). (ME-481)
- README: overview of the functions and known limits. (ME-481)
- Requirements extended and translated into English. (ME-481)
- `queue.example.json` shows fields that are actually read. (ME-481)

## 0.1.0 (2026-12-26)

- First version, taken from the test tools of SiCE and made independent of one engine and one computer. (ME-472)
