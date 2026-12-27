# Feature Requests für BenchLab

Stand: 27.12.2026. Abgeleitet aus [COMPETITORS.md](COMPETITORS.md). Das sind Vorschläge: Umgesetzt wird
erst, was Michael freigibt; dann bekommt jeder Punkt ein Linear-Issue. **Stand 0.14.0:
FR-1 bis FR-40 sind umgesetzt**, offen sind FR-41 (noch nicht freigegeben) und das Verteilen auf mehrere Rechner (zurückgestellt). Aufwand ist eine grobe
Schätzung (klein, mittel, groß).

## Zuerst (großer Nutzen für SiCE)

FR-1, FR-2 und FR-5 sind seit 0.3.0 umgesetzt, FR-3, FR-4, FR-6, FR-7, FR-10, FR-11 und FR-12 seit
0.4.0, FR-8, FR-9, FR-17 und FR-18 seit 0.5.0, FR-13 bis FR-16 seit 0.6.0 (FR-14 als Bayes-Optimierung,
nicht CLOP). FR-19 ist seit 0.8.0 umgesetzt.
FR-37 (Chess960) ist seit 0.12.0 gebaut.

| Nr. | Feature | Vorbild | Nutzen | Aufwand |
|---|---|---|---|---|
| FR-1 | **Engine-Prüflauf:** ein Befehl, der `fastchess --compliance` und, wenn installiert, `qapla-engine-tester --test` ausführt und das Ergebnis speichert | fastchess, qapla | findet Protokoll-, Zeit- und Optionsfehler vor einem Release | klein |
| FR-2 | **Bench-Prüfung beim Start eines SPRT:** `bench` beider Programme messen, festhalten, auf der Seite zeigen; Abbruch, wenn eine angegebene Zahl nicht stimmt, Hinweis bei gleicher Zahl | OpenBench, Fishtest | verhindert Tests mit dem falschen oder unveränderten Programm | klein |
| FR-3 | **Match mit fester Partienzahl und Gauntlet** gegen mehrere fremde Engines, mit Elo und Fehlerbereich | fastchess, qapla, Crucible | Spielstärke eines Releases messen; heute nur mit eigenen Skripten | mittel |
| FR-4 | **Bestätigung bei langer Bedenkzeit:** besteht ein Test kurz, startet derselbe mit langer Bedenkzeit | Fishtest | schützt vor Änderungen, die nur bei Blitz helfen | klein |
| FR-5 | **SPSA robuster:** Eröffnungen aus einer EPD-Datei statt 12 fester Zugfolgen, Partien über fastchess oder wenigstens mit Abbruchregeln, Zeitüberschreitungen getrennt zählen | qapla, OpenBench, weather-factory | weniger Rauschen, schnellere und verlässlichere Ergebnisse | mittel |

## Danach

| Nr. | Feature | Vorbild | Nutzen | Aufwand |
|---|---|---|---|---|
| FR-6 | Matches mit **fester Knotenzahl oder Tiefe** (`--nodes`, `--depth`), auf der Seite deutlich gekennzeichnet | fastchess | schnelle Vorprüfung von Bewertungsänderungen; sagt nichts über Tempoverluste | klein |
| FR-7 | **SPRT-Vorschau:** erwartete Partienzahl und Dauer je angenommener Elo-Differenz | Fishtest, qapla | entscheiden, ob sich ein Test lohnt | klein |
| FR-8 | **Parallelitätsprüfung:** Streuung der Knoten je Sekunde bei 1 bis n gleichzeitigen Partien | qapla `--systemtest` | die passende Zahl Partien für den Testrechner finden | mittel |
| FR-9 | **EPD-Testsätze** auswerten und den Verlauf je Version zeigen (Win at Chess, Bratko-Kopec, Strategic Test Suite; Lizenzen vorher prüfen) | qapla `--epd` | Taktik und Endspiel zwischen Versionen vergleichen (kein Ersatz für SPRT) | mittel |
| FR-10 | **Abbruch nach Syzygy-Tabellen** (`--tb <Ordner>`) | fastchess, OpenBench | kürzere Partien; aus, wenn Endspiele getestet werden | klein |
| FR-11 | **Eröffnungen aus PGN** | fastchess | vorhandene Bücher direkt nutzen | klein |
| FR-12 | **Latenz und Zeitreserve** je Partie auswerten und warnen | fastchess `latency`, qapla | Zeitverluste erklären | klein |
| FR-17 | **Perft-Prüfung** für jede Engine mit `go perft`: Referenzstellungen mit bekannten Knotenzahlen vergleichen | Chess Programming Wiki, qapla `--perft` | findet Zugfehler vor jedem Match | klein |
| FR-18 | **Stresstest:** zufällige und kaputte UCI-Eingaben, sehr kurze Bedenkzeit, kleinste Hashtabelle unter langer Suche | SiCE `tests/tools/fuzz`, qapla `--test` | findet Abstürze und Hänger ohne ganzes Match | mittel |

