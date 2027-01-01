# Feature Requests für BenchLab

Stand: 01.01.2027 (BenchLab 0.49.2). Die Punkte FR-1 bis FR-41 sind aus [COMPETITORS.md](COMPETITORS.md)
abgeleitet, die späteren Wünsche kamen beim Benutzen dazu. Jeder Punkt nennt sein Linear-Issue und
seinen Stand. Umgesetzt wird erst, was Michael freigibt. Aufwand ist eine grobe Schätzung (klein,
mittel, groß).

**Erledigt:** alle 41 nummerierten Punkte und alle unten genannten späteren Wünsche.

## Noch offen

| Linear | Wunsch | Stand |
|---|---|---|
| ME-596 | gitignore prüfen | offen |
| ME-598 | Discord-Kanäle anlegen (news, help, bugs-and-ideas, results) | offen |
| ME-604 | Logo auf der Startseite des GitHub-Repositorys | offen |
| ME-886 | Eröffnungsbücher auswählen und nachladen (auch Stockfish-Books) | Idee, nicht freigegeben |
| – | Verteiltes Testen auf mehreren Rechnern | zurückgestellt, kein Issue |

## Zuerst (großer Nutzen für SiCE)

FR-1, FR-2 und FR-5 sind seit 0.3.0 umgesetzt, FR-3, FR-4, FR-6, FR-7, FR-10, FR-11 und FR-12 seit
0.4.0, FR-8, FR-9, FR-17 und FR-18 seit 0.5.0, FR-13 bis FR-16 seit 0.6.0 (FR-14 als Bayes-Optimierung,
nicht CLOP). FR-19 ist seit 0.8.0 umgesetzt.
FR-37 (Chess960) ist seit 0.12.0 gebaut.

| Nr. | Feature | Vorbild | Nutzen | Aufwand | Linear | Stand |
|---|---|---|---|---|---|---|
| FR-1 | **Engine-Prüflauf:** ein Befehl, der `fastchess --compliance` und, wenn installiert, `qapla-engine-tester --test` ausführt und das Ergebnis speichert | fastchess, qapla | findet Protokoll-, Zeit- und Optionsfehler vor einem Release | klein | ME-488 | erledigt (0.3.0) |
| FR-2 | **Bench-Prüfung beim Start eines SPRT:** `bench` beider Programme messen, festhalten, auf der Seite zeigen; Abbruch, wenn eine angegebene Zahl nicht stimmt, Hinweis bei gleicher Zahl | OpenBench, Fishtest | verhindert Tests mit dem falschen oder unveränderten Programm | klein | ME-489 | erledigt (0.3.0) |
| FR-3 | **Match mit fester Partienzahl und Gauntlet** gegen mehrere fremde Engines, mit Elo und Fehlerbereich | fastchess, qapla, Crucible | Spielstärke eines Releases messen; heute nur mit eigenen Skripten | mittel | ME-491 | erledigt (0.4.0) |
| FR-4 | **Bestätigung bei langer Bedenkzeit:** besteht ein Test kurz, startet derselbe mit langer Bedenkzeit | Fishtest | schützt vor Änderungen, die nur bei Blitz helfen | klein | ME-492 | erledigt (0.4.0) |
| FR-5 | **SPSA robuster:** Eröffnungen aus einer EPD-Datei statt 12 fester Zugfolgen, Partien über fastchess oder wenigstens mit Abbruchregeln, Zeitüberschreitungen getrennt zählen | qapla, OpenBench, weather-factory | weniger Rauschen, schnellere und verlässlichere Ergebnisse | mittel | ME-490 | erledigt (0.3.0) |

## Danach

