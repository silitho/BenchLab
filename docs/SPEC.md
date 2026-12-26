# Requirements

Tests in `tests/` are written against these statements and name them.

## Configuration (CFG)
- CFG-1 Every key of `benchlab.ini` is optional; without the file the defaults apply.
- CFG-2 An unknown section or key, an invalid pattern or a named file that does not exist is an error.
- CFG-3 Relative paths are relative to the folder of the file.

## SPRT matches (SPRT)
- SPRT-1 `start` creates its own run folder with copies of both programs.
- SPRT-2 `start` refuses a time control that is not `seconds+increment`, bounds that are not ordered,
  and missing files.
- SPRT-3 The engine arguments of the configuration are used for both engines.
- SPRT-4 Exit code of `status`: 0 passed, 1 failed, 2 not usable (crash, hang, illegal move),
  3 no decision.

## Spectator page (PAGE)
- PAGE-1 The page shows the runs found below the test folder, with games and results.
- PAGE-2 The project name of the configuration appears on the page; it is escaped.
- PAGE-3 The server only reads; it answers requests from private networks only.
- PAGE-4 Without a bot log and bot games the bot section is hidden.
- PAGE-5 A queue entry finds its run by folder name or by ticket number.

## Speed measurement (QUIET)
- QUIET-1 The measurement starts only when `idle_command` succeeds.
- QUIET-2 `restore_command` runs after the measurement, also when the measurement fails.
- QUIET-3 If `quiet_command` fails, nothing is measured.
- QUIET-4 `quiet_command` without `restore_command` is refused.
- QUIET-5 The exit code is that of the measurement.

## Tuning (SPSA)
- SPSA-1 The constants come from the engine's `tune` output or from `--params-file`.
- SPSA-2 A run continues from its state file.

## Spectator page in detail (German)

`watch/server.py` zeigt im Heimnetz, was ein Testrechner tut. Die Anforderungen gelten für Matches beliebiger UCI-Engines mit fastchess; der Name der Engine und des Bots kommen aus `benchlab.ini`. Geprüft mit `tests/test_watch_page.py` an einem nachgestellten Testordner; Oberfläche zusätzlich im Browser, wenn Playwright vorhanden ist.

| ID | Anforderung | Akzeptanzkriterium |
|---|---|---|
| WATCH-01 | **Server:** `server.py --root <Testordner> --port <n>` liefert die Seite und ihre Daten. Er nimmt nur Anfragen aus privaten Netzen und vom eigenen Rechner an, liest den Testordner nur und startet keine Engine. Die Seite lädt nichts von fremden Rechnern. | Seite und Daten mit Status 200, unbekannte Adresse 404. Öffentliche Adressen werden abgewiesen, private nicht. Testordner nach allen Abfragen unverändert. |
| WATCH-02 | **Matches:** Matches im Testordner werden von allein gefunden (Ordner mit `games.pgn` und `output.txt` oder `match.pgn` und `match.log`). Je Match: Partien, Siege, Remis, Niederlagen aus Sicht des neuen Programms, Remisquote, Partiepaare, Elo mit 95-%-Bereich, nElo, bei SPRT die Grenzen und der LLR, Bedingungen (Bedenkzeit, Optionen, Eröffnungen, gleichzeitige Partien), Ergebnisse nach Farbe und Eröffnung, wie die Partien endeten, Partielänge, Suchtiefe und Tempo je Programm. | Vier Partien mit 2 Siegen, 1 Remis, 1 Niederlage → genau diese Zahlen; Elo aus den Paaren; SPRT [0, 10], alpha und beta 0,05 → Grenzen −2,94 und 2,94. |
| WATCH-03 | **Warnungen und auffällige Partien:** Zeitüberschreitungen, Abstürze, Hänger und illegale Züge aus dem Protokoll von fastchess werden gezählt und dem Programm zugeordnet, auch wenn dessen Name Leerzeichen enthält. | Protokoll mit „White loses on time“ → eine Zeitüberschreitung bei der Weißen Engine dieser Partie, die Partie steht bei den auffälligen. Ohne Meldung: keine Warnung. |
| WATCH-04 | **Nachspielen und PGN:** Beendete Partien lassen sich Zug für Zug nachspielen, mit Bewertung aus Sicht von Weiß und Tiefe. Alle Partien eines Matches und jede einzeln lassen sich als PGN herunterladen. | Zug von Schwarz mit Kommentar `+0.50/12` → Bewertung −0,50. PGN-Antwort als Download mit allen bzw. genau einer Partie. Unbekanntes Match oder Partie → 404. |
| WATCH-05 | **Live-Bretter:** Solange fastchess läuft, zeigt die Seite aus dem mitgeschriebenen Protokoll je laufender Partie Stellung, letzten Zug, Uhren, Bewertung, Tiefe, Knoten je Sekunde und Variante. Ohne Protokoll nennt sie nur die laufenden Partien. | Nachgestellter Prozess und Protokoll → Stellung nach den Zügen, Uhren aus `wtime`/`btime`, Bewertung und Variante der rechnenden Seite. |
| WATCH-06 | **Warteschlange:** Vorbereitete, laufende und am letzten Tag beendete Läufe erscheinen von allein, mit Titel und Text des Laufs; eine JSON-Datei kann Einträge ergänzen. Offene Einträge haben eine als Schätzung gekennzeichnete Dauer, soweit ein früherer Lauf ein Tempo liefert. | Ein mit `--dry-run` vorbereiteter Lauf steht als `geplant` da, ein beendeter als `erledigt`, ein Eintrag der JSON-Datei ohne Ordner ebenfalls in der Liste. |
| WATCH-07 | **Abstimmung:** Aus der Ausgabe von `spsa/spsa.py` entstehen Iteration, Gesamtzahl und der Verlauf jedes Parameters. | Drei Zeilen `iteration k/n: …` → Iteration 3, je Parameter Anfangs- und aktueller Wert. |
| WATCH-08 | **Fortschritt und Archiv:** Alle SPRT-Tests, deren Partien noch da sind, stehen mit Elo und Ergebnis (angenommen, abgelehnt, ohne Entscheidung) in zeitlicher Folge da; das Archiv führt alle Matches. | LLR über der oberen Grenze → `angenommen`, unter der unteren → `abgelehnt`. |
| WATCH-09 | **Rangliste:** Ist Ordo vorhanden (`--ordo`), zeigt die Seite eine Rangliste aus den gespeicherten Partien; ohne Ordo fehlt sie, alles andere bleibt. | Nachgestelltes Ordo → Rangliste mit dessen Zahlen. |
| WATCH-10 | **Lichess-Bot:** Aus dem Protokoll von lichess-bot zeigt die Seite die laufende oder letzte Partie mit Stellung, Uhren, Seite des eigenen Bots und dessen Bewertung aus Sicht von Weiß, ohne eine Anfrage ins Netz. | Bot mit Schwarz, Bewertung +1,00 aus seiner Sicht → −1,00 auf der Kurve. |
| WATCH-11 | **Oberfläche:** Die Seite zeigt Matches mit ihren Zahlen, Warnungen, die Warteschlange, das Nachspielen und ein Großbild; fällt der Server aus, sagt sie das. | Im Browser: Titel und Partienzahl eines Matches, nachgespielte Partie, Großbild öffnet und schließt; Server beendet → Hinweis „Keine Verbindung“. |