## Später oder nur bei Bedarf

| Nr. | Feature | Vorbild | Warum später | Aufwand |
|---|---|---|---|---|
| FR-13 | Versionen-Verlauf und Eingrenzen eines Rückschritts auf einen Commit | Crucible | BenchLab müsste selbst bauen | groß |
| FR-14 | CLOP oder Bayes-Optimierung für 1 bis 3 Werte | qapla, chess-tuning-tools | geht bis dahin mit diesen Werkzeugen direkt | mittel |
| FR-15 | Stellungen für das Bewertungstuning aus gespielten Partien sammeln | OpenBench, c-chess-cli | SiCE hat `datagen` und eigene Skripte | mittel |
| FR-16 | Live-Daten aus `fastchess -events` statt aus dem großen Protokoll | fastchess | braucht eine neue fastchess-Version; heutiger Weg funktioniert | mittel |

## KI-Anbindung

Von Michael am 27.12.2026 freigegeben und in 0.8.0 gebaut (`mcp/benchlab_mcp.py`).

| Nr. | Feature | Vorbild | Nutzen | Aufwand |
|---|---|---|---|---|
| FR-19 | **MCP-Server für BenchLab:** eine KI (etwa Claude oder Vibe) legt Tests an, fragt den Stand ab und wertet Ergebnisse aus; Starten und Abbrechen sind abgesichert. Einfachere Vorstufe: JSON-Ausgabe der Befehle für jede KI mit Terminal | Fishtest, qapla (`--mcp`) | Tests ohne Handarbeit steuern und auswerten | mittel |

## Ideen aus EngineBattle, Maui, Colosseum CLI und Zugbench

Von Michael am 27.12.2026 ins Backlog genommen und am selben Tag freigegeben; in 0.9.0 gebaut, außer
FR-37 (Chess960, zunächst zurückgestellt, dann freigegeben und in 0.12.0 gebaut). Grundlage der Ideen ist nur die Dokumentation der vier
Projekte, ausprobiert wurde keines.

### Dashboards und Darstellung

| Nr. | Feature | Vorbild | Nutzen | Aufwand |
|---|---|---|---|---|
| FR-20 | **SPRT-Ansicht mit Pentanomial-Balken, LOS und normalisiertem Elo** (Paare mit 0 bis 2 Punkten, ausgeglichene Paare) | Maui, Zugbench | zeigt, woraus der LLR entsteht | klein |
| FR-21 | **Bewertungsverlauf beider Engines** in der Nachspiel- und Live-Ansicht, mit Klick auf den Zug; Stellen, an denen sie uneins sind, sind sichtbar | Maui, EngineBattle | Fehleinschätzungen der neuen Fassung finden | mittel |
| FR-22 | **Zeit, Knoten und Tiefe je Zugnummer** als Diagramm, je Engine | EngineBattle, Zugbench | Zeiteinteilung beurteilen, Ursachen von Zeitverlusten | mittel |
| FR-23 | **Partienliste mit Filtern** nach Engine, Ergebnis und Ende (alle Niederlagen, alle Zeitverluste), von dort nachspielen | Maui | die interessanten Partien sofort finden | klein |
| FR-24 | **Kreuztabelle und Punkteverlauf** bei Gauntlet und Rundenturnier | Maui, EngineBattle | Gegnervergleich auf einen Blick | klein |
| FR-25 | **SPSA-Übersicht in einem Diagramm:** Abweichung vom Start je Parameter, auf die Schrittweite bezogen, die stärksten hervorgehoben; Werte zum Kopieren und fertiger SPRT-Befehl zum Bestätigen | Maui, Colosseum CLI | erkennen, was sich lernt und was nur wandert | mittel |
| FR-26 | **Bayes-Ansicht:** vermutete Landschaft, Verlauf der besten Werte, Wichtigkeit der Parameter | EngineBattle | Ergebnis der Optimierung beurteilen | mittel |
| FR-27 | **Rangliste mit Fehlerbalken und Sicherheit der Reihenfolge (CFS)**, dazu Weiß-Vorteil und Remisquote | EngineBattle | sagt, ob ein Platz vor dem nächsten belastbar ist | mittel |

### Tests und Werkzeuge

