# Testframeworks für Schachengines im Vergleich

Stand: 27.12.2026 (BenchLab 0.14.0), die Spalte BenchLab am 31.12.2026 mit 0.40.7 durchgesehen; qapla-engine-tester am 30.12.2026 neu geprüft (0.7.0, BenchLab 0.27.6, [eigener Abschnitt](#qapla-engine-tester-070-gegen-benchlab-30122026)). Grundlage sind README, Dokumentation und teils Quelltext der Projekte; „?“ heißt nicht geprüft. Selbst ausprobiert (Linux, SiCE von `main`) wurden nur `fastchess --compliance`, `qapla-engine-tester --test` und ein kurzer SPRT mit Banksia. Daraus abgeleitete Wünsche stehen in [FEATURE_Request.md](FEATURE_Request.md).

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

Geprüft am 26.12.2026 (BenchLab-Spalte: Stand 27.12.2026) gegen die [Übersicht im Chess Programming Wiki](https://www.chessprogramming.org/Engine_Testing), eine von Michael eingefügte Zusammenfassung, die SiCE-SPEC samt Tests und die [SPEC von BenchLab](SPEC.md). „SiCE“ meint das SiCE-Repository (Befehle, Tests, Werkzeuge). ✓ vorhanden, ◐ teilweise, – fehlt.

| Testart | SiCE | BenchLab | Feature Request |
|---|:---:|:---:|---|
| Perft mit Referenzwerten (auch Kiwipete) | ✓ | ✓ | FR-17<br>ME-504 |
| `bench`-Knotenzahl als Fingerabdruck | ✓ | ✓ | FR-2<br>ME-489 |
| Zeitnot | ✓ | ✓ | FR-18<br>ME-505 |
| Volle Hashtabelle unter Last | – | ◐ | FR-18<br>ME-505 |
| Mattbewertungen | ✓ | – |  |
| Ungültige UCI-Eingaben (Fuzzing) | ✓ | ✓ | FR-18<br>ME-505 |
| Speicher- und Thread-Prüfer (Sanitizer, Valgrind) | ✓ | – |  |
| SPRT | ✓ | ✓ |  |
| Feste Partienzahl und Gauntlet | ◐ | ✓ | FR-3<br>ME-491 |
| STC, danach LTC | – | ✓ | FR-4<br>ME-492 |
| Feste Knotenzahl oder Tiefe im Match | ◐ | ✓ | FR-6<br>ME-493 |
| Eröffnungssätze | ✓ | ✓ | FR-11<br>ME-498 |
| Teststellungen Win at Chess | ✓ | ✓ | FR-9<br>ME-496 |
| Bratko-Kopec, LCT II, Strategic Test Suite | – | ◐ | FR-9<br>ME-496 |
| Statische Bewertung an Stellungen | ✓ | – |  |
| SPSA | ✓ | ✓ | FR-5<br>ME-490 |
| Texel-Tuning | ✓ | ◐ | FR-15 |
| NNUE-Training | – | – |  |
| Match-Statistik (Elo, LOS, Pentanomial) | ✓ | ✓ |  |
| Rangliste | – | ✓ |  |
| Wertung auf Rating-Listen (CCRL) | ◐ | – | FR-3<br>ME-491 |
| Partien gegen Menschen und Bots (Server) | ✓ | ◐ |  |
| Protokoll und Profiling | ◐ | – |  |
| Such-Statistiken (Trefferquoten der Heuristiken) | – | – |  |
| Ähnlichkeit zu anderen Engines | – | – |  |

Die genannten Feature Requests sind umgesetzt.

**Anmerkungen**

- **Perft mit Referenzwerten (auch Kiwipete):** SPEC TOOL-02, NFR-01; BenchLab im Prüflauf seit 0.5.0
- **`bench`-Knotenzahl als Fingerabdruck:** SPEC TOOL-01, CI auf drei Systemen; BenchLab prüft sie seit 0.3.0 vor dem SPRT
- **Zeitnot:** SiCE-Zeittests; BenchLab Stresstest mit 1 ms und Zeitverluste im Match
- **Volle Hashtabelle unter Last:** BenchLab sucht im Stresstest mit 1 MB Hash, kein Dauerlasttest
- **Mattbewertungen:** SRC-05, Mattlöser; engine-eigene Tests
- **Ungültige UCI-Eingaben (Fuzzing):** SiCE ERR-07, 10 000 Zeilen; BenchLab Stresstest
- **Speicher- und Thread-Prüfer (Sanitizer, Valgrind):** gehört zur Engine, nicht in BenchLab
- **Feste Partienzahl und Gauntlet:** BenchLab seit 0.4.0
- **STC, danach LTC:** BenchLab seit 0.4.0 mit `--ltc`
- **Feste Knotenzahl oder Tiefe im Match:** BenchLab seit 0.4.0
- **Eröffnungssätze:** EPD
- **Teststellungen Win at Chess:** SiCE 300 Stellungen, NFR-04; BenchLab `epd.py` mit eigener Datei
- **Bratko-Kopec, LCT II, Strategic Test Suite:** auswertbar, die Dateien liegen nicht bei (Lizenz vorher prüfen)
- **Statische Bewertung an Stellungen:** `eval`-Tests
- **Texel-Tuning:** SiCE `tuner`; BenchLab sammelt nur die Stellungen
- **NNUE-Training:** bewusst: SiCE ist ohne NNUE (ZIEL-01)
- **Match-Statistik (Elo, LOS, Pentanomial):** über fastchess
- **Rangliste:** Ordo
- **Wertung auf Rating-Listen (CCRL):** nur Schätzung; als Idee ME-347 im Backlog
- **Partien gegen Menschen und Bots (Server):** Lichess-Bot; BenchLab zeigt ihn an
- **Protokoll und Profiling:** Debug-Log, `speedtest`; kein fester Profiling-Ablauf
- **Such-Statistiken (Trefferquoten der Heuristiken):** nichts gefunden
- **Ähnlichkeit zu anderen Engines:** für SiCE bisher kein Bedarf

Zur eingefügten Zusammenfassung: Texel-Tuning ist schneller als SPSA, ersetzt es aber nicht. Texel passt die Bewertung an, SPSA die Suche.

Seit diesem Vergleich kamen in BenchLab dazu (nicht gegen die anderen Werkzeuge geprüft): Turnierseite mit Rundenturnier und Kreuztabelle (ME-734), Go-Läufe (ME-752 ff.), Auswertung der Lichess-Verluste (ME-823, ME-832, ME-838), Testübersicht mit Filter und Suche (ME-857, ME-889), Starten, Pausieren und Löschen aus der Warteschlange (ME-872), Koppeln per QR-Code (ME-873) und das Protokoll (ME-888).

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

- **Größte Featureabdeckung und meiste Testarten:** BenchLab. Es fehlt Verteilen auf mehrere Rechner. Aus Git baut es nur beim Versionsvergleich.
- **Unter den anderen:** OpenBench und qapla-engine-tester haben die meisten Features, qapla-engine-tester die meisten Testarten.
- **Am nächsten an BenchLab von den neu gefundenen:** EngineBattle und Maui (Oberfläche im Browser mit Live-Partien). Was sie haben und BenchLab fehlt: Spielen auf mehreren Rechnern (Maui), ein neues Match in der Oberfläche zusammenstellen (BenchLab startet dort nur vorbereitete Läufe) und Turniere nach Schweizer oder K.-o.-System (EngineBattle).
- **Einschränkung:** Die Tabellen stammen aus diesem Projekt und enthalten Zeilen, die nach den Features von BenchLab gewählt sind (etwa Tempomessung oder Bot-Partie). Die Zahlen gewichten nichts und sagen nichts über Reife: BenchLab ist neu, viele Teile liefen bisher nur unter Linux und mit wenigen Partien, Fishtest und OpenBench werden seit Jahren im großen Maßstab benutzt.

## Was beim Ausprobieren herauskam

- `fastchess --compliance` mit SiCE: alle 40 Schritte bestanden.
- `qapla-engine-tester --test numgames=10` mit SiCE (10+0,1, 2 gleichzeitig): 22 Prüfungen bestanden, keine durchgefallen, gut 6 Minuten. Darunter sind Punkte, die die SiCE-Tests nach Durchsicht der Dateinamen so nicht gebündelt haben (zufällige und ungültige Optionswerte, Zeitreserve, Angaben in den `info`-Zeilen). Laut Projekt ist macOS nur mit eigenem Bauen möglich und nicht zugesichert; ausprobiert wurde Linux.

- Banksia (Stand `main` vom 26.12.2026, unter Linux selbst gebaut, C++20 ohne weitere Abhängigkeiten): Die eigenen Selbsttests bestanden. Ein SPRT mit SiCE gegen SiCE (12 Partien, 5+0,05, EPD-Eröffnungen von BenchLab) lief durch, mit Pentanomial-Statistik, Tabelle und PGN.
  - Stärken: Gauntlet, Rundenturnier, K.-o. und Schweizer System, Fortsetzen unterbrochener Läufe, Probelauf (`-dry-run`), Einstellungen als JSON, Optionsnamen wie bei cutechess.
  - Nicht gefunden: SPSA, Prüfung der Engine auf UCI-Verhalten, EPD-Testsätze. `-perft` zählt mit der eigenen Zugerzeugung von Banksia und prüft nicht die Engine.
  - Die Messungen zu Zeitverlusten und Dauerbetrieb in `docs/comparison.md` stammen vom Autor und sind hier nicht nachgeprüft.
  - Folgerung: kein Grund, fastchess in BenchLab zu ersetzen; die Testseite liest die Ausgabe von fastchess. Für FR-3 (Gauntlet) wäre Banksia eine Alternative.

## qapla-engine-tester 0.7.0 gegen BenchLab (30.12.2026)

Verglichen: [qapla-engine-tester](https://github.com/Mangar2/qapla-engine-tester) 0.7.0 (Stand `7f9c956`) mit BenchLab 0.27.6. Unter Linux selbst gebaut und mit SiCE ausprobiert: `check/check.py` (mit `--test`, 4 Partien), ein SPRT mit 2 Partien und `--analysis` über diese. Der Rest stammt aus README und Parameterliste von qapla, nicht ausprobiert.

- Der Prüflauf von BenchLab läuft mit 0.7.0 unverändert und bestand: 24 Prüfungen (beim früheren Versuch 22). Neu ist die Prüfung der Optionsangaben; bei SiCE 140 Optionen ohne Verstoß.
- Neu in 0.7.0: Partienachanalyse, Chess960, je Engine eine eigene Bedenkzeitart, CLOP zeigt den Einfluss jedes Werts, Qapla-Bücher.

### Was qapla besser kann

- **Systeme und Installation**
  - qapla: Windows, Linux, macOS; fertiges Programm ohne weitere Pakete
  - BenchLab: Linux, macOS; Windows nur über WSL2 (ungetestet); braucht Python und fastchess
- **Engine-Verhalten prüfen**
  - qapla: viele Prüfungen zu Protokoll, Zeit, Ponder, `info`-Zeilen
  - BenchLab: nutzt dafür qapla, dazu Perft-Vergleich und Stresstest
- **Partien nachanalysieren**
  - qapla: ganze PGN-Dateien mit einer Engine, auch vom letzten Zug rückwärts
  - BenchLab: Wendepunkt verlorener Bot-Partien nur aus den Bewertungen des Bots selbst
- **Bedenkzeit**
  - qapla: je Engine verschieden; Uhr mit Zugzahl (40/x), feste Zeit je Zug, Knoten, Tiefe
  - BenchLab: Sekunden+Inkrement, Knoten oder Tiefe, für beide gleich
- **Vorzeitiges Werten**
  - qapla: Schwellen für Aufgabe und Remis einstellbar, mit Probemodus, der nur mitzählt
  - BenchLab: feste Schwellen, nur ein oder aus
- **Ponder und XBoard**
  - qapla: beides
  - BenchLab: keins von beiden
- **Kleine Testläufe ohne Zusatzprogramme**
  - qapla: eigene Partiesteuerung
  - BenchLab: Partien laufen über fastchess
- **CLOP**
  - qapla: vorhanden
  - BenchLab: Bayes-Optimierung an seiner Stelle

Nicht bei qapla gefunden: Zuschauerseite, Live-Bretter im Browser, Warteschlange, Tempomessung mit Ruhe auf dem Rechner, Elo-Verlauf je Version, Eingrenzen eines Rückschritts, Bench-Prüfung vor dem Test.

### Was BenchLab übernehmen könnte

Von Michael am 30.12.2026 freigegeben und in 0.29.0 gebaut (ME-838 bis ME-840). Die Tabellen dieses Abschnitts beschreiben den Stand davor (0.27.6).

1. Verlorene Bot-Partien mit `qapla-engine-tester --analysis` rückwärts nachrechnen, wenn es installiert ist, und das Ergebnis in der Ansicht „Results“ neben den Wendepunkt stellen
   - Nutzen: zeigt, wo die Partie wirklich kippte, auch wenn der Bot es damals nicht sah
   - Aufwand: mittel
2. Eigene Bedenkzeit je Seite und feste Zeit je Zug (fastchess kann beides je Engine)
   - Nutzen: Tests mit Zeitvorgabe, Messen, was mehr Zeit bringt
   - Aufwand: klein
3. Schwellen für Aufgabe und Remis einstellbar, dazu ein Probelauf, der falsch gewertete Partien zählt
   - Nutzen: prüfen, ob das vorzeitige Werten Ergebnisse verfälscht
   - Aufwand: klein bis mittel

Nicht vorgeschlagen: CLOP (Bayes deckt das ab), XBoard (für SiCE nicht nötig), Qapla-Bücher, eigene Partiesteuerung statt fastchess. Ponder-Partien wären für den Lichess-Bot interessant, fastchess scheint Ponder aber nicht zu unterstützen (im Quelltext nichts gefunden), dafür wäre ein anderer Partieverwalter nötig. Windows ohne WSL2 ist ein eigenes, noch nicht entschiedenes Thema.

## Schon im SiCE-Repository

Unabhängig von BenchLab prüft SiCE bereits: Perft, `bench`-Gleichheit in der CI, WAC-Teststellungen, UCI- und Fuzz-Tests, Sanitizer, Selbstspiel mit und ohne Merkmal, Elo-Kalibrierung und lange Matches gegen Stockfish und Arasan.
