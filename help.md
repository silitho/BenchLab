# Help / Hilfe

Every tool lists its options with `--help`. Jedes Werkzeug zeigt seine Optionen mit `--help`.

## SPRT: `sprt/sprt.py`

    sprt.py start --new A --base B [--name N] [--test gain|small|noloss] [--tc 6+0.06] [--max-games N]
    sprt.py status|stop|resume [run folder]

Runs are stored in `runs/` below the current folder (`[paths] runs`). Exit code of `status`:
0 passed, 1 failed, 2 not usable (crash, hang, illegal move), 3 no decision yet.
Call it from the folder that holds `benchlab.ini`, or pass `--config` before the command.

Die Läufe liegen in `runs/` unter dem aktuellen Ordner. Rückgabewert von `status`: 0 bestanden,
1 nicht bestanden, 2 nicht verwertbar, 3 noch keine Entscheidung.

## Spectator page / Zuschauerseite: `watch/server.py --root <folder>`

It finds runs up to four levels below the folder. `--queue` adds planned tests from a JSON file
(`watch/queue.example.json`), `--cache` keeps the figures of old matches. A queue entry without a
folder finds its run by a ticket number such as `ABC-12` in the title (`[project] ticket_pattern`).
With a [lichess-bot](https://github.com/lichess-bot-devs/lichess-bot) set `[bot] account`, `log`
and `pgn` to see its current game; without one the section is hidden.

## Tuning / Abstimmung: `spsa/spsa.py`

    spsa.py --engine E [--params-file constants.txt] --iterations 2000 --pairs 4 --state state.json

The state file continues an interrupted run. Die Zustandsdatei setzt einen Lauf fort.
The engine is started without `[engine] args`.

## Speed measurement / Tempomessung: `bench/quiet.py`

    quiet.py --root <folder> -- ./engine bench

It asks `[bot] idle_command` until it succeeds, runs `quiet_command`, measures and always runs
`restore_command`. Stop running matches yourself; it does not do that.
Laufende Matches hält es nicht an.
