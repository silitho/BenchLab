# Chess BenchLab Hilfe

[English](help.md) · [Installation](INSTALL_de.md)

- [Der Testordner](#der-testordner)
- [SPRT-Matches](#sprt-matches)
- [Zuschauerseite](#zuschauerseite)
- [Warteschlangendatei](#warteschlangendatei)
- [Parameter-Abstimmung](#parameter-abstimmung)
- [Tempomessung](#tempomessung)
- [Einstellungsdatei benchlab.ini](#einstellungsdatei-benchlabini)
- [Fehlersuche](#fehlersuche)

Jedes Werkzeug zeigt seine Optionen mit `--help`. `~/chess-benchlab` steht unten für den geklonten
Ordner; `sprt.py` steht für `python3 ~/chess-benchlab/sprt/sprt.py`, die anderen entsprechend.

## Der Testordner

Ein Ordner enthält die Einstellungen (`benchlab.ini`), die Läufe (`runs/`) und alles, was deine
Tests sonst schreiben. Rufe `sprt.py` von dort auf und gib ihn der Seite mit `--root`.

## SPRT-Matches

Ein sequenzieller Test (SPRT) spielt, bis das Ergebnis klar ist, statt eine feste Partienzahl zu
spielen. Er entscheidet in normalisierten Elo zwischen H0 „der Unterschied ist `elo0`“ und H1 „der
Unterschied ist `elo1`“. Der LLR wandert auf eine von zwei Grenzen zu; die obere nimmt die Änderung
an, die untere lehnt sie ab.

    sprt.py [--config DATEI] start --new PROGRAMM --base PROGRAMM [Optionen]
    sprt.py status [Laufordner]
    sprt.py stop   [Laufordner]
    sprt.py resume [Laufordner] [--max-games N] [--concurrency N] [--wait]

Ohne Laufordner ist der neueste Lauf gemeint. `--config` steht vor dem Befehl.

| Option von `start` | Vorgabe | Bedeutung |
| :-- | :-- | :-- |
| `--new`, `--base` | Pflicht | Programm mit und ohne Änderung |
| `--name` | `sprt` | Name des Laufordners: Buchstaben, Ziffern, `.`, `_`, `-` |
| `--test` | `gain` | `gain` = [0, 10], `small` = [0, 5], `noloss` = [-10, 0] |
| `--elo0`, `--elo1` | aus `--test` | eigene Grenzen; beide angeben, `elo0` kleiner |
| `--alpha` | 0,05 (`0.05`) | Risiko, eine nutzlose Änderung anzunehmen (zwischen 0 und 0,5) |
| `--beta` | 0,05 (`0.05`) | Risiko, eine gute Änderung abzulehnen (zwischen 0 und 0,5) |
| `--tc` | `6+0.06` | Sekunden je Partie + Zuschlag je Zug |
| `--max-games` | 20000 | ohne Entscheidung aufhören nach so vielen Partien |
| `--concurrency` | schnelle Kerne | gleichzeitige Partien (wo die unbekannt sind: die halbe Kernzahl) |
| `--hash` | 16 | UCI-Option `Hash` in MB |
| `--threads` | 1 | UCI-Option `Threads` |
| `--option NAME=WERT` | | UCI-Option für beide, mehrfach möglich |
| `--new-option`, `--base-option` | | UCI-Option für eine Seite, mehrfach möglich |
| `--openings` | `sprt/openings.epd` | EPD-Datei mit Startstellungen |
| `--no-adjudication` | aus | jede Partie zu Ende spielen |
| `--title`, `--text` | | Name und Beschreibung auf der Seite |
| `--new-rev`, `--base-rev` | Git-Stand beim Programm | Commit je Fassung, für den Vergleichslink |
| `--no-live` | aus | Engines nicht mitprotokollieren; dann keine Live-Bretter |
| `--fastchess` | ini, dann `PATH` | das fastchess-Programm |
| `--wait` | aus | im Vordergrund bis zum Ende bleiben; Strg+C hält das Match an |
| `--dry-run` | aus | nur den Laufordner vorbereiten; später mit `resume` starten |

Jede Eröffnung wird zweimal mit vertauschten Farben gespielt. Wenn nicht abgeschaltet, wird eine
Partie als verloren gewertet, wenn beide Engines 3 Züge lang 6 Bauern oder mehr sehen, und als
Remis nach Zug 40, wenn die Bewertung 8 Züge lang höchstens 0,10 Bauern abweicht. `openings.epd`
enthält 5000 Stellungen; `--openings ~/chess-benchlab/sprt/rook_endgames.epd` prüft
Turmendspiele mit 1079 Stellungen.

Das Match läuft abgekoppelt weiter, auch wenn das Terminal zugeht. Unter macOS schläft der Rechner
solange nicht ein. `stop` lässt fastchess die Ergebnisse speichern, `resume` macht weiter.

**Ergebnis von `status`** (auch Rückgabewert, ebenso bei `--wait`):

| Wert | Bedeutung |
| :-- | :-- |
| 0 | bestanden: H1 angenommen |
| 1 | nicht bestanden: H0 angenommen |
| 2 | nicht verwertbar: Partien durch Absturz, Hänger oder illegalen Zug beendet, oder ein Fehler |
| 3 | keine Entscheidung: läuft noch, angehalten oder Partiegrenze erreicht |

Zeitüberschreitungen werden genannt, machen den Lauf aber nicht unverwertbar.

**Dateien eines Laufs** (`runs/<name>_<Datum>_<Zeit>/`): `engine-new`, `engine-base` (Kopien, du
kannst also währenddessen neu bauen), `run.json`, `state.json` (Einstellungen und Stand von
fastchess), `games.pgn`, `output.txt` (Ausgabe von fastchess), `fastchess.log` (etwa 1 MB je
Partie, nach dem Lauf löschbar), `pid`, `summary.txt`.

## Zuschauerseite

    server.py --root <Testordner> [Optionen]

| Option | Vorgabe | Bedeutung |
| :-- | :-- | :-- |
| `--root` | Pflicht | der Testordner |
| `--port` | 8765 | Port der Seite |
| `--config` | `<root>/benchlab.ini` | Einstellungsdatei |
| `--queue` | | JSON-Datei mit geplanten Tests, siehe [Warteschlangendatei](#warteschlangendatei) |
| `--cache` | | Datei mit den Zahlen alter Matches, das Archiv lädt dann schneller |
| `--ordo` | ini, `PATH`, `<root>/tools/Ordo/ordo` | Ordo für die Rangliste |
| `--bot-log` | `<root>/lichess/lichess-bot/lichess_bot_auto_logs/lichess-bot.log` | Protokoll von lichess-bot |
| `--bot-pgn` | `<root>/lichess/games.pgn` | beendete Partien des Bots |

Die Seite erneuert sich etwa alle 3 Sekunden. Sie liest nur Dateien und startet keine Engine
(Ordo ist das einzige Programm, das sie ausführt). Sie antwortet nur privaten Netzen.

**Welche Matches gefunden werden:** Ordner bis vier Ebenen unter `--root` mit `games.pgn` +
`output.txt` (`sprt.py`) oder `match.pgn` + `match.log` (eigenes fastchess-Skript). Ordner namens
`build`, `src`, `external`, `docs`, `tests`, `tools`, `web`, `website`, `lichess`, `syzygy`,
`vibe-logs` und versteckte Ordner werden übergangen. Läufe mit `fehlstart` im Namen fehlen in
Listen und Zahlen; Läufe mit `spsa` im Namen gelten als Abstimmung, nicht als Test.

Für Live-Bretter eines eigenen Skripts fastchess mit
`-log file=<Ordner>/live.log level=trace engine=true realtime=true` aufrufen.

### Abschnitte der Seite

| Überschrift | Inhalt |
| :-- | :-- |
| Laufende Partie auf Lichess | laufende oder letzte Partie deines Bots: Brett, Uhren, Bewertung, Tiefe, Knoten, erwartete Zugfolge, Bewertungskurve. Ohne Bot-Dateien ausgeblendet |
| Testpartien | laufende Matches und bis zu 3 weitere, die sich in den letzten 3 Tagen geändert haben |
| Parameter-Abstimmung | laufende Abstimmungen und die zuletzt beendete, je Konstante eine Kurve |
| Fortschritt | alle gespeicherten SPRT-Tests mit Elo und Ergebnis, Summe der angenommenen Änderungen, Rangliste |
| Der Testrechner | Last, Kerne, Arbeitsspeicher, Rechenzeit von Testpartien, Bot, Seite und allem anderen |
| Archiv | alle Matches im Ordner; „Archiv laden“ drücken, dann auf einen Namen zum Öffnen |
| Partie nachspielen | beendete Partie nachspielen; Pfeiltasten oder die vier Knöpfe; PGN-Download |
| Warteschlange | geplante, laufende und beendete Tests mit Zeiten |

**Eine Testkarte** zeigt Partien, Siege, Remis und Niederlagen der neuen Fassung, Elo und nElo mit
95-%-Bereich, den LLR-Balken zwischen „abgelehnt“ und „angenommen“, eine Hochrechnung und eine rote
Warnung bei Zeitüberschreitungen, Abstürzen, Hängern oder illegalen Zügen. „Auffällige Partien“
nennt sehenswerte Partien (klarer Vorteil nicht gewonnen, oder ein Bewertungssprung); ein Klick
spielt sie ab diesem Zug nach. „Mehr Zahlen“ ergänzt Partien je Minute, voraussichtliches Ende,
LOS, Remisquote, Partiepaare, Elo- und LLR-Verlauf, Tiefe und Tempo je Fassung, Testbedingungen,
den Vergleichslink, Ergebnisse nach Farbe und Eröffnung, wie Partien endeten und die Partielänge.

**Großbild** zeigt eine laufende Partie groß und wechselt alle 20 Sekunden. „Partie festhalten“
behält die aktuelle, „Nächste“ schaltet weiter, Escape schließt.

**Rangliste:** höchstens alle 10 Minuten neu berechnet und nicht während einer Tempomessung. Das
älteste Programm steht auf 0. Nur Programme mit gemeinsamen Gegnern erscheinen; Läufe ohne
`run.json`, deren Spieler nur `new` und `base` heißen, bleiben außen vor. Verschiedene
Bedenkzeiten machen den Vergleich grob.

**„Keine Verbindung“** heißt, der Browser erreicht den Server nicht.

**Lichess-Bot:** nutzt das Debug-Protokoll von
[lichess-bot](https://github.com/lichess-bot-devs/lichess-bot). `[bot] account` auf den
Benutzernamen des Bots setzen, damit die Seite seine Farbe kennt.

## Warteschlangendatei

Vorbereitete (`--dry-run`), laufende und in den letzten 24 Stunden beendete Läufe erscheinen von
selbst. Eine JSON-Datei ergänzt geplante Tests und Notizen (`watch/queue.example.json`):
`{"items": [ {...}, {...} ]}`, in der gewünschten Reihenfolge.

| Feld | Bedeutung |
| :-- | :-- |
| `title`, `text` | Name und Beschreibung |
| `folder` | Laufordner relativ zu `--root`, etwa `runs/lmr_20261226_120000` |
| `done`, `actual_minutes` | Eintrag ohne Ordner als erledigt markieren |
| `note` | zusätzliche Zeile unter dem Eintrag |
| `code` | `{"base": "<Commit>", "new": "<Commit>"}` für den Vergleichslink |
| `plan` | `games`, `tc`, `concurrency`, `sprt` (true/false), `adjudication` (true/false) für eine Schätzung; `minutes` für eine selbst gesetzte Dauer; `"kind": "bench"` für eine Tempomessung |
| `assumption` | Text, der an die Begründung der Schätzung angehängt wird |
| `not_before` | wenn gesetzt, heißt der Start „frühestens“ (der Wert selbst wird nicht ausgewertet) |

Ein Eintrag ohne `folder` findet seinen Lauf über eine Ticketnummer wie `ABC-12` in beiden Titeln.
Schätzungen stammen aus dem Tempo früherer Läufe und sind als solche gekennzeichnet.

## Parameter-Abstimmung

SPSA lässt zwei Kopien der Engine, deren Konstanten in entgegengesetzte Richtungen verschoben sind,
Partiepaare spielen und rückt die Konstanten zum Sieger hin. Es braucht `python-chess` und nutzt
weder fastchess noch `benchlab.ini`.

Die Engine muss jede Konstante als UCI-Option vom Typ `spin` anbieten. Sie nennt sie beim Start mit
dem Argument `tune`, oder du schreibst sie in eine Datei, eine je Zeile:

    name, int, value, min, max, c_end, r_end
    Margin, int, 50, 0, 100, 5, 0.002

`c_end` ist die Größe der Verschiebung am Ende, `r_end` die Lernrate am Ende.

    venv/bin/python spsa/spsa.py --engine ./engine --iterations 2000 --pairs 4 --state my.json > tuning.log

| Option | Vorgabe | Bedeutung |
| :-- | :-- | :-- |
| `--engine` | Pflicht | die Engine |
| `--iterations` | 1000 | Zahl der Schritte |
| `--pairs` | 2 | Partiepaare je Schritt |
| `--tc` | `5+0.05` | Bedenkzeit |
| `--concurrency` | Kerne minus 1 | gleichzeitige Partien |
| `--hash` | 16 | `Hash` in MB; `Threads` ist 1 |
| `--params` | alle | Auswahl, durch Komma getrennt |
| `--params-file` | | Konstanten aus einer Datei |
| `--state` | `spsa_state.json` | Zwischenstand; mit derselben Datei erneut starten setzt fort |
| `--alpha`, `--gamma`, `--A-ratio` | 0.602, 0.101, 0.1 | SPSA-Konstanten; ohne Grund nicht ändern |

Gibt es die Zustandsdatei schon, werden `--params` und `--params-file` nicht beachtet. Eröffnungen
sind 12 feste kurze Zugfolgen; nach Zug 250 ist die Partie Remis. Am Ende stehen die Werte als
`setoption`-Zeilen da. Die Seite zeigt die Kurven, wenn die Ausgabe in eine `.log`-, `.txt`- oder
`.out`-Datei unter dem Testordner geht.

## Tempomessung

    quiet.py --root <Testordner> [--max-wait MINUTEN] [--poll SEKUNDEN] -- ./engine bench

1. fragt alle `--poll` Sekunden (10) `[bot] idle_command`, bis er gelingt, höchstens `--max-wait`
   Minuten (30);
2. führt `quiet_command` aus;
3. führt deine Messung im aktuellen Ordner aus;
4. führt immer `restore_command` aus, auch nach einem Fehler oder Strg+C.

Die drei Befehle laufen in einer Shell im Ordner der `benchlab.ini`. Jeder darf leer sein;
`quiet_command` und `restore_command` gehören zusammen. `--config` nennt eine andere
Einstellungsdatei. Rückgabewert ist der der Messung, 2, wenn sie nicht laufen konnte oder das
Wiederherstellen scheiterte. Laufende Matches werden nicht angehalten, das machst du selbst.

## Einstellungsdatei benchlab.ini

Es gilt die erste von diesen: `--config DATEI`, die Umgebungsvariable `BENCHLAB_CONFIG`,
`benchlab.ini` im Testordner (`sprt.py`: der aktuelle Ordner; Seite und `quiet.py`: `--root`).

Regeln:

- INI-Format: `[abschnitt]`, dann `schlüssel = wert`. Zeilen mit `#` oder `;` am Anfang sind
  Kommentare. Ein Kommentar hinter einem Wert gehört zum Wert.
- Jeder Abschnitt und Schlüssel ist freiwillig. Ein unbekannter ist ein Fehler, so fallen
  Tippfehler auf.
- Relative Pfade gelten ab dem Ordner der Datei; `~` ist dein Benutzerordner.
- Muster sind reguläre Ausdrücke von Python.
- Optionen auf der Kommandozeile gehen vor.

| Abschnitt und Schlüssel | Vorgabe | Genutzt von | Bedeutung |
| :-- | :-- | :-- | :-- |
| `[project] name` | `Engine` | Seite | Name deiner Engine |
| `[project] repository_url` | leer | Seite | für Vergleichslinks, `<url>/compare/a...b` wie bei GitHub |
| `[project] ticket_pattern` | `(?<![a-z])[a-z]{2,5}-\d{2,5}` | Seite | Ticketnummern in Titeln, Groß/klein egal |
| `[engine] args` | leer | `sprt.py` | Argumente, mit denen beide Engines starten |
| `[engine] process_pattern` | `(fastchess\|engine-(new\|base))$` | Seite | Programmnamen, die in der CPU-Anzeige als Testpartien zählen |
| `[engine] measure_pattern` | `^\S+ (\S+ )*bench\b` | Seite | Kommandozeile, die „Tempomessung läuft“ bedeutet |
| `[paths] fastchess` | leer | `sprt.py` | fastchess-Programm |
| `[paths] ordo` | leer | Seite | Ordo-Programm |
| `[paths] openings` | leer | `sprt.py` | EPD-Datei statt `sprt/openings.epd` |
| `[paths] runs` | leer | `sprt.py` | Ordner für Läufe statt `runs/` unter dem aktuellen Ordner |
| `[bot] account` | leer | Seite | Benutzername des Lichess-Bots |
| `[bot] log` | leer | Seite | Protokoll von lichess-bot |
| `[bot] pgn` | leer | Seite | beendete Partien des Bots |
| `[bot] process_pattern` | `/lichess-bot/` | Seite | Kommandozeilen, die als Bot zählen |
| `[bot] idle_command` | leer | `quiet.py` | gelingt, wenn nichts gespielt wird |
| `[bot] quiet_command` | leer | `quiet.py` | hält andere Rechenlast an oder drosselt sie |
| `[bot] restore_command` | leer | `quiet.py` | stellt sie wieder her |

Die Seite findet Läufe nur unter `--root`, lass `[paths] runs` also im Testordner.

Beispiel:

    [project]
    name = MeineEngine
    repository_url = https://github.com/du/meineengine

    [engine]
    args = --no-ini

    [paths]
    fastchess = ~/fastchess/fastchess
    ordo = ~/Ordo/ordo

    [bot]
    account = MeinEngineBot
    idle_command = ./bot-frei.sh
    quiet_command = ./bot-pause.sh
    restore_command = ./bot-weiter.sh

Die drei Skripte schreibst du selbst.

## Fehlersuche

| Problem | Abhilfe |
| :-- | :-- |
| `fastchess not found` | `--fastchess` oder `[paths] fastchess` setzen |
| `engine does not answer` / `no 'id name'` | prüfen, ob das Programm eine UCI-Engine ist, und `[engine] args` |
| Lauf ist `NOT USABLE` | in `output.txt` nach „disconnect“, „stall“ oder „illegal“ suchen |
| ein Lauf fehlt auf der Seite | er muss unter `--root` liegen, nicht in einem übergangenen Ordner, und eine beendete Partie oder ein junges `run.json` haben |
| keine Live-Bretter | Lauf mit `--no-live` gestartet, oder deinem Skript fehlt die Option `-log` |
| keine Rangliste | Ordo nicht gefunden, weniger als zwei Programme, oder nach einer Änderung sind noch keine 10 Minuten um |
| Seite von anderem Gerät nicht erreichbar | gleiches Netz? Firewall? mit der IP-Adresse versuchen |
| `spsa.py needs python-chess` | das Python aus dem `venv` nehmen |
