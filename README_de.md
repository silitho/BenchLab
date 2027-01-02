# BenchLab

Testwerkzeuge für UCI-Schachengines: herausfinden, ob eine Änderung die Engine stärker macht, die
Tests live im Heimnetz verfolgen, Suchkonstanten abstimmen und das Tempo auf einem ruhigen Rechner
messen. Python 3.9 oder neuer, nur Standardbibliothek (die Abstimmung braucht zusätzlich
`python-chess`). macOS und Linux. Unter Windows
nur über [WSL2](INSTALL_de.md#windows-mit-wsl2-ungetestet), das ist ungetestet. Version 0.52.0.

[Webseite](https://silitho.github.io/BenchLab/de/) · [English](README.md) · [Installation](INSTALL_de.md) · [Hilfe](help_de.md) · [Anforderungen](docs/SPEC.md) · [Änderungen](docs/CHANGELOG.md)

## Wofür es ist

Eine Änderung kann klug aussehen und die Engine trotzdem schwächer machen; das zeigen erst viele
Partien oder eine sorgfältige Messung. Ein **SPRT** (sequenzieller Test) lässt alte und neue Fassung
spielen, bis klar ist, ob die Änderung angenommen oder abgelehnt wird. **SPSA** stimmt viele
Suchkonstanten auf einmal ab, indem verschobene Kopien der Engine gegeneinander spielen. Eine
**Tempomessung** zeigt, wie schnell das Programm rechnet.
[In der Hilfe erklärt](help_de.md#wofür-die-tests-sind).

## Schnellstart

    cd ~/enginetests                                  # dein Testordner
    python3 ~/benchlab/sprt/sprt.py start --new neu/engine --base alt/engine --name aenderung
    python3 ~/benchlab/sprt/sprt.py status
    python3 ~/benchlab/watch/server.py --root . # http://<Rechnername>.local:8765/

## Ein Turnier einstellen

Nenne drei oder mehr Engines, die erste ist deine. Sie spielen jeder gegen jeden, 100 Partien je
Paarung (`--gauntlet`: deine gegen jede andere; `--games`, `--tc` ändern den Rest):

    cd ~/enginetests
    python3 ~/benchlab/sprt/sprt.py tournament engine-a engine-b engine-c
    python3 ~/benchlab/watch/server.py --root .   # http://<Rechner>:8765/tournament

Ersetze `engine-a` bis `engine-c` durch die Pfade deiner Programme. Schritt für Schritt:
[Turnierseite](help_de.md#turnierseite).

## Funktionen

**SPRT-Matches** (`sprt/sprt.py`): Zwei Fassungen einer Engine spielen mit fastchess
gegeneinander, bis ein sequenzieller Test die Änderung annimmt oder ablehnt. Läuft im Hintergrund,
lässt sich anhalten und fortsetzen und hebt Kopien beider Programme auf.

Es gibt auch Matches mit fester Partienzahl, als Gauntlet gegen andere Engines, mit fester
Knotenzahl oder Tiefe, mit fester Zeit je Zug oder eigener Uhr je Seite; ein angenommener Test lässt sich bei langer Bedenkzeit wiederholen, und vorab
schätzt ein Befehl die Dauer. Vor dem Match läuft `bench` in beiden Programmen, damit ein falscher oder unveränderter Build auffällt.

**Engine-Prüflauf** (`check/check.py`): Protokoll, Optionen und Zeitverhalten, mit
`fastchess --compliance` und, falls installiert, qapla-engine-tester, dazu Perft gegen bekannte
Knotenzahlen, ein Stresstest mit kaputten Eingaben und sehr wenig Zeit, die Symmetrie der statischen
Bewertung und Sanitizer-Meldungen.

**Teststellungen** (`epd/epd.py`): rechnet einen EPD-Testsatz und merkt sich die gelösten Stellungen
je Version, auch Mattaufgaben (`dm`).

**Gleichzeitige Partien** (`bench/parallel.py`): wie viele Partien der Rechner spielt, ohne langsamer
zu werden.

**Zuschauerseite** (`watch/server.py`, deutsch oder englisch nach dem Browser, andere Sprachen über die
Übersetzung des Browsers):

- ein Menü mit Jetzt, Tests, Turniere, Ergebnisse, Partien und Protokoll (auf dem Handy unten); Warnungen
  stehen über jeder Ansicht
- alle Tests auf einen Blick, eine Zeile je Test, mit Filter, Suche und Blättern
- lange Listen seitenweise, mit wählbarer Zahl von Zeilen je Seite
- ein Protokoll, was passiert ist: Tests angelegt, gestartet, angehalten und beendet, Probleme und neue Versionen
- ein Schalter „Schach | Go“, wenn es Tests zu beiden Spielen gibt; mit `[ogs] games` auch die Partien von
  SiGo auf OGS
- laufende Partien mit Live-Brettern, Uhren, Bewertung, Tiefe und Hauptvariante
- je Test: Partien, Siege, Remis, Niederlagen, Elo, nElo, SPRT-Verlauf, Warnungen, auffällige Partien
- Fortschritt über alle Tests, Rangliste (mit Ordo), Archiv, Nachspielen und PGN-Download
- Warteschlange mit geschätzter Dauer und auf Wunsch automatischem Start (`--autostart`), Abstimmungskurven,
  Auslastung des Rechners
- auf Wunsch die laufende Partie deines Lichess-Bots und wo seine verlorenen Partien gekippt sind (Phase,
  Restzeit, Eröffnungen, Stellungen als EPD, auf Wunsch nachgerechnet) und wo er gewonnene Stellungen verschenkt hat
- alle Matches mit Elo, die Eröffnungen deiner Engine gegen andere Engines, die Ergebnisse deines Bots und im
  Dashboard der Einfluss der Werte einer Bayes-Optimierung

**Parameter-Abstimmung** (`spsa/spsa.py`): SPSA über die Suchkonstanten, die die Engine anbietet, mit den
Eröffnungen einer EPD-Datei; Zeitverluste, Abstürze und illegale Züge werden gezählt.

**Bayes-Optimierung** (`spsa/bayes.py`): für wenige UCI-Optionen (am besten eine bis drei, höchstens acht) über ihren
ganzen Bereich, auch logarithmische Bereiche und Auswahlwerte.

**Abstimmen für Go** (`spsa/gotune.py`): SPSA oder Bayes-Optimierung der Einstellungen von SiGo.

**Versionen** (`history/history.py`): Elo von Version zu Version und der erste schlechte Commit eines
Rückschritts.

**Tuning-Stellungen** (`tune/positions.py`): ruhige Stellungen mit Ergebnis aus gespielten Partien.

**Tempomessung** (`bench/quiet.py`): hält andere Rechenlast an, misst und stellt wieder her.

**Turniere** (`/tournament`): Rundenturnier (`sprt.py tournament`) und Gauntlet mit Tabelle und
Kreuztabelle, K.-o. mit Turnierbaum und Schweizer System mit Paarungen je Runde. Jede Engine kann eigene
Zeit, Threads, Hash, Grenzen und ein eigenes Buch haben, Eröffnungen können aus einem Polyglot-Buch
kommen, und mit `--allow-control` startet oder plant ein Formular auf der Seite ein Turnier.

**Go-Läufe** von [SiGo](https://github.com/silitho/SiGo) (`sigo-match --events`): Ergebnisse und
laufende Partien auf dem Brett auf der Zuschauerseite, Turniere auf der Turnierseite. Rundenturnier,
Gauntlet, K.-o. und Schweizer System von Go-Engines gehen wie beim Schach, mit demselben Formular
([Hilfe](help_de.md#go-läufe-sigo), [Go-Turniere](help_de.md#go-turniere)).

**Aktuelle Elo** deiner Engine mit Unsicherheit und Datum auf Zuschauerseite und Dashboard, aus dem neuesten Match gegen Engines mit bekannter Wertung.

**Dashboards** (`/dashboard` der Zuschauerseite): Übersicht, laufender SPRT, SPSA-Parameter,
Engine-Zustand, Ergebnisse gegen fremde Engines, Partienliste mit Filtern und Kreuztabelle, Rangliste
mit Fehlerbalken und Bayes-Optimierung. Tests werden in der Warteschlange der Zuschauerseite gestartet und
angehalten.

**KI-Anbindung** (`mcp/benchlab_mcp.py`): ein MCP-Server, über den eine KI sieht, was läuft, Ergebnisse,
Partien, Protokolle und den Lichess-Bot liest und, wenn du es erlaubst, Tests, Turniere und
Optimierungen startet und anhält und die Warteschlange verwaltet.

**Chess960**: Matches, Prüflauf, Nachspielen und Live-Bretter (`--chess960`).

**Bedenkzeit nach Rechnertempo**: auf Wunsch wird die Bedenkzeit an das Tempo des Rechners
angepasst (`sprt.py nps`, `reference_nps`).

**Aufbau prüfen**: Eichlauf, Einordnung gegen `UCI_Elo`-Stufen, Warnung bei Fremdlast, Prüfung der
Eröffnungsdatei (`sprt/openings.py`), Tempovergleich zweier Builds (`bench/speed.py`), Suchvergleich bei fester Tiefe (`bench/depth.py`), erste Abweichung
zweier Fassungen (`history/diverge.py`), Perft-Fehler bis zum Zug eingegrenzt.

**Trainingsstellungen** (`tune/datagen.py`): aus Selbstspiel mit fester Knotenzahl.

**Für Skripte und CI**: `--json` bei den Befehlen und eine GitHub Action (`action.yml`).

**Einstellungen** (`benchlab.ini`): Name und Argumente der Engine, Pfade und Bot-Befehle je Testordner.

## Von der Seite aus steuern

Mit `--allow-control` kann die Warteschlange Tests starten, fortsetzen, pausieren, stoppen (zurücksetzen),
löschen und umsortieren. Ein Browser auf dem Testrechner braucht dafür nichts weiter. Ein anderes Gerät wird
per QR-Code gekoppelt oder öffnet einen Link, der das Token trägt: Der Server gibt ihn aus,
`python3 watch/server.py --link` zeigt ihn wieder, und `--keep-token` behält das Token über Neustarts. Den
Link nicht weitergeben. Siehe [Das Token](help_de.md#das-token).

## Grenzen

Die Seite hat keine Anmeldung
und antwortet nur privaten Netzen; Änderungen (`--allow-control`) verlangen von anderen Geräten ein Token. Unter Linux und macOS getestet.

Lizenz: GPL 3, siehe [LICENSE](LICENSE). Genutzte, nicht enthaltene Programme: [THIRD_PARTY.md](THIRD_PARTY.md).