| Nr. | Feature | Vorbild | Nutzen | Aufwand | Linear | Stand |
|---|---|---|---|---|---|---|
| FR-6 | Matches mit **fester Knotenzahl oder Tiefe** (`--nodes`, `--depth`), auf der Seite deutlich gekennzeichnet | fastchess | schnelle Vorprüfung von Bewertungsänderungen; sagt nichts über Tempoverluste | klein | ME-493 | erledigt (0.4.0) |
| FR-7 | **SPRT-Vorschau:** erwartete Partienzahl und Dauer je angenommener Elo-Differenz | Fishtest, qapla | entscheiden, ob sich ein Test lohnt | klein | ME-494 | erledigt (0.4.0) |
| FR-8 | **Parallelitätsprüfung:** Streuung der Knoten je Sekunde bei 1 bis n gleichzeitigen Partien | qapla `--systemtest` | die passende Zahl Partien für den Testrechner finden | mittel | ME-495 | erledigt (0.5.0) |
| FR-9 | **EPD-Testsätze** auswerten und den Verlauf je Version zeigen (Win at Chess, Bratko-Kopec, Strategic Test Suite; Lizenzen vorher prüfen) | qapla `--epd` | Taktik und Endspiel zwischen Versionen vergleichen (kein Ersatz für SPRT) | mittel | ME-496 | erledigt (0.5.0) |
| FR-10 | **Abbruch nach Syzygy-Tabellen** (`--tb <Ordner>`) | fastchess, OpenBench | kürzere Partien; aus, wenn Endspiele getestet werden | klein | ME-497 | erledigt (0.4.0) |
| FR-11 | **Eröffnungen aus PGN** | fastchess | vorhandene Bücher direkt nutzen | klein | ME-498 | erledigt (0.4.0) |
| FR-12 | **Latenz und Zeitreserve** je Partie auswerten und warnen | fastchess `latency`, qapla | Zeitverluste erklären | klein | ME-499 | erledigt (0.4.0) |
| FR-17 | **Perft-Prüfung** für jede Engine mit `go perft`: Referenzstellungen mit bekannten Knotenzahlen vergleichen | Chess Programming Wiki, qapla `--perft` | findet Zugfehler vor jedem Match | klein | ME-504 | erledigt (0.5.0) |
| FR-18 | **Stresstest:** zufällige und kaputte UCI-Eingaben, sehr kurze Bedenkzeit, kleinste Hashtabelle unter langer Suche | SiCE `tests/tools/fuzz`, qapla `--test` | findet Abstürze und Hänger ohne ganzes Match | mittel | ME-505 | erledigt (0.5.0) |

## Später oder nur bei Bedarf

| Nr. | Feature | Vorbild | Warum später | Aufwand | Linear | Stand |
|---|---|---|---|---|---|---|
| FR-13 | Versionen-Verlauf und Eingrenzen eines Rückschritts auf einen Commit | Crucible | BenchLab müsste selbst bauen | groß | ME-500 | erledigt (0.6.0) |
| FR-14 | CLOP oder Bayes-Optimierung für 1 bis 3 Werte | qapla, chess-tuning-tools | geht bis dahin mit diesen Werkzeugen direkt | mittel | ME-501 | erledigt (0.6.0) |
| FR-15 | Stellungen für das Bewertungstuning aus gespielten Partien sammeln | OpenBench, c-chess-cli | SiCE hat `datagen` und eigene Skripte | mittel | ME-502 | erledigt (0.6.0) |
| FR-16 | Live-Daten aus `fastchess -events` statt aus dem großen Protokoll | fastchess | braucht eine neue fastchess-Version; heutiger Weg funktioniert | mittel | ME-503 | erledigt (0.6.0) |

## KI-Anbindung

Von Michael am 27.12.2026 freigegeben und in 0.8.0 gebaut (`mcp/benchlab_mcp.py`).

| Nr. | Feature | Vorbild | Nutzen | Aufwand | Linear | Stand |
|---|---|---|---|---|---|---|
| FR-19 | **MCP-Server für BenchLab:** eine KI (etwa Claude oder Vibe) legt Tests an, fragt den Stand ab und wertet Ergebnisse aus; Starten und Abbrechen sind abgesichert. Einfachere Vorstufe: JSON-Ausgabe der Befehle für jede KI mit Terminal | Fishtest, qapla (`--mcp`) | Tests ohne Handarbeit steuern und auswerten | mittel | ME-518 | erledigt (0.8.0) |

## Ideen aus EngineBattle, Maui, Colosseum CLI und Zugbench

Von Michael am 27.12.2026 ins Backlog genommen und am selben Tag freigegeben; in 0.9.0 gebaut, außer
FR-37 (Chess960, zunächst zurückgestellt, dann freigegeben und in 0.12.0 gebaut). Grundlage der Ideen ist nur die Dokumentation der vier
Projekte, ausprobiert wurde keines.

### Dashboards und Darstellung

