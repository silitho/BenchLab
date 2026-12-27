# Testframeworks für Schachengines im Vergleich

Stand: 27.12.2026 (BenchLab 0.8.0). Grundlage sind README, Dokumentation und teils Quelltext der Projekte;
„?“ heißt nicht geprüft.
Selbst ausprobiert (Linux, SiCE von `main`) wurden nur `fastchess --compliance`,
`qapla-engine-tester --test` und ein kurzer SPRT mit Banksia. Daraus abgeleitete Wünsche stehen in [FEATURE_Request.md](FEATURE_Request.md).

## Die Werkzeuge

### Testframeworks (Server, mehrere Rechner)

| Werkzeug | Lizenz | Kurz |
|---|---|---|
| [Fishtest](https://github.com/official-stockfish/fishtest) | im Repository nicht als eigene Datei gefunden | verteiltes Testsystem von Stockfish: Warteschlange, SPRT, SPSA |
| [OpenBench](https://github.com/AndyGrant/OpenBench) | GPL 3 | verteilt, für beliebige UCI-Engines, baut aus Git-Zweigen, auch Datagen |

### Testframeworks (ein Rechner)

| Werkzeug | Lizenz | Kurz |
|---|---|---|
| [Chess BenchLab](https://github.com/silitho/Chess-BenchLab) | GPL 3 | SPRT, SPSA, Tempomessung, Zuschauerseite mit Dashboards, KI-Anbindung |
| [qapla-engine-tester](https://github.com/Mangar2/qapla-engine-tester) | GPL 3 | Turniere, SPRT, SPSA, CLOP, EPD, Verhaltensprüfung der Engine |
| [Crucible](https://github.com/sb2bg/crucible) | GPL 3 | testet jeden Git-Commit gegen den Vorgänger, Elo-Verlauf |
| [mache](https://pypi.org/project/mache/) | MIT | Matches auf GitHub Actions, Alpha-Stand |

### Weitere Testwerkzeuge (bei der zweiten Suche am 27.12.2026 gefunden)

| Werkzeug | Lizenz | Kurz |
|---|---|---|
| [Colosseum CLI](https://github.com/maelic13/colosseum-cli) | GPL 3 | Matches, SPRT, SPSA, Turniere, Tempomessung und Engine-Prüfung mit eigener Partiesteuerung; Windows, Linux, macOS |
| [Zugbench](https://github.com/iman-zamani/zugbench) | GPL 2 | Desktop-Oberfläche und CLI: SPRT, Perft-Eingrenzung, UCI-Prüfung, Elo-Schätzung aus Stellungen, GitHub Action |
| [Maui](https://github.com/lewismj/maui) | GPL 3 | Oberfläche im Browser: SPRT, SPSA, Gauntlet, Live-Bretter, auch mehrere Rechner; Windows und Linux |
| [EngineBattle](https://github.com/lepned/EngineBattle) | GPL 3 | Turniere, SPRT, Bayes-Tuning, Puzzletests, Web-Oberfläche, Lichess-Bot; stark auch für neuronale Engines |

Kleinere oder noch unfertige Funde, nicht verglichen: [bwawa](https://github.com/looak/bwawa) (zeigt laufende
fastchess-Matches im Browser, früher Stand), [Sparc](https://github.com/LarsAur/Sparc) (SPSA-Tuner),
[arbiter](https://github.com/raklaptudirm/arbiter) (Engine-Verwaltung und Turniere),
[Bencher](https://github.com/DanSamek/Bencher) (verteilt, Studienarbeit),
[FindingChess](https://github.com/TheBlackPlague/FindingChess) (verteilt, für StockDory),
[fastchess-gui](https://chessengines.blogspot.com/2026/10/fastchess-gui-chess-engine-tournament.html) (kleine
Oberfläche zu fastchess) und [Caïssa Engine Lab](https://talkchess.com/viewtopic.php?p=998264) (im TalkChess
vorgestellt, noch nicht veröffentlicht).

### Partieverwalter (spielen die Partien)

| Werkzeug | Lizenz | Kurz |
|---|---|---|
| [fastchess](https://github.com/Disservin/fastchess) | MIT | von Chess BenchLab, OpenBench und Fishtest benutzt |
| [cutechess](https://github.com/cutechess/cutechess) | GPL 3 | CLI und grafische Oberfläche, UCI und XBoard |
| [Banksia](https://github.com/nguyenpham/Banksia) (Kommandozeile zu BanksiaGUI) | GPL 3 | Turniere und SPRT ohne Oberfläche, Optionen wie cutechess, auch Xiangqi; Version 4 |
| [c-chess-cli](https://github.com/lucasart/c-chess-cli) | GPL 3 | schlank, kann Trainingsdaten sammeln; letzter Commit Juli 2023 |
| [chess-engine-tester](https://github.com/dykstrom/chess-engine-tester) | Apache 2.0 | nur XBoard-Engines, für SiCE nicht nötig |

### Tuning und Wertungszahlen

| Werkzeug | Lizenz | Kurz |
|---|---|---|
| [weather-factory](https://github.com/jnlt3/weather-factory) | MIT | SPSA über fastchess oder cutechess |
| [chess-tuning-tools](https://github.com/kiudee/chess-tuning-tools) | Apache 2.0 | Bayes-Optimierung mit cutechess |
| [SiCE `tuner`](https://github.com/silitho/SiCE/tree/main/tools/tuner) | GPL 3 | Texel-Tuning der Bewertung, nur für SiCE |
| [Ordo](https://github.com/michiguel/Ordo) | GPL 3 | Rangliste aus PGN (von Chess BenchLab benutzt) |
| [BayesElo](https://www.remi-coulom.fr/Bayesian-Elo/) | ? | Rangliste aus PGN, nicht geprüft |

Grafische Oberflächen mit Turnierfunktion wie [BanksiaGUI](https://banksiagui.com) oder [Arena](http://www.playwitharena.de)
wurden nicht verglichen; die Kommandozeilenfassung Banksia steht oben
bei den Partieverwaltern.

## Feature-Vergleich

✓ vorhanden, ◐ teilweise, – nicht vorhanden oder in der Dokumentation nicht gefunden, ? nicht geprüft.

| Feature | Fishtest | OpenBench | qapla | Crucible | fastchess | cutechess | Banksia | c-chess-cli | BenchLab |
|---|---|---|---|---|---|---|---|---|---|
| SPRT | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Match mit fester Partienzahl und Elo | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Gauntlet oder Rundenturnier mit fremden Engines | – | – | ✓ | ✓ (Gauntlet) | ✓ | ✓ | ✓ | ✓ | ✓ |
| SPSA | ✓ | ✓ | ✓ | – | – | – | – | – | ✓ |
| CLOP oder Bayes-Optimierung | – | – | ✓ | – | – | – | – | – | ✓ (Bayes) |
| Trainingsdaten erzeugen | – | ✓ | – | ✓ | – | – | – | ✓ | ◐ (aus Partien) |
| Verteilt auf mehrere Rechner | ✓ | ✓ | – | – | – | – | – | – | – |
| Baut selbst aus Git | ✓ | ✓ | – | ✓ | – | – | – | – | ◐ |
| Elo-Verlauf je Version | – | – | – | ✓ | – | – | – | – | ✓ |
| Rückschritt auf einen Commit eingrenzen | – | – | – | ✓ | – | – | – | – | ✓ |
| Bench-Zahl als Fingerabdruck prüfen | ✓ | ✓ | – | – | – | – | – | – | ✓ |
| Bedenkzeit nach Rechnertempo anpassen | ✓ | ✓ | – | – | – | – | – | – | – |
| Feste Knotenzahl oder Tiefe | – | ✓ | ✓ (EPD) | ✓ (Knoten) | ✓ | ✓ | ✓ | ✓ | ✓ |
| Eröffnungen aus PGN (außer EPD) | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | – | ✓ |
| Abbruch nach Syzygy-Tabellen | – | ✓ | – | – | ✓ | ✓ | ✓ | – | ✓ |
| Chess960 | ✓ | ✓ | – | – | ✓ | ✓ | ✓ | ✓ | – |
| Verhaltensprüfung der Engine (UCI) | – | – | ✓ | – | ✓ | – | – | – | ✓ |
| EPD-Teststellungen auswerten | – | – | ✓ | – | – | – | – | – | ✓ |
| Perft | – | – | ✓ | – | – | – | – | – | ✓ |
| Stabilität bei parallelen Partien messen | – | – | ✓ | – | – | – | – | – | ✓ |
| SPRT-Rechner oder -Simulation | ✓ | – | ✓ | – | – | – | – | – | ✓ |
| Weboberfläche | ✓ | ✓ | – | ✓ | – | – | – | – | ✓ |
| Live-Bretter im Browser | – | – | – | – | – | – | – | – | ✓ |
| Warteschlange für Tests | ✓ | ✓ | – | ✓ | – | – | – | – | ✓ (mit Zeitschätzung) |
| Tempomessung mit Ruhe auf dem Rechner | – | – | – | – | – | – | – | – | ✓ |
| Bot-Partie auf Lichess zeigen | – | – | – | – | – | – | – | – | ✓ |
| KI-Anbindung (MCP) | ✓ | – | ✓ | – | – | – | – | – | ✓ |

### Die weiteren Testwerkzeuge

Nach README und Dokumentation, nicht ausprobiert. „–“ heißt auch hier: in der Dokumentation nicht gefunden.

| Feature | Colosseum CLI | Zugbench | Maui | EngineBattle |
|---|---|---|---|---|
| SPRT | ✓ | ✓ | ✓ | ✓ |
| Match mit fester Partienzahl und Elo | ✓ | ✓ | ✓ | ✓ |
| Gauntlet oder Rundenturnier mit fremden Engines | ✓ | ✓ | ✓ | ✓ |
| SPSA | ✓ | – | ✓ | – |
| CLOP oder Bayes-Optimierung | – | – | – | ✓ |
| Trainingsdaten erzeugen | – | – | – | – |
| Verteilt auf mehrere Rechner | – | – | ✓ | – |
| Baut selbst aus Git | – | – | – | – |
| Elo-Verlauf je Version | – | – | – | – |
| Rückschritt auf einen Commit eingrenzen | – | – | – | – |
| Bench-Zahl als Fingerabdruck prüfen | – | – | – | – |
| Bedenkzeit nach Rechnertempo anpassen | – | – | – | – |
| Feste Knotenzahl oder Tiefe | ✓ | ? | ✓ | ✓ |
| Eröffnungen aus PGN (außer EPD) | ✓ | ✓ | ✓ | ✓ |
| Abbruch nach Syzygy-Tabellen | – | ✓ | – | ✓ |
| Chess960 | – | ✓ | – | ✓ |
| Verhaltensprüfung der Engine (UCI) | ✓ | ✓ | – | – |
| EPD-Teststellungen auswerten | ◐ | – | – | ✓ |
| Perft | – | ✓ | – | – |
| Stabilität bei parallelen Partien messen | ◐ | – | – | – |
| SPRT-Rechner oder -Simulation | ✓ | – | – | – |
| Weboberfläche | – | – | ✓ | ✓ |
| Live-Bretter im Browser | – | – | ✓ | ✓ |
| Warteschlange für Tests | – | – | – | – |
| Tempomessung mit Ruhe auf dem Rechner | ◐ | – | – | – |
| Bot-Partie auf Lichess zeigen | – | – | – | ◐ |
| KI-Anbindung (MCP) | – | – | – | – |

## Tuning-Verfahren und Prüfungen nach dem Tuning

| Verfahren | Wofür | Wer | SiCE und BenchLab |
|---|---|---|---|
| SPSA | viele Suchkonstanten zugleich | Fishtest, OpenBench, qapla, weather-factory | vorhanden (beide) |
| Texel-Tuning (auch mit Gradient) | Bewertungsparameter aus Stellungen | eigene Tuner der Engines | SiCE `tuner`; BenchLab sammelt nur die Stellungen (`tune/positions.py`) |
| CLOP | 1 bis 3 Werte mit erkennbarem Optimum | qapla | BenchLab nimmt dafür Bayes (nächste Zeile) |
| Bayes-Optimierung | wenige, teure Werte; zeigt die Landschaft | chess-tuning-tools | BenchLab `spsa/bayes.py` |
| SPRT nach dem Tuning (kurz und lang) | gefundene Werte bestätigen | Praxis bei Fishtest (STC, dann LTC) | BenchLab: `--ltc` wiederholt einen bestandenen Test bei langer Bedenkzeit |
| SMP-Test | Werte und Änderungen mit mehreren Threads | Fishtest | von Hand möglich (`--threads`) |
| Match mit fester Knotenzahl | schnelle Vorprüfung von Bewertungswerten | fastchess, c-chess-cli | BenchLab `--nodes`, `--depth` |
| Trainingsdaten (Datagen) | Stellungen für Bewertungstuning | OpenBench, c-chess-cli, Crucible | SiCE `datagen`; BenchLab nur aus gespielten Partien |

## Abgleich der Testarten

Geprüft am 26.12.2026 (BenchLab-Spalte: Stand 27.12.2026) gegen die [Übersicht im Chess Programming Wiki](https://www.chessprogramming.org/Engine_Testing),
eine von Michael eingefügte Zusammenfassung, die SiCE-SPEC samt Tests und die [SPEC von BenchLab](SPEC.md).
„SiCE“ meint das SiCE-Repository (Befehle, Tests, Werkzeuge). ✓ vorhanden, ◐ teilweise, – fehlt.

| Testart | SiCE | BenchLab | Anmerkung | Feature Request |
|---|---|---|---|---|
| Perft mit Referenzwerten (auch Kiwipete) | ✓ | ✓ | SPEC TOOL-02, NFR-01; BenchLab im Prüflauf seit 0.5.0 | FR-17 (umgesetzt) |
| `bench`-Knotenzahl als Fingerabdruck | ✓ | ✓ | SPEC TOOL-01, CI auf drei Systemen; BenchLab prüft sie seit 0.3.0 vor dem SPRT | FR-2 (umgesetzt) |
| Zeitnot | ✓ | ✓ | SiCE-Zeittests; BenchLab Stresstest mit 1 ms und Zeitverluste im Match | FR-18 (umgesetzt) |
| Volle Hashtabelle unter Last | – | ◐ | BenchLab sucht im Stresstest mit 1 MB Hash, kein Dauerlasttest | FR-18 (umgesetzt) |
| Mattbewertungen | ✓ | – | SRC-05, Mattlöser; engine-eigene Tests | keiner |
| Ungültige UCI-Eingaben (Fuzzing) | ✓ | ✓ | SiCE ERR-07, 10 000 Zeilen; BenchLab Stresstest | FR-18 (umgesetzt) |
| Speicher- und Thread-Prüfer (Sanitizer, Valgrind) | ✓ | – | gehört zur Engine, nicht in BenchLab | keiner |
| SPRT | ✓ | ✓ | | |
| Feste Partienzahl und Gauntlet | ◐ | ✓ | BenchLab seit 0.4.0 | FR-3 (umgesetzt) |
| STC, danach LTC | – | ✓ | BenchLab seit 0.4.0 mit `--ltc` | FR-4 (umgesetzt) |
| Feste Knotenzahl oder Tiefe im Match | ◐ | ✓ | BenchLab seit 0.4.0 | FR-6 (umgesetzt) |
| Eröffnungssätze | ✓ | ✓ | EPD | FR-11 (PGN) |
| Teststellungen Win at Chess | ✓ | ✓ | SiCE 300 Stellungen, NFR-04; BenchLab `epd.py` mit eigener Datei | FR-9 (umgesetzt) |
| Bratko-Kopec, LCT II, Strategic Test Suite | – | ◐ | auswertbar, die Dateien liegen nicht bei (Lizenz vorher prüfen) | FR-9 (umgesetzt) |
| Statische Bewertung an Stellungen | ✓ | – | `eval`-Tests | keiner |
| SPSA | ✓ | ✓ | | FR-5 |
| Texel-Tuning | ✓ | ◐ | SiCE `tuner`; BenchLab sammelt nur die Stellungen | FR-15 (umgesetzt) |
| NNUE-Training | – | – | bewusst: SiCE ist ohne NNUE (ZIEL-01) | keiner |
| Match-Statistik (Elo, LOS, Pentanomial) | ✓ | ✓ | über fastchess | |
| Rangliste | – | ✓ | Ordo | |
| Wertung auf Rating-Listen (CCRL) | ◐ | – | nur Schätzung; als Idee ME-347 im Backlog | FR-3 |
| Partien gegen Menschen und Bots (Server) | ✓ | ◐ | Lichess-Bot; BenchLab zeigt ihn an | |
| Protokoll und Profiling | ◐ | – | Debug-Log, `speedtest`; kein fester Profiling-Ablauf | keiner |
| Such-Statistiken (Trefferquoten der Heuristiken) | – | – | nichts gefunden | keiner |
| Ähnlichkeit zu anderen Engines | – | – | für SiCE bisher kein Bedarf | keiner |

Zur eingefügten Zusammenfassung: Texel-Tuning ist schneller als SPSA, ersetzt es aber nicht. Texel passt
die Bewertung an, SPSA die Suche.

## Zusammenfassung: Abdeckung und Testarten

Gezählt sind die Zeilen mit ✓ in den beiden Feature-Vergleichen (27 Features, ◐ zählt nicht). Als
Testarten zählen davon 12: SPRT, Match mit fester Partienzahl, Gauntlet, SPSA, CLOP oder Bayes,
Elo-Verlauf je Version, Eingrenzen eines Rückschritts, Verhaltensprüfung (UCI), EPD-Teststellungen,
Perft, Stabilität bei parallelen Partien, Tempomessung.

| Werkzeug | Features (von 27) | Testarten (von 12) |
|---|---|---|
| Chess BenchLab | 22 | 12 |
| OpenBench | 14 | 3 |
| Fishtest | 13 | 3 |
| qapla-engine-tester | 13 | 9 |
| EngineBattle | 11 | 5 |
| Crucible | 10 | 5 |
| Maui | 9 | 4 |
| fastchess | 8 | 4 |
| Colosseum CLI | 8 | 5 |
| Zugbench | 8 | 5 |
| cutechess | 7 | 3 |
| Banksia | 7 | 3 |
| c-chess-cli | 6 | 3 |

- **Größte Featureabdeckung und meiste Testarten:** Chess BenchLab. Es fehlen Verteilen auf mehrere
  Rechner, Anpassen der Bedenkzeit ans Rechnertempo und Chess960. Aus Git baut es nur beim
  Versionsvergleich, Trainingsdaten gewinnt es nur aus gespielten Partien.
- **Unter den anderen:** OpenBench hat die meisten Features, qapla-engine-tester die meisten Testarten.
- **Am nächsten an BenchLab von den neu gefundenen:** EngineBattle und Maui (Oberfläche im Browser mit
  Live-Partien). Was sie haben und BenchLab fehlt: Chess960 (EngineBattle), Spielen auf mehreren
  Rechnern (Maui), eine Oberfläche, mit der man Tests startet (beide), und Turniere nach Schweizer oder
  K.-o.-System (EngineBattle).
- **Einschränkung:** Die Tabellen stammen aus diesem Projekt und enthalten Zeilen, die nach den Features
  von BenchLab gewählt sind (etwa Tempomessung oder Bot-Partie). Die Zahlen gewichten nichts und sagen
  nichts über Reife: BenchLab ist neu, viele Teile liefen bisher nur unter Linux und mit wenigen
  Partien, Fishtest und OpenBench werden seit Jahren im großen Maßstab benutzt.

## Was beim Ausprobieren herauskam

- `fastchess --compliance` mit SiCE: alle 40 Schritte bestanden.
- `qapla-engine-tester --test numgames=10` mit SiCE (10+0,1, 2 gleichzeitig): 22 Prüfungen bestanden,
  keine durchgefallen, gut 6 Minuten. Darunter sind Punkte, die die SiCE-Tests nach Durchsicht der
  Dateinamen so nicht gebündelt haben (zufällige und ungültige Optionswerte, Zeitreserve,
  Angaben in den `info`-Zeilen). Laut Projekt ist macOS nur mit eigenem Bauen möglich und nicht
  zugesichert; ausprobiert wurde Linux.

- Banksia (Stand `main` vom 26.12.2026, unter Linux selbst gebaut, C++20 ohne weitere Abhängigkeiten):
  Die eigenen Selbsttests bestanden. Ein SPRT mit SiCE gegen SiCE (12 Partien, 5+0,05, EPD-Eröffnungen
  von BenchLab) lief durch, mit Pentanomial-Statistik, Tabelle und PGN.
  - Stärken: Gauntlet, Rundenturnier, K.-o. und Schweizer System, Fortsetzen unterbrochener Läufe,
    Probelauf (`-dry-run`), Einstellungen als JSON, Optionsnamen wie bei cutechess.
  - Nicht gefunden: SPSA, Prüfung der Engine auf UCI-Verhalten, EPD-Testsätze. `-perft` zählt mit der
    eigenen Zugerzeugung von Banksia und prüft nicht die Engine.
  - Die Messungen zu Zeitverlusten und Dauerbetrieb in `docs/comparison.md` stammen vom Autor und sind
    hier nicht nachgeprüft.
  - Folgerung: kein Grund, fastchess in BenchLab zu ersetzen; die Testseite liest die Ausgabe von
    fastchess. Für FR-3 (Gauntlet) wäre Banksia eine Alternative.

## Schon im SiCE-Repository

Unabhängig von BenchLab prüft SiCE bereits: Perft, `bench`-Gleichheit in der CI, WAC-Teststellungen,
UCI- und Fuzz-Tests, Sanitizer, Selbstspiel mit und ohne Merkmal, Elo-Kalibrierung und lange Matches
gegen Stockfish und Arasan.