| Nr. | Feature | Vorbild | Nutzen | Aufwand |
|---|---|---|---|---|
| FR-28 | **Fremdlast erkennen:** vor und während eines Laufs melden, wenn anderes die Rechenkerne belegt, und beim Lauf festhalten | Colosseum CLI, Maui | verfälschte Ergebnisse erkennen | mittel |
| FR-29 | **Eichlauf:** dieselbe Engine gegen sich selbst, Ergebnis muss um null liegen | Colosseum CLI | Fehler im Testaufbau finden | klein |
| FR-30 | **Tempovergleich A/B** bei fester Knotenzahl, auch mit mehreren Threads | Colosseum CLI | zwei Builds im Tempo sauber vergleichen | mittel |
| FR-31 | **Perft-Eingrenzung:** weicht die Zahl ab, bis zur fehlerhaften Stellung und zum fehlenden oder falschen Zug absteigen | Zugbench | Fehler im Zuggenerator in Sekunden finden | mittel |
| FR-32 | **Elo-Schätzung in Partien** gegen Stockfish mit festen `UCI_Elo`-Stufen | Zugbench | grobe Einordnung eines Releases | mittel |
| FR-33 | **Erste Abweichung finden:** wo spielen zwei Fassungen in gleichen Partien erstmals anders | EngineBattle | zeigt, was eine Änderung am Spiel bewirkt | mittel |
| FR-34 | **Eröffnungsdatei prüfen:** doppelte und zu einseitige Stellungen melden | EngineBattle, Colosseum CLI | bessere Eröffnungen, weniger Rauschen | klein |
| FR-35 | **Ausgabe als JSON** für alle Befehle | Zugbench, Colosseum CLI, EngineBattle | Skripte und KI ohne Textauswertung | klein |
| FR-36 | **GitHub Action** für Engine-Prüflauf, Perft und kurzen SPRT | Zugbench | Fehler schon beim Push finden | mittel |
| FR-37 | **Chess960** in Match, Prüflauf und Brettanzeige | EngineBattle, Zugbench | Engines mit Chess960 testen | groß |
| FR-38 | **Tests aus der Weboberfläche starten und anhalten.** Braucht vorher eine Anmeldung, die Seite liest heute nur | Maui, EngineBattle | Bedienung ohne Terminal | groß |

### Trainingsdaten

Von Michael am 27.12.2026 freigegeben und in 0.9.0 gebaut (`tune/datagen.py`).

| Nr. | Feature | Vorbild | Nutzen | Aufwand |
|---|---|---|---|---|
| FR-39 | **Trainingsdaten gezielt erzeugen:** Selbstspiel mit fester Knotenzahl und Zufallseröffnungen in großer Menge, je Stellung Suchbewertung und Partieergebnis; lässt sich anhalten und fortsetzen. Ergänzt `tune/positions.py`, das nur fertige Partien liest | OpenBench, c-chess-cli, SiCE `datagen` | genug Stellungen für das Texel-Tuning ohne eigenes `datagen` in der Engine | mittel |

Elo-Schätzung aus Teststellungen (Zugbench), Puzzletests (EngineBattle) und Turniere nach Schweizer
oder K.-o.-System (EngineBattle) sind bewusst nicht aufgenommen: Sie helfen beim Verbessern einer
Engine wenig, oder `epd.py` deckt sie ab.

## Bedenkzeit und Rechnertempo

Von Michael am 27.12.2026 ins Backlog genommen, am selben Tag freigegeben und in 0.10.0 gebaut
(`sprt.py nps`, `reference_nps`).

| Nr. | Feature | Vorbild | Nutzen | Aufwand |
|---|---|---|---|---|
| FR-40 | **Bedenkzeit ans Rechnertempo anpassen:** vor dem Lauf das Tempo mit `bench` messen und die Bedenkzeit im Verhältnis zu einem Bezugswert skalieren; Tempo und verwendete Zeit beim Lauf festhalten | Fishtest, OpenBench | Ergebnisse von verschieden schnellen Rechnern (Mac mini, iMac) sind vergleichbar | mittel |

## Warteschlange

Von Michael am 27.12.2026 als Feature-Request aufgenommen (ME-600), noch nicht zur Umsetzung freigegeben.

| Nr. | Feature | Vorbild | Nutzen | Aufwand |
|---|---|---|---|---|
| FR-41 | **Warteschlange per Klick umsortieren:** geplante Tests auf der Zuschauerseite nach oben oder unten schieben, mit `--allow-control` und Token. Heute bestimmt die Warteschlangendatei die Reihenfolge, und sie wirkt nur auf die Anzeige samt geschätzter Zeiten; ob BenchLab danach auch Tests selbst starten soll, ist offen | Wunsch Michael | Reihenfolge ändern, ohne die Datei von Hand zu bearbeiten | mittel (nur Anzeige), groß (mit automatischem Start) |

## Nicht vorgeschlagen

- **Verteiltes Testen** (Fishtest, OpenBench, auch Maui): laut [SPEC.md](SPEC.md) nicht Ziel,
  solange nur ein Rechner testet (von Michael am 27.12.2026 zurückgestellt). Kommt ein zweiter Rechner dauerhaft dazu, ist OpenBench die
  naheliegende Wahl statt eines Nachbaus.
