# Testframeworks für Schachengines im Vergleich

Stand: 01.01.2027. BenchLab ist mit **Version 0.49.2** und dem Linear-Backlog verglichen (die Messungen zu qapla stammen von früheren Versionen). Die anderen Werkzeuge sind auf dem Stand vom 27.12.2026 (qapla-engine-tester 0.7.0: 30.12.2026). Grundlage sind README, Dokumentation und teils Quelltext der Projekte; selbst ausprobiert (Linux, SiCE von `main`) wurden nur `fastchess --compliance`, `qapla-engine-tester --test` und ein kurzer SPRT mit Banksia. Wünsche stehen in [FEATURE_Request.md](FEATURE_Request.md).

- [Feature-Vergleich](#feature-vergleich)
- [Was andere haben und BenchLab fehlt](#was-andere-haben-und-benchlab-fehlt)
- [Geplant in BenchLab](#geplant-in-benchlab)
- [Zusammenfassung](#zusammenfassung-abdeckung-und-testarten)

## Die Werkzeuge

### Testframeworks (Server, mehrere Rechner)

- **[Fishtest](https://github.com/official-stockfish/fishtest)** (Lizenz: im Repository nicht als eigene Datei gefunden): verteiltes Testsystem von Stockfish: Warteschlange, SPRT, SPSA
- **[OpenBench](https://github.com/AndyGrant/OpenBench)** (GPL 3): verteilt, für beliebige UCI-Engines, baut aus Git-Zweigen, auch Datagen

### Testframeworks (ein Rechner)

- **[BenchLab](https://github.com/silitho/BenchLab)** (GPL 3): SPRT, SPSA, Tempomessung, Zuschauerseite mit Dashboards, KI-Anbindung
- **[qapla-engine-tester](https://github.com/Mangar2/qapla-engine-tester)** (GPL 3): Turniere, SPRT, SPSA, CLOP, EPD, Verhaltensprüfung der Engine
- **[Crucible](https://github.com/sb2bg/crucible)** (GPL 3): testet jeden Git-Commit gegen den Vorgänger, Elo-Verlauf
- **[mache](https://pypi.org/project/mache/)** (MIT): Matches auf GitHub Actions, Alpha-Stand

### Weitere Testwerkzeuge (bei der zweiten Suche am 27.12.2026 gefunden)

- **[Colosseum CLI](https://github.com/maelic13/colosseum-cli)** (GPL 3): Matches, SPRT, SPSA, Turniere, Tempomessung und Engine-Prüfung mit eigener Partiesteuerung; Windows, Linux, macOS
- **[Zugbench](https://github.com/iman-zamani/zugbench)** (GPL 2): Desktop-Oberfläche und CLI: SPRT, Perft-Eingrenzung, UCI-Prüfung, Elo-Schätzung aus Stellungen, GitHub Action
- **[Maui](https://github.com/lewismj/maui)** (GPL 3): Oberfläche im Browser: SPRT, SPSA, Gauntlet, Live-Bretter, auch mehrere Rechner; Windows und Linux
- **[EngineBattle](https://github.com/lepned/EngineBattle)** (GPL 3): Turniere, SPRT, Bayes-Tuning, Puzzletests, Web-Oberfläche, Lichess-Bot; stark auch für neuronale Engines

Kleinere oder noch unfertige Funde, nicht verglichen: [bwawa](https://github.com/looak/bwawa) (zeigt laufende fastchess-Matches im Browser, früher Stand), [Sparc](https://github.com/LarsAur/Sparc) (SPSA-Tuner), [arbiter](https://github.com/raklaptudirm/arbiter) (Engine-Verwaltung und Turniere), [Bencher](https://github.com/DanSamek/Bencher) (verteilt, Studienarbeit), [FindingChess](https://github.com/TheBlackPlague/FindingChess) (verteilt, für StockDory), [fastchess-gui](https://chessengines.blogspot.com/2026/10/fastchess-gui-chess-engine-tournament.html) (kleine Oberfläche zu fastchess) und [Caïssa Engine Lab](https://talkchess.com/viewtopic.php?p=998264) (im TalkChess vorgestellt, noch nicht veröffentlicht).

### Partieverwalter (spielen die Partien)

- **[fastchess](https://github.com/Disservin/fastchess)** (MIT): von BenchLab, OpenBench und Fishtest benutzt
- **[cutechess](https://github.com/cutechess/cutechess)** (GPL 3): CLI und grafische Oberfläche, UCI und XBoard
- **[Banksia](https://github.com/nguyenpham/Banksia) (Kommandozeile zu BanksiaGUI)** (GPL 3): Turniere und SPRT ohne Oberfläche, Optionen wie cutechess, auch Xiangqi; Version 4
- **[c-chess-cli](https://github.com/lucasart/c-chess-cli)** (GPL 3): schlank, kann Trainingsdaten sammeln; letzter Commit Juli 2023
- **[chess-engine-tester](https://github.com/dykstrom/chess-engine-tester)** (Apache 2.0): nur XBoard-Engines, für SiCE nicht nötig

### Tuning und Wertungszahlen

- **[weather-factory](https://github.com/jnlt3/weather-factory)** (MIT): SPSA über fastchess oder cutechess
- **[chess-tuning-tools](https://github.com/kiudee/chess-tuning-tools)** (Apache 2.0): Bayes-Optimierung mit cutechess
- **[SiCE `tuner`](https://github.com/silitho/SiCE/tree/main/tools/tuner)** (GPL 3): Texel-Tuning der Bewertung, nur für SiCE
- **[Ordo](https://github.com/michiguel/Ordo)** (GPL 3): Rangliste aus PGN (von BenchLab benutzt)
- **[BayesElo](https://www.remi-coulom.fr/Bayesian-Elo/)** (Lizenz ?): Rangliste aus PGN, nicht geprüft

Grafische Oberflächen mit Turnierfunktion wie [BanksiaGUI](https://banksiagui.com) oder [Arena](http://www.playwitharena.de) wurden nicht verglichen; die Kommandozeilenfassung Banksia steht oben bei den Partieverwaltern.

## Feature-Vergleich

✓ vorhanden, ◐ teilweise, – nicht vorhanden oder in der Dokumentation nicht gefunden, ? nicht geprüft. BenchLab steht in jeder Tabelle in der ersten Spalte.

### Gegen Testframeworks

Crucible kann beim Turnier nur Gauntlet und bei fester Knotenzahl keine Tiefe. BenchLab nutzt Bayes statt CLOP, erzeugt Trainingsdaten durch Selbstspiel und zeigt in der Warteschlange eine Zeitschätzung.

| Testen und Tunen | BenchLab | Fishtest | Open&shy;Bench | qapla | Crucible |
|---|:---:|:---:|:---:|:---:|:---:|
| SPRT | ✓ | ✓ | ✓ | ✓ | ✓ |
| Match mit fester Partienzahl | ✓ | ✓ | ✓ | ✓ | ✓ |
| Gauntlet oder Rundenturnier | ✓ | – | – | ✓ | ✓ |
| SPSA | ✓ | ✓ | ✓ | ✓ | – |
| CLOP oder Bayes | ✓ | – | – | ✓ | – |
| Trainingsdaten erzeugen | ✓ | – | ✓ | – | ✓ |
| Mehrere Rechner | – | ✓ | ✓ | – | – |
| Baut selbst aus Git | ◐ | ✓ | ✓ | – | ✓ |
| Elo-Verlauf je Version | ✓ | – | – | – | ✓ |
| Rückschritt eingrenzen | ✓ | – | – | – | ✓ |
| Bench-Zahl prüfen | ✓ | ✓ | ✓ | – | – |

| Partien und Engine-Prüfung | BenchLab | Fishtest | Open&shy;Bench | qapla | Crucible |
|---|:---:|:---:|:---:|:---:|:---:|
| Zeit nach Rechnertempo | ✓ | ✓ | ✓ | – | – |
| Feste Knotenzahl oder Tiefe | ✓ | – | ✓ | ✓ | ✓ |
| Eröffnungen aus PGN | ✓ | ✓ | ✓ | ✓ | – |
| Syzygy-Abbruch | ✓ | – | ✓ | – | – |
| Chess960 | ✓ | ✓ | ✓ | ✓ | – |
| UCI-Verhaltensprüfung | ✓ | – | – | ✓ | – |
| EPD-Teststellungen | ✓ | – | – | ✓ | – |
| Perft | ✓ | – | – | ✓ | – |
| Parallelitätsmessung | ✓ | – | – | ✓ | – |
| SPRT-Rechner | ✓ | ✓ | – | ✓ | – |

| Oberfläche und Betrieb | BenchLab | Fishtest | Open&shy;Bench | qapla | Crucible |
|---|:---:|:---:|:---:|:---:|:---:|
| Weboberfläche | ✓ | ✓ | ✓ | – | ✓ |
| Live-Bretter | ✓ | – | – | – | – |
| Warteschlange | ✓ | ✓ | ✓ | – | ✓ |
| Ruhige Tempomessung | ✓ | – | – | – | – |
| Lichess-Bot zeigen | ✓ | – | – | – | – |
| KI-Anbindung (MCP) | ✓ | ✓ | – | ✓ | – |

### Gegen Partieverwalter

| Testen und Tunen | BenchLab | fastchess | cutechess | Banksia | c&#8209;chess |
|---|:---:|:---:|:---:|:---:|:---:|
| SPRT | ✓ | ✓ | ✓ | ✓ | ✓ |
| Match mit fester Partienzahl | ✓ | ✓ | ✓ | ✓ | ✓ |
| Gauntlet oder Rundenturnier | ✓ | ✓ | ✓ | ✓ | ✓ |
| SPSA | ✓ | – | – | – | – |
| CLOP oder Bayes | ✓ | – | – | – | – |
| Trainingsdaten erzeugen | ✓ | – | – | – | ✓ |
| Mehrere Rechner | – | – | – | – | – |
| Baut selbst aus Git | ◐ | – | – | – | – |
| Elo-Verlauf je Version | ✓ | – | – | – | – |
| Rückschritt eingrenzen | ✓ | – | – | – | – |
| Bench-Zahl prüfen | ✓ | – | – | – | – |

| Partien und Engine-Prüfung | BenchLab | fastchess | cutechess | Banksia | c&#8209;chess |
|---|:---:|:---:|:---:|:---:|:---:|
| Zeit nach Rechnertempo | ✓ | – | – | – | – |
| Feste Knotenzahl oder Tiefe | ✓ | ✓ | ✓ | ✓ | ✓ |
| Eröffnungen aus PGN | ✓ | ✓ | ✓ | ✓ | – |
| Syzygy-Abbruch | ✓ | ✓ | ✓ | ✓ | – |
| Chess960 | ✓ | ✓ | ✓ | ✓ | ✓ |
| UCI-Verhaltensprüfung | ✓ | ✓ | – | – | – |
| EPD-Teststellungen | ✓ | – | – | – | – |
| Perft | ✓ | – | – | – | – |
| Parallelitätsmessung | ✓ | – | – | – | – |
| SPRT-Rechner | ✓ | – | – | – | – |

| Oberfläche und Betrieb | BenchLab | fastchess | cutechess | Banksia | c&#8209;chess |
|---|:---:|:---:|:---:|:---:|:---:|
| Weboberfläche | ✓ | – | – | – | – |
| Live-Bretter | ✓ | – | – | – | – |
| Warteschlange | ✓ | – | – | – | – |
| Ruhige Tempomessung | ✓ | – | – | – | – |
| Lichess-Bot zeigen | ✓ | – | – | – | – |
| KI-Anbindung (MCP) | ✓ | – | – | – | – |

### Gegen weitere Testwerkzeuge

Nach README und Dokumentation, nicht ausprobiert. „–“ heißt auch hier: in der Dokumentation nicht gefunden.

| Testen und Tunen | BenchLab | Colos&shy;seum | Zugbench | Maui | Engine&shy;Battle |
|---|:---:|:---:|:---:|:---:|:---:|
| SPRT | ✓ | ✓ | ✓ | ✓ | ✓ |
| Match mit fester Partienzahl | ✓ | ✓ | ✓ | ✓ | ✓ |
| Gauntlet oder Rundenturnier | ✓ | ✓ | ✓ | ✓ | ✓ |
| SPSA | ✓ | ✓ | – | ✓ | – |
| CLOP oder Bayes | ✓ | – | – | – | ✓ |
| Trainingsdaten erzeugen | ✓ | – | – | – | – |
| Mehrere Rechner | – | – | – | ✓ | – |
| Baut selbst aus Git | ◐ | – | – | – | – |
| Elo-Verlauf je Version | ✓ | – | – | – | – |
| Rückschritt eingrenzen | ✓ | – | – | – | – |
| Bench-Zahl prüfen | ✓ | – | – | – | – |

| Partien und Engine-Prüfung | BenchLab | Colos&shy;seum | Zugbench | Maui | Engine&shy;Battle |
|---|:---:|:---:|:---:|:---:|:---:|
| Zeit nach Rechnertempo | ✓ | – | – | – | – |
| Feste Knotenzahl oder Tiefe | ✓ | ✓ | ? | ✓ | ✓ |
| Eröffnungen aus PGN | ✓ | ✓ | ✓ | ✓ | ✓ |
| Syzygy-Abbruch | ✓ | – | ✓ | – | ✓ |
| Chess960 | ✓ | – | ✓ | – | ✓ |
| UCI-Verhaltensprüfung | ✓ | ✓ | ✓ | – | – |
| EPD-Teststellungen | ✓ | ◐ | – | – | ✓ |
| Perft | ✓ | – | ✓ | – | – |
| Parallelitätsmessung | ✓ | ◐ | – | – | – |
| SPRT-Rechner | ✓ | ✓ | – | – | – |

| Oberfläche und Betrieb | BenchLab | Colos&shy;seum | Zugbench | Maui | Engine&shy;Battle |
|---|:---:|:---:|:---:|:---:|:---:|
| Weboberfläche | ✓ | – | – | ✓ | ✓ |
| Live-Bretter | ✓ | – | – | ✓ | ✓ |
| Warteschlange | ✓ | – | – | – | – |
| Ruhige Tempomessung | ✓ | ◐ | – | – | – |
| Lichess-Bot zeigen | ✓ | – | – | – | ◐ |
| KI-Anbindung (MCP) | ✓ | – | – | – | – |

## Was BenchLab außerdem kann

Diese Punkte stehen nicht in den Tabellen oben. Bei den anderen Werkzeugen sind sie nicht geprüft, deshalb gibt es hier keinen Vergleich.

- **Tests steuern von der Seite:** starten, pausieren, stoppen, löschen und umsortieren (ME-872), automatischer Start der Warteschlange (ME-770), Geräte per QR-Code koppeln (ME-873)
- **Übersicht:** alle Tests mit Filter und Suche (ME-857, ME-889), Protokoll der Ereignisse (ME-888), Meldungen bei Testende und Problemen (ME-577)
- **Auswertung:** Dashboards (ME-519 bis ME-523), Turnierseite mit Kreuztabelle (ME-734), aktuelle Elo der Engine (ME-744), Eröffnungsbilanz und Eröffnungsstatistik (ME-577, ME-826)
- **Lichess-Bot:** Verluste nach Phase, Eröffnung und Restzeit, verschenkte Gewinnstellungen, verlorene Partien ohne Zusatzprogramm nachrechnen (ME-823, ME-832, ME-903)
- **Partieregeln:** eigene Bedenkzeit je Seite, feste Zeit je Zug, einstellbare Schwellen für Aufgabe und Remis mit Probelauf (ME-839, ME-840)
- **Prüfen des Testaufbaus:** Eichlauf, Einordnung gegen `UCI_Elo`-Stufen, Warnung bei Fremdlast, Prüfung der Eröffnungsdatei, Tempovergleich zweier Builds, erste Abweichung zweier Fassungen (ME-535 bis ME-541)
- **Skripte und CI:** JSON-Ausgabe und GitHub Action (ME-542, ME-543)
- **Prüfungen der Engine:** Mattaufgaben in EPD-Suiten (ME-905), Sanitizer-Meldungen und gespeichertes UCI-Protokoll (ME-906), gespiegelte Stellungen bekommen dieselbe statische Bewertung (ME-907), Suchvergleich zweier Builds bei fester Tiefe (ME-908)
- **Bayes-Optimierung:** bis zu acht Werte, logarithmische Bereiche und Auswahlwerte (ME-911)
- **Go:** Läufe von `sigo-match` anzeigen, SPSA und Bayes für SiGo (ME-752, ME-767)

## Was andere haben und BenchLab fehlt

| Fehlt in BenchLab | Vorhanden bei |
|---|---|
| Verteilen auf mehrere Rechner (zurückgestellt) | Fishtest, OpenBench, Maui |
| Windows ohne WSL2 | qapla, fastchess, cutechess, Colosseum CLI, Maui |
| Ponder | qapla |
| XBoard-Engines | cutechess, qapla |
| Uhr mit Zugzahl (40 Züge je Zeitkontrolle) | qapla, fastchess, cutechess |
| CLOP (BenchLab nimmt Bayes) | qapla |
| Puzzletests | EngineBattle |
| Ein einzelnes SPRT-Match in der Weboberfläche zusammenstellen (das Formular dort gilt nur für Turniere) | Maui, EngineBattle |

Die Liste ist nicht vollständig: Sie nennt, was beim Vergleich aufgefallen ist. Für keinen dieser Punkte gibt es derzeit ein Issue.

## Geplant in BenchLab

Offen ist im Linear-Backlog nur eine Funktion: Eröffnungsbücher auswählen und nachladen (ME-886, Idee, nicht freigegeben). Eröffnungen aus EPD oder PGN gibt heute jedes Werkzeug vor; Polyglot-Bücher lesen EngineBattle und, für Turniere, BenchLab (seit 0.45.0). Ebenfalls seit 0.45.0 gibt es Turniere nach K.-o.- und Schweizer System, seit 0.46.0 auch für Go.

Die übrigen offenen Issues (ME-596, ME-598, ME-604) betreffen die Organisation, keine Funktionen.

## Tuning-Verfahren und Prüfungen nach dem Tuning

- **SPSA:** viele Suchkonstanten zugleich.
  - Wer: Fishtest, OpenBench, qapla, weather-factory
  - SiCE und BenchLab: vorhanden (beide)
- **Texel-Tuning (auch mit Gradient):** Bewertungsparameter aus Stellungen.
  - Wer: eigene Tuner der Engines
  - SiCE und BenchLab: SiCE `tuner`; BenchLab sammelt nur die Stellungen (`tune/positions.py`)
- **CLOP:** 1 bis 3 Werte mit erkennbarem Optimum.
  - Wer: qapla
  - SiCE und BenchLab: BenchLab nimmt dafür Bayes (nächste Zeile)
- **Bayes-Optimierung:** wenige, teure Werte; zeigt die Landschaft.
  - Wer: chess-tuning-tools
  - SiCE und BenchLab: BenchLab `spsa/bayes.py`
- **SPRT nach dem Tuning (kurz und lang):** gefundene Werte bestätigen.
  - Wer: Praxis bei Fishtest (STC, dann LTC)
  - SiCE und BenchLab: BenchLab: `--ltc` wiederholt einen bestandenen Test bei langer Bedenkzeit
- **SMP-Test:** Werte und Änderungen mit mehreren Threads.
  - Wer: Fishtest
  - SiCE und BenchLab: von Hand möglich (`--threads`)
- **Match mit fester Knotenzahl:** schnelle Vorprüfung von Bewertungswerten.
  - Wer: fastchess, c-chess-cli
  - SiCE und BenchLab: BenchLab `--nodes`, `--depth`
- **Trainingsdaten (Datagen):** Stellungen für Bewertungstuning.
  - Wer: OpenBench, c-chess-cli, Crucible
  - SiCE und BenchLab: SiCE `datagen`; BenchLab `tune/datagen.py`

## Abgleich der Testarten

Geprüft am 26.12.2026 (BenchLab-Spalte: Stand 31.12.2026, 0.42.0) gegen die [Übersicht im Chess Programming Wiki](https://www.chessprogramming.org/Engine_Testing), eine von Michael eingefügte Zusammenfassung, die SiCE-SPEC samt Tests und die [SPEC von BenchLab](SPEC.md). „SiCE“ meint das SiCE-Repository (Befehle, Tests, Werkzeuge). ✓ vorhanden, ◐ teilweise, – fehlt.

| Testart | SiCE | BenchLab | Feature Request |
|---|:---:|:---:|---|
| Perft mit Referenzwerten (auch Kiwipete) | ✓ | ✓ | FR-17<br>ME-504 |
| `bench`-Knotenzahl als Fingerabdruck | ✓ | ✓ | FR-2<br>ME-489 |
| Zeitnot | ✓ | ✓ | FR-18<br>ME-505 |
| Volle Hashtabelle unter Last | – | ◐ | FR-18<br>ME-505 |
| Mattbewertungen | ✓ | ✓ | ME-905 |
| Ungültige UCI-Eingaben (Fuzzing) | ✓ | ✓ | FR-18<br>ME-505 |
| Speicher- und Thread-Prüfer (Sanitizer, Valgrind) | ✓ | ◐ | ME-906 |
| SPRT | ✓ | ✓ |  |
| Feste Partienzahl und Gauntlet | ◐ | ✓ | FR-3<br>ME-491 |
| STC, danach LTC | – | ✓ | FR-4<br>ME-492 |
| Feste Knotenzahl oder Tiefe im Match | ◐ | ✓ | FR-6<br>ME-493 |
| Eröffnungssätze | ✓ | ✓ | FR-11<br>ME-498 |
| Teststellungen Win at Chess | ✓ | ✓ | FR-9<br>ME-496 |
| Bratko-Kopec, LCT II, Strategic Test Suite | – | ◐ | FR-9<br>ME-496 |
| Statische Bewertung an Stellungen | ✓ | ◐ | ME-907 |
| SPSA | ✓ | ✓ | FR-5<br>ME-490 |
| Texel-Tuning | ✓ | ◐ | FR-15 |
| NNUE-Training | – | – |  |
| Match-Statistik (Elo, LOS, Pentanomial) | ✓ | ✓ |  |
| Rangliste | – | ✓ |  |
| Wertung auf Rating-Listen (CCRL) | ◐ | – | FR-3<br>ME-491 |
| Partien gegen Menschen und Bots (Server) | ✓ | ◐ |  |
| Protokoll und Profiling | ◐ | ◐ | ME-906 |
| Such-Statistiken (Trefferquoten der Heuristiken) | – | – | ME-908 |
| Ähnlichkeit zu anderen Engines | – | – |  |

Die genannten Wünsche und Issues sind umgesetzt.

**Anmerkungen**

- **Perft mit Referenzwerten (auch Kiwipete):** SPEC TOOL-02, NFR-01; BenchLab im Prüflauf seit 0.5.0
- **`bench`-Knotenzahl als Fingerabdruck:** SPEC TOOL-01, CI auf drei Systemen; BenchLab prüft sie seit 0.3.0 vor dem SPRT
- **Zeitnot:** SiCE-Zeittests; BenchLab Stresstest mit 1 ms und Zeitverluste im Match
- **Volle Hashtabelle unter Last:** BenchLab sucht im Stresstest mit 1 MB Hash, kein Dauerlasttest
- **Mattbewertungen:** SiCE SRC-05, Mattlöser; BenchLab wertet `dm` in EPD-Suiten aus (seit 0.42.0)
- **Ungültige UCI-Eingaben (Fuzzing):** SiCE ERR-07, 10 000 Zeilen; BenchLab Stresstest
- **Speicher- und Thread-Prüfer (Sanitizer, Valgrind):** den Build macht die Engine; der Prüflauf von BenchLab erkennt Sanitizer-Meldungen (seit 0.42.0, ohne Valgrind)
- **Feste Partienzahl und Gauntlet:** BenchLab seit 0.4.0
- **STC, danach LTC:** BenchLab seit 0.4.0 mit `--ltc`
- **Feste Knotenzahl oder Tiefe im Match:** BenchLab seit 0.4.0
- **Eröffnungssätze:** EPD
- **Teststellungen Win at Chess:** SiCE 300 Stellungen, NFR-04; BenchLab `epd.py` mit eigener Datei
- **Bratko-Kopec, LCT II, Strategic Test Suite:** auswertbar, die Dateien liegen nicht bei (Lizenz vorher prüfen)
- **Statische Bewertung an Stellungen:** BenchLab prüft nur die Spiegelsymmetrie (seit 0.42.0), keine Sollwerte
- **Texel-Tuning:** SiCE `tuner`; BenchLab sammelt nur die Stellungen
- **NNUE-Training:** bewusst: SiCE ist ohne NNUE (ZIEL-01)
- **Match-Statistik (Elo, LOS, Pentanomial):** über fastchess
- **Rangliste:** Ordo
- **Wertung auf Rating-Listen (CCRL):** nur Schätzung; als Idee ME-347 im Backlog
- **Partien gegen Menschen und Bots (Server):** Lichess-Bot; BenchLab zeigt ihn an
- **Protokoll und Profiling:** SiCE mit Debug-Log und `speedtest`; BenchLab speichert das UCI-Protokoll des Prüflaufs (seit 0.42.0), kein Profiling
- **Such-Statistiken (Trefferquoten der Heuristiken):** nur die Engine kennt sie; BenchLab vergleicht Knoten, Zeit und bester Zug bei fester Tiefe (seit 0.42.0), aber keine Trefferquoten
- **Ähnlichkeit zu anderen Engines:** für SiCE bisher kein Bedarf

Zur eingefügten Zusammenfassung: Texel-Tuning ist schneller als SPSA, ersetzt es aber nicht. Texel passt die Bewertung an, SPSA die Suche.

## Zusammenfassung: Abdeckung und Testarten

Gezählt sind die Zeilen mit ✓ in den beiden Feature-Vergleichen (27 Features, ◐ zählt nicht). Als Testarten zählen davon 12: SPRT, Match mit fester Partienzahl, Gauntlet, SPSA, CLOP oder Bayes, Elo-Verlauf je Version, Eingrenzen eines Rückschritts, Verhaltensprüfung (UCI), EPD-Teststellungen, Perft, Stabilität bei parallelen Partien, Tempomessung.

Von 27 Features und 12 Testarten:

| Werkzeug | Features | Testarten |
|---|:---:|:---:|
| BenchLab | 25 | 12 |
| OpenBench | 14 | 3 |
| Fishtest | 13 | 3 |
| qapla-engine-tester | 14 | 9 |
| EngineBattle | 11 | 5 |
| Crucible | 10 | 5 |
| Maui | 9 | 4 |
| fastchess | 8 | 4 |
| Colosseum CLI | 8 | 5 |
| Zugbench | 8 | 5 |
| cutechess | 7 | 3 |
| Banksia | 7 | 3 |
| c-chess-cli | 6 | 3 |

- **Größte Featureabdeckung und meiste Testarten:** BenchLab. In diesen Tabellen fehlt nur das Verteilen auf mehrere Rechner, und aus Git baut es nur beim Versionsvergleich. Weitere Lücken stehen unter [Was andere haben und BenchLab fehlt](#was-andere-haben-und-benchlab-fehlt).
- **Unter den anderen:** OpenBench und qapla-engine-tester haben die meisten Features, qapla-engine-tester die meisten Testarten.
- **Am nächsten an BenchLab von den später gefundenen:** EngineBattle und Maui (Oberfläche im Browser mit Live-Partien).
- **Einschränkung:** Die Tabellen stammen aus diesem Projekt und enthalten Zeilen, die nach den Features von BenchLab gewählt sind (etwa Tempomessung oder Bot-Partie). Die Zahlen gewichten nichts und sagen nichts über Reife: BenchLab ist neu, viele Teile liefen bisher nur unter Linux und mit wenigen Partien, Fishtest und OpenBench werden seit Jahren im großen Maßstab benutzt.

## Was beim Ausprobieren herauskam

- `fastchess --compliance` mit SiCE: alle 40 Schritte bestanden.
- `qapla-engine-tester --test numgames=10` mit SiCE (10+0,1, 2 gleichzeitig): 22 Prüfungen bestanden, keine durchgefallen, gut 6 Minuten. Darunter sind Punkte, die die SiCE-Tests nach Durchsicht der Dateinamen so nicht gebündelt haben (zufällige und ungültige Optionswerte, Zeitreserve, Angaben in den `info`-Zeilen). Laut Projekt ist macOS nur mit eigenem Bauen möglich und nicht zugesichert; ausprobiert wurde Linux.

- Banksia (Stand `main` vom 26.12.2026, unter Linux selbst gebaut, C++20 ohne weitere Abhängigkeiten): Die eigenen Selbsttests bestanden. Ein SPRT mit SiCE gegen SiCE (12 Partien, 5+0,05, EPD-Eröffnungen von BenchLab) lief durch, mit Pentanomial-Statistik, Tabelle und PGN.
  - Stärken: Gauntlet, Rundenturnier, K.-o. und Schweizer System, Fortsetzen unterbrochener Läufe, Probelauf (`-dry-run`), Einstellungen als JSON, Optionsnamen wie bei cutechess.
  - Nicht gefunden: SPSA, Prüfung der Engine auf UCI-Verhalten, EPD-Testsätze. `-perft` zählt mit der eigenen Zugerzeugung von Banksia und prüft nicht die Engine.
  - Die Messungen zu Zeitverlusten und Dauerbetrieb in `docs/comparison.md` stammen vom Autor und sind hier nicht nachgeprüft.
  - Folgerung: kein Grund, fastchess in BenchLab zu ersetzen; die Testseite liest die Ausgabe von fastchess. Für FR-3 (Gauntlet) wäre Banksia eine Alternative.

## qapla-engine-tester 0.7.0 gegen BenchLab

Der genaue Vergleich vom 30.12.2026 (qapla `7f9c956` gegen BenchLab 0.27.6, unter Linux mit SiCE ausprobiert), hier auf BenchLab 0.42.0 gebracht.

- Der Prüflauf von BenchLab läuft mit qapla 0.7.0 unverändert und bestand: 24 Prüfungen, bei SiCE 140 Optionen ohne Verstoß.
- Neu in qapla 0.7.0: Partienachanalyse, Chess960, je Engine eine eigene Bedenkzeitart, CLOP zeigt den Einfluss jedes Werts, Qapla-Bücher.

**Was qapla weiter besser kann**

- **Systeme:** Windows ohne WSL2, ein fertiges Programm ohne weitere Pakete. BenchLab braucht Python und fastchess.
- **Verhalten der Engine:** viele Prüfungen zu Protokoll, Zeit, Ponder und `info`-Zeilen. BenchLab nutzt dafür qapla und ergänzt Perft, Stresstest, Spiegelsymmetrie und Sanitizer-Meldungen.
- **Nachanalyse:** ganze PGN-Dateien. BenchLab rechnet nur verlorene Bot-Partien nach.
- **Bedenkzeit und Protokolle:** Uhr mit Zugzahl, Ponder, XBoard.
- **Ohne Zusatzprogramm:** eigene Partiesteuerung.
- **CLOP:** BenchLab nimmt Bayes.

**Seit dem Vergleich nachgezogen:** eigene Bedenkzeit je Seite, feste Zeit je Zug und einstellbare Schwellen mit Probelauf (ME-838 bis ME-840, 0.29.0); Nachrechnen verlorener Partien ganz ohne qapla (ME-903, 0.40.9).

Nicht bei qapla gefunden: Zuschauerseite, Live-Bretter im Browser, Warteschlange, Tempomessung mit Ruhe auf dem Rechner, Elo-Verlauf je Version, Eingrenzen eines Rückschritts, Bench-Prüfung vor dem Test.

## Schon im SiCE-Repository

Unabhängig von BenchLab prüft SiCE bereits: Perft, `bench`-Gleichheit in der CI, WAC-Teststellungen, UCI- und Fuzz-Tests, Sanitizer, Selbstspiel mit und ohne Merkmal, Elo-Kalibrierung und lange Matches gegen Stockfish und Arasan.