| Nr. | Feature | Vorbild | Nutzen | Aufwand | Linear | Stand |
|---|---|---|---|---|---|---|
| FR-20 | **SPRT-Ansicht mit Pentanomial-Balken, LOS und normalisiertem Elo** (Paare mit 0 bis 2 Punkten, ausgeglichene Paare) | Maui, Zugbench | zeigt, woraus der LLR entsteht | klein | ME-527 | erledigt (0.9.0) |
| FR-21 | **Bewertungsverlauf beider Engines** in der Nachspiel- und Live-Ansicht, mit Klick auf den Zug; Stellen, an denen sie uneins sind, sind sichtbar | Maui, EngineBattle | Fehleinschätzungen der neuen Fassung finden | mittel | ME-528 | erledigt (0.9.0) |
| FR-22 | **Zeit, Knoten und Tiefe je Zugnummer** als Diagramm, je Engine | EngineBattle, Zugbench | Zeiteinteilung beurteilen, Ursachen von Zeitverlusten | mittel | ME-529 | erledigt (0.9.0) |
| FR-23 | **Partienliste mit Filtern** nach Engine, Ergebnis und Ende (alle Niederlagen, alle Zeitverluste), von dort nachspielen | Maui | die interessanten Partien sofort finden | klein | ME-530 | erledigt (0.9.0) |
| FR-24 | **Kreuztabelle und Punkteverlauf** bei Gauntlet und Rundenturnier | Maui, EngineBattle | Gegnervergleich auf einen Blick | klein | ME-531 | erledigt (0.9.0) |
| FR-25 | **SPSA-Übersicht in einem Diagramm:** Abweichung vom Start je Parameter, auf die Schrittweite bezogen, die stärksten hervorgehoben; Werte zum Kopieren und fertiger SPRT-Befehl zum Bestätigen | Maui, Colosseum CLI | erkennen, was sich lernt und was nur wandert | mittel | ME-532 | erledigt (0.9.0) |
| FR-26 | **Bayes-Ansicht:** vermutete Landschaft, Verlauf der besten Werte, Wichtigkeit der Parameter | EngineBattle | Ergebnis der Optimierung beurteilen | mittel | ME-533 | erledigt (0.9.0) |
| FR-27 | **Rangliste mit Fehlerbalken und Sicherheit der Reihenfolge (CFS)**, dazu Weiß-Vorteil und Remisquote | EngineBattle | sagt, ob ein Platz vor dem nächsten belastbar ist | mittel | ME-534 | erledigt (0.9.0) |

### Tests und Werkzeuge

| Nr. | Feature | Vorbild | Nutzen | Aufwand | Linear | Stand |
|---|---|---|---|---|---|---|
| FR-28 | **Fremdlast erkennen:** vor und während eines Laufs melden, wenn anderes die Rechenkerne belegt, und beim Lauf festhalten | Colosseum CLI, Maui | verfälschte Ergebnisse erkennen | mittel | ME-535 | erledigt (0.9.0) |
| FR-29 | **Eichlauf:** dieselbe Engine gegen sich selbst, Ergebnis muss um null liegen | Colosseum CLI | Fehler im Testaufbau finden | klein | ME-536 | erledigt (0.9.0) |
| FR-30 | **Tempovergleich A/B** bei fester Knotenzahl, auch mit mehreren Threads | Colosseum CLI | zwei Builds im Tempo sauber vergleichen | mittel | ME-537 | erledigt (0.9.0) |
| FR-31 | **Perft-Eingrenzung:** weicht die Zahl ab, bis zur fehlerhaften Stellung und zum fehlenden oder falschen Zug absteigen | Zugbench | Fehler im Zuggenerator in Sekunden finden | mittel | ME-538 | erledigt (0.9.0) |
| FR-32 | **Elo-Schätzung in Partien** gegen Stockfish mit festen `UCI_Elo`-Stufen | Zugbench | grobe Einordnung eines Releases | mittel | ME-539 | erledigt (0.9.0) |
| FR-33 | **Erste Abweichung finden:** wo spielen zwei Fassungen in gleichen Partien erstmals anders | EngineBattle | zeigt, was eine Änderung am Spiel bewirkt | mittel | ME-540 | erledigt (0.9.0) |
| FR-34 | **Eröffnungsdatei prüfen:** doppelte und zu einseitige Stellungen melden | EngineBattle, Colosseum CLI | bessere Eröffnungen, weniger Rauschen | klein | ME-541 | erledigt (0.9.0) |
| FR-35 | **Ausgabe als JSON** für alle Befehle | Zugbench, Colosseum CLI, EngineBattle | Skripte und KI ohne Textauswertung | klein | ME-542 | erledigt (0.9.0) |
| FR-36 | **GitHub Action** für Engine-Prüflauf, Perft und kurzen SPRT | Zugbench | Fehler schon beim Push finden | mittel | ME-543 | erledigt (0.9.0) |
| FR-37 | **Chess960** in Match, Prüflauf und Brettanzeige | EngineBattle, Zugbench | Engines mit Chess960 testen | groß | ME-544 | erledigt (0.12.0) |
| FR-38 | **Tests aus der Weboberfläche starten und anhalten.** Braucht vorher eine Anmeldung, die Seite liest heute nur | Maui, EngineBattle | Bedienung ohne Terminal | groß | ME-545 | erledigt (0.9.0) |

