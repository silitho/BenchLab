# BenchLab und Crucible im Vergleich

Stand: 31.12.2026. Ergänzung zum [Vergleich aller Werkzeuge](COMPETITORS.md). Die Vorschläge sind noch nicht freigegeben.

BenchLab zeigt deutlich mehr. Crucible ist dort besser, wo es um den einzelnen Commit geht: Verlauf zum Anklicken, Diff, Rückschritt-Suche und Release-Prüfung im Browser. Verglichen sind BenchLab 0.40.9 und Crucible 0.1.2 (10.07.2026), anhand von Quellcode, Doku und Dashboard-Bildern. Crucible lief dabei nicht.

## Dashboards

Crucible hat eine dunkle Seite mit acht Reitern. BenchLab hat eine Zuschauerseite und ein Dashboard, auf Deutsch und Englisch. Bilder von Crucible: [Übersicht](https://github.com/sb2bg/crucible/blob/main/assets/overview.png), [Jobs](https://github.com/sb2bg/crucible/blob/main/assets/jobs.png), [Experimente](https://github.com/sb2bg/crucible/blob/main/assets/experiments.png).

| Ansicht | Crucible | BenchLab | Vorn |
| --- | --- | --- | --- |
| Kopfzeile | Verbindung, Laufzeit, laufende und wartende Jobs, Partien je Minute, immer sichtbar | Version, Sprache, Umschalter Schach und Go; Partien je Minute erst beim Test | Crucible |
| Übersicht | 6 Zähler, Elo-Kurve je Engine, Engines mit Repo und Build-Befehl | Aktuelle Elo, laufender Test mit LLR und Prognose, Gewinne und Rückschritte, Warteschlange, Rechnerlast | BenchLab |
| Elo-Verlauf | Jeder Commit gegen seinen Vorgänger, Fehlerband, Releases markiert, Tooltip, Klick öffnet den Commit | Aufsummierte Versionen mit Tabelle; kein Fehlerband, kein Tooltip, kein Klick | Crucible |
| Testliste | Jobs-Tabelle: Status, Commits, W/D/L, Elo, Urteil, Alter, Vergleichen und Abbrechen | Liste aller Tests mit LLR-Balken, Suche, Filter; Warteschlange mit Restzeit | BenchLab |
| Einzelner Test | Nur die Zeile und der Commit-Vergleich | LLR- und Elo-Kurve, Partiepaare, Zeit und Tiefe je Zug, Fehler der Engine | BenchLab |
| Commit ansehen | Seitenfenster: Nachricht, Autor, Vorgänger, Diff mit Patch, zugehörige Tests | Link zum Vergleich im Repository (Zuschauerseite) | Crucible |
| Experimente | Eigener Reiter je Zweig `exp/*` gegen main | Keine Trennung nach Zweigen | Crucible |
| Rückschritt-Suche | Reiter mit Punktreihe: gut, schlecht, unklar, Verursacher | Nur Kommandozeile (`history.py bisect`) | Crucible |
| Release-Prüfung | Formular und Ergebnis Pass, Fail oder Tie | Gauntlet und Gegner-Tabelle, aber kein Urteil Kandidat gegen Vorgänger | Crucible |
| Trainingsdaten | Läufe, Stellungen, Suchtiefen | Nicht auf der Seite | Crucible |
| Verwalten | Engine anlegen, Test und Suche starten, alles als JSON laden | Vorhandene Läufe starten, anhalten, zurücksetzen, löschen; PGN laden | Crucible |
| Live-Partien, Nachspielen | Nicht vorhanden | Bretter mit Uhren, Nachspielen mit beiden Bewertungen | BenchLab |
| SPSA, Bayes, Turniere, Rangliste, Lichess-Bot, Eröffnungen, Protokoll, Go | Nicht vorhanden | Vorhanden | BenchLab |

## Vorschläge für BenchLab

Die ersten drei bringen am meisten, weil BenchLab die Daten dafür schon hat. Der Aufwand ist geschätzt.

| Nr. | Vorschlag | Aufwand |
| --- | --- | --- |
| 1 | Diagramme mit Tooltip (Name, Elo ± Fehler, Partien) und Klick zum Test | klein bis mittel |
| 2 | Versionskurve mit Fehlerband und markierten Releases, wahlweise Elo je Schritt statt Summe | klein |
| 3 | Rückschritt-Suche auf der Seite zeigen: getestete Commits, gut oder schlecht, Verursacher | klein bis mittel |
| 4 | Release-Prüfung: Kandidat und Vorgänger gegen dieselben Gegner, Urteil bestanden oder nicht | mittel |
| 5 | Commit-Ansicht im Dashboard: Nachricht, geänderte Dateien, alle Tests dazu | mittel |
| 6 | Repository beobachten und neue Commits selbst in die Warteschlange stellen | groß |
| 7 | Zweige `exp/*` getrennt gegen main zeigen (setzt 6 voraus) | mittel |

Nicht übernehmen würde ich das Anlegen von Engines mit Build-Befehl im Browser. Damit könnte jeder mit dem Token beliebige Befehle auf dem Testrechner starten.

## Testverfahren

Crucible nimmt wenig Handarbeit ab, BenchLab misst breiter.

| Punkt | Crucible | BenchLab |
| --- | --- | --- |
| Auslöser | Baut und testet jeden neuen Commit selbst, ältere im Hintergrund | Tests werden angelegt, die Warteschlange arbeitet sie ab |
| SPRT | Eigenes Modell über Sieg, Remis, Niederlage | fastchess mit Partiepaaren |
| Gleiche Programme | Merkt sich einen Fingerabdruck je Build und zeigt übersprungene Commits | Prüft vor dem Match die `bench`-Zahl |
| Eröffnungen | EPD | EPD und PGN |
| Leerlauf | Erzeugt nebenbei Trainingsdaten | Trainingsdaten als eigener Lauf |
| Plattformen | Linux, macOS, Windows, Docker | Linux, macOS; Windows nur über WSL2, ungetestet |

Letzte Version von Crucible ist 0.1.2 vom 10.07.2026. Quellen: [Repository](https://github.com/sb2bg/crucible), [Doku](https://sb2bg.github.io/crucible/), [BenchLab-Anforderungen](SPEC.md). Die Doku-Seite selbst war gesperrt; gelesen wurden ihre Quelldateien im Repository.