### Trainingsdaten

Von Michael am 27.12.2026 freigegeben und in 0.9.0 gebaut (`tune/datagen.py`).

| Nr. | Feature | Vorbild | Nutzen | Aufwand | Linear | Stand |
|---|---|---|---|---|---|---|
| FR-39 | **Trainingsdaten gezielt erzeugen:** Selbstspiel mit fester Knotenzahl und Zufallseröffnungen in großer Menge, je Stellung Suchbewertung und Partieergebnis; lässt sich anhalten und fortsetzen. Ergänzt `tune/positions.py`, das nur fertige Partien liest | OpenBench, c-chess-cli, SiCE `datagen` | genug Stellungen für das Texel-Tuning ohne eigenes `datagen` in der Engine | mittel | ME-546 | erledigt (0.9.0) |

Elo-Schätzung aus Teststellungen (Zugbench) und Puzzletests (EngineBattle) sind bewusst nicht
aufgenommen: Sie helfen beim Verbessern einer Engine wenig, oder `epd.py` deckt sie ab. Turniere nach
Schweizer und K.-o.-System standen zuerst auch hier und sind seit 0.45.0 gebaut.

## Bedenkzeit und Rechnertempo

Von Michael am 27.12.2026 ins Backlog genommen, am selben Tag freigegeben und in 0.10.0 gebaut
(`sprt.py nps`, `reference_nps`).

| Nr. | Feature | Vorbild | Nutzen | Aufwand | Linear | Stand |
|---|---|---|---|---|---|---|
| FR-40 | **Bedenkzeit ans Rechnertempo anpassen:** vor dem Lauf das Tempo mit `bench` messen und die Bedenkzeit im Verhältnis zu einem Bezugswert skalieren; Tempo und verwendete Zeit beim Lauf festhalten | Fishtest, OpenBench | Ergebnisse von verschieden schnellen Rechnern (Mac mini, iMac) sind vergleichbar | mittel | ME-549 | erledigt (0.10.0) |

## Warteschlange

Von Michael am 27.12.2026 freigegeben und in 0.15.0 gebaut (ME-600, `watch/queuerun.py`).

| Nr. | Feature | Vorbild | Nutzen | Aufwand | Linear | Stand |
|---|---|---|---|---|---|---|
| FR-41 | **Warteschlange per Klick umsortieren:** geplante Tests auf der Zuschauerseite nach oben oder unten schieben, mit `--allow-control` und Token. Die Reihenfolge bestimmt auch, welcher vorbereitete Test als Nächstes startet | Wunsch Michael | Reihenfolge ändern, ohne die Datei von Hand zu bearbeiten | mittel (nur Anzeige), groß (mit automatischem Start) | ME-600 | erledigt (0.15.0) |

## Spätere Wünsche (nach FR-41 und außerhalb der Nummerierung)

Ohne FR-Nummer. Fehlerbehebungen und reine Testarbeiten stehen nicht hier, sondern in
[CHANGELOG.md](CHANGELOG.md) und Linear.

### Zuschauerseite und Dashboard

| Linear | Wunsch | Stand |
|---|---|---|
| ME-484 | Testseite auf Deutsch und Englisch | erledigt (0.2.0) |
| ME-519 bis ME-523 | Dashboards: Entwurf, laufender SPRT, SPSA-Parameter, Engine-Zustand, Gegnervergleich | erledigt (0.7.0) |
| ME-547 | Sprache nach Browser, Englisch als Standard, Seiten übersetzbar | erledigt (0.9.1) |
| ME-553 | Zuschauerseite neu gegliedert | erledigt (0.11.0) |
| ME-573 | Gleicher Kopfbalken mit Logo auf allen Seiten | erledigt (0.12.4) |
| ME-577 | Meldungen, Eröffnungsbilanz und Zugzeit-Diagramm | erledigt (0.13.0) |
| ME-580 | Warteschlange mit Sprunglinks und einklappbaren Gruppen | erledigt (0.14.0) |
| ME-601 | Versionsnummer auf der Zuschauerseite | erledigt (0.15.1) |
| ME-602 | Token bequem: Link mit Token, Token behalten | erledigt (0.15.2) |
| ME-653 | „Auffällige Partien“ und „Mehr Zahlen“ sichtbarer | erledigt (0.15.3) |
| ME-657 | Kleinere Live-Bretter, bis zu vier nebeneinander | erledigt (0.15.5) |
| ME-734 | Turnierseite mit Rundenturnier, Gauntlet und Kreuztabelle | erledigt (0.16.0) |
| ME-735 | Befehl `sprt.py tournament` | erledigt (0.16.1) |
| ME-744 | Aktuelle Elo der Engine | erledigt (0.17.0) |
| ME-745, ME-749 | Version auf jeder Seite, dann im Kopfbalken | erledigt (0.17.1 bis 0.17.2) |
| ME-750 | Versionsnummer feiner als der Name | erledigt (0.17.3) |
| ME-770 | Eingereihte Tests starten von selbst | erledigt (0.24.3) |
| ME-772 | Engine-Kacheln für Schach und Go | erledigt (0.25.0) |
| ME-774, ME-775 | Umschalter Schach/Go auf Dashboard und Turnierseite | erledigt (0.25.1 bis 0.25.2) |
| ME-818 | Verständlichere Kreuztabelle | erledigt (0.25.4) |
| ME-820 | Fertige Tests ausblenden | erledigt (0.26.1) |
| ME-828 | Sprachauswahl in der Kopfleiste | erledigt (0.27.1) |
| ME-831 | Kompaktere Lichess-Partie und Nachspielansicht | erledigt (0.27.2) |
| ME-833 | Einheitliche Dauerangaben | erledigt (0.27.3) |
| ME-834 | Kleinere Schrift der Zugfolgen | erledigt (0.27.4) |
| ME-835 | Eröffnungsbilanz mit Stockfish-Bewertung | erledigt (0.27.5) |
| ME-837 | Lichess-Ergebnisse und Verluste übersichtlicher | erledigt (0.27.6) |
| ME-845 bis ME-848 | Neuer Aufbau: Menü, „Jetzt“, Testliste, Turniere, Ergebnis-Reiter | erledigt (0.30.0 bis 0.33.0) |
| ME-853 | Alle Knöpfe flach | erledigt |
| ME-854 | Kasten „Testrechner“ immer offen | erledigt (0.33.1) |
| ME-856 | Ruhigere Anzeige des laufenden Tests, ohne Großbild-Knopf | erledigt (0.34.1) |
| ME-857 | Dichte Testliste wie bei OpenBench | erledigt (0.35.0) |
| ME-862 | Klick aufs Logo führt zur Startseite | erledigt (0.35.4) |
| ME-864 | „Alle Partien“ hinter einem Knopf | erledigt (0.35.5) |
| ME-866 | Ein Schalter Schach/Go für alle Seiten | erledigt (0.36.0) |
| ME-867 | Testübersicht auch für Go | erledigt (0.36.1) |
| ME-871 | Abschnitt heißt wieder „Warteschlange“ | erledigt (0.37.1) |
| ME-872 | Tests in der Warteschlange verschieben, starten, anhalten, zurücksetzen, löschen | erledigt (0.38.0) |
| ME-873 bis ME-875 | Geräte per QR-Code koppeln | erledigt (0.39.0 bis 0.39.1) |
| ME-878 | Neues Layout der Warteschlangen-Steuerung | erledigt (0.39.2) |
| ME-879 | Am Testrechner selbst ohne Token steuern | erledigt (0.39.2) |
| ME-881 | Gegner-Kacheln übersichtlicher | erledigt (0.39.4) |
| ME-882 | Dashboard-Reiter „Steuern“ entfernt | erledigt (0.39.5) |
| ME-883 | Aufklappbare Bereiche erkennbar | erledigt (0.39.5) |
| ME-885 | Karte „Diese Testseite ist BenchLab“ | erledigt (0.39.7) |
| ME-888 | Seite „Ereignisse“ (Protokoll) | erledigt (0.40.0) |
| ME-889 | Testübersicht mit Blättern, Filter und Suche | erledigt (0.40.1) |
| ME-890 | Knöpfe im Kopf oben rechts | erledigt (0.40.2) |
| ME-891 | Übersichtlicheres Protokoll | erledigt (0.40.2) |
| ME-892 | Neuer Satz auf der BenchLab-Karte | erledigt (0.40.3) |
| ME-897 | Seite „Jetzt“ bleibt beim Zuschauen ruhig | erledigt (0.40.6) |

### Auswertung und Matches

| Linear | Wunsch | Stand |
|---|---|---|
| ME-823 | Lichess-Verluste nach Phase, Eröffnung und Restzeit | erledigt (0.26.0) |
| ME-824 | Lichess-Ergebnisse nach Farbe, Zeitklasse und Buch | erledigt (0.27.0) |
| ME-825 | Elo-Kurve über die Versionen mit Fehlerbalken | erledigt (0.27.0) |
| ME-826 | Eröffnungsstatistik aus allen Testpartien | erledigt (0.27.0) |
| ME-827 | Einfluss der Werte im Bayes-Lauf als Bild | erledigt (0.27.0) |
| ME-832 | Verschenkte Gewinnstellungen und Vergleich mit Remis und Siegen | erledigt (0.28.0) |
| ME-838 | Verlorene Bot-Partien rückwärts nachrechnen | erledigt (0.29.0) |
| ME-839 | Eigene Bedenkzeit je Seite und feste Zeit je Zug | erledigt (0.29.0) |
| ME-840 | Einstellbare Schwellen für Aufgabe und Remis | erledigt (0.29.0) |
| ME-910 | Bayes-Optimierung wertet Partiepaare | erledigt (0.41.0) |
| ME-911 | Bayes-Optimierung mit bis zu acht Werten, log-Bereichen und Auswahlwerten | erledigt (0.41.0) |
| ME-905 | Mattaufgaben (dm) in Testsätzen auswerten | erledigt (0.42.0) |
| ME-906 | Sanitizer-Meldungen erkennen und UCI-Protokoll im Prüflauf | erledigt (0.42.0) |
| ME-907 | Statische Bewertung auf Spiegelsymmetrie prüfen | erledigt (0.42.0) |
| ME-908 | Suchvergleich zweier Builds bei fester Tiefe | erledigt (0.42.0) |

### Go

| Linear | Wunsch | Stand |
|---|---|---|
| ME-752 | Go-Läufe von sigo-match anzeigen | erledigt (0.18.0) |
| ME-753 | Turnierseite für Go | erledigt (0.18.0) |
| ME-756 | Fortschritt, Bedenkzeit und LLR-Grenzen | erledigt (0.18.1) |
| ME-757 | Go-Brett für laufende Partien | erledigt (0.19.0) |
| ME-759 | Seiten ohne Schach-Teile bei reinen Go-Ordnern | erledigt (0.20.1) |
| ME-765 | Go-Läufe in der Warteschlange | erledigt (0.22.0) |
| ME-766 | Dashboard mit Go-Daten | erledigt (0.23.0) |
| ME-767 | SPSA und Bayes für Go-Engines | erledigt (0.24.0) |
| ME-771 | Dashboard-Ansicht „Partien“ für Go | erledigt (0.24.4) |
| ME-777 | Elo-Kacheln je Go-Paarung | erledigt (0.25.3) |
| ME-842 | OGS-Bot (SiGo) wie den Lichess-Bot anzeigen | erledigt (0.34.0) |
| ME-868 | Go-Partie nachspielen mit Zugzeiten | erledigt (0.36.2) |
| ME-869 | Go-Partien automatisch auswerten | erledigt (0.37.0) |

### KI-Anbindung

| Linear | Wunsch | Stand |
|---|---|---|
| ME-760 bis ME-763 | MCP: laufende Tests, Matches außerhalb von `runs/`, Optimierungen, Warteschlange | erledigt (0.21.0) |

### Webseite

| Linear | Wunsch | Stand |
|---|---|---|
| ME-555 | Webseite in Deutsch und Englisch | erledigt (0.12.2) |
| ME-575 | Hinweis auf SiCE | erledigt |
| ME-581 bis ME-587 | News im Menü, neue Seiten Über, Installation und Funktionen, Fußzeile, verlinkte Abkürzungen | erledigt |
| ME-588 | Abkürzungsliste in der Hilfe | erledigt |
| ME-589 bis ME-595 | Knöpfe, MCP-Server, Funktionen und Mitmachen, lesbares „As ZIP“, echte Schachfiguren | erledigt |
| ME-599 | Webseite auf Bluesky und Discord gemeldet | erledigt |
| ME-655, ME-684, ME-685 | Neue Bilder und News (Warteschlange, Live-Bretter, WSL2) | erledigt |
| ME-748 | Bild der Turnierseite auf der Startseite | erledigt |

### Projekt und Doku

| Linear | Wunsch | Stand |
|---|---|---|
| ME-472 | Eigenständige Testsuite BenchLab | erledigt (0.1.0) |
| ME-481 bis ME-483 | Hilfe und Anleitung zweisprachig, Zweck der Tests, Vergleich der Frameworks | erledigt (0.1.1 bis 0.1.2) |
| ME-487 | Doku ins GitHub-Wiki | erledigt (0.2.0) |
| ME-506, ME-507 | Banksia im Vergleich, Namen als Links | erledigt |
| ME-559 | Logo mit Erlenmeyerkolben | erledigt |
| ME-560 | Name überall „BenchLab“ | erledigt (0.12.3) |
| ME-605 | Anleitung für Windows mit WSL2 (ungetestet) | erledigt |
| ME-683 | Release per Tag | erledigt |
| ME-741 | Release-Notes-Dateien | erledigt |

## Wünsche seit 0.40.7

| Linear | Wunsch | Stand |
|---|---|---|
| ME-903 | Verlorene Bot-Partien ohne qapla nachrechnen | erledigt (0.40.9) |
| ME-912 | Fertiges Paket zum Starten für macOS und Linux | erledigt (0.43.0) |
| ME-923 | Stärke-Anzeige auch für Go | erledigt (0.42.1) |
| ME-930 bis ME-932 | Dashboard: Werte beim Zeigen, Band der Versionskurve, Karte zur Rückschrittsuche | erledigt (0.44.0) |
| ME-948 bis ME-956 | K.-o.- und Schweizer Turniere, Turnierformular, Einstellungen je Engine, Polyglot-Bücher | erledigt (0.45.0) |
| ME-963 | Neues Layout des Formulars „Neues Turnier“ | erledigt (0.45.1) |
| ME-964 | Go-Turniere, eigene Engine-Ordner für Schach und Go | erledigt (0.46.0) |
| ME-972 | Regeln von Go-Turnieren wählbar | erledigt (0.47.0) |
| ME-1042, ME-1044 | Wählbare Zahl der Tests je Seite | erledigt (0.47.1 bis 0.47.2) |
| ME-1047, ME-1055, ME-1056, ME-1060 | „?“-Erklärungen zu SB, Bayes, SPRT, SPSA, LLR und Elo | erledigt (0.47.4 bis 0.47.14) |
| ME-1052, ME-1057, ME-1061, ME-1062 | Gegner: Sortierung, neue Tabelle und Kacheln | erledigt (0.47.5 bis 0.47.16) |
| ME-1053 | „Zustand der Engine“ mit Diagrammen, die Gleiches vergleichen | erledigt (0.47.9) |
| ME-1058 | Dashboard-Überblick ohne große Leerflächen | erledigt (0.47.12) |
| ME-1066, ME-1069 | Ein Aussehen auf allen Seiten, Go wie Schach | erledigt (0.48.0 bis 0.49.0) |
| ME-1071 | Schnelleres Laden, auch nach einem Neustart | erledigt (0.49.2) |

## Nicht vorgeschlagen

- **Verteiltes Testen** (Fishtest, OpenBench, auch Maui): laut [SPEC.md](SPEC.md) nicht Ziel,
  solange nur ein Rechner testet (von Michael am 27.12.2026 zurückgestellt). Kommt ein zweiter Rechner dauerhaft dazu, ist OpenBench die
  naheliegende Wahl statt eines Nachbaus.
