# BenchLab Hilfe

[English](help.md) · [Installation](INSTALL_de.md)

- [Wofür die Tests sind](#wofür-die-tests-sind): [SPRT](#sprt-erklärt), [SPSA](#spsa-erklärt), [Tempo](#tempomessung-erklärt)
- [Selbsttests](#selbsttests-von-benchlab)
- [Der Testordner](#der-testordner)
- [SPRT-Matches](#sprt-matches)
- [Engine-Prüflauf](#engine-prüflauf)
- [Teststellungen](#teststellungen)
- [Zuschauerseite](#zuschauerseite)
- [Turnierseite](#turnierseite)
- [Go-Läufe (SiGo)](#go-läufe-sigo)
- [Dashboards](#dashboards)
- [Das Token](#das-token)
- [Warteschlangendatei](#warteschlangendatei)
- [Parameter-Abstimmung](#parameter-abstimmung)
- [Versionen](#versionen)
- [KI-Assistenten (MCP)](#ki-assistenten-mcp)
- [Tempomessung](#tempomessung)
- [Einstellungsdatei benchlab.ini](#einstellungsdatei-benchlabini)
- [Fehlersuche](#fehlersuche)
- [Abkürzungen](#abkürzungen)

Jedes Werkzeug zeigt seine Optionen mit `--help`. `~/benchlab` steht unten für den geklonten
Ordner; `sprt.py` steht für `python3 ~/benchlab/sprt/sprt.py`, die anderen entsprechend.

## Wofür die Tests sind

Eine Änderung an einer Schachengine kann klug aussehen und sie trotzdem schwächer machen. Den Code
zu lesen oder ein paar Partien anzuschauen sagt das nicht: Dasselbe Programm gewinnt und verliert
gegen sich selbst durch Zufall. Erst viele Partien oder eine Messung unter gleichen Bedingungen
geben eine Antwort. BenchLab beantwortet vier Fragen:

| Frage | Test | Werkzeug |
| :-- | :-- | :-- |
| Verhält sich die Engine richtig (Protokoll, Optionen, Zeit)? | Engine-Prüflauf | `check.py` |
| Ist die neue Fassung stärker (oder wenigstens nicht schwächer)? | SPRT-Match | `sprt.py` |
| Welche Werte sollen die Suchkonstanten haben? | SPSA-Abstimmung | `spsa.py` |
| Wie schnell rechnet das Programm? | Tempomessung | `quiet.py` |

Eine übliche Runde: etwas ändern, Tempo messen, SPRT gegen die Vorversion laufen lassen, die
Änderung nur behalten, wenn sie besteht. Ab und zu mit SPSA abstimmen und die neuen Werte mit einem
SPRT prüfen.

### SPRT erklärt

**SPRT** heißt *sequential probability ratio test*, auf Deutsch sequenzieller Test. Alte und neue
Fassung spielen Partie um Partie. Nach jedem Ergebnis fragt der Test: Wie viel wahrscheinlicher
sind diese Ergebnisse, wenn die Änderung gut ist (H1), als wenn sie es nicht ist (H0)? Dieses
Verhältnis, als Logarithmus, ist der **LLR**. Er beginnt bei 0. Erreicht er die obere Grenze, ist
die Änderung **angenommen**, bei der unteren **abgelehnt**; mit `alpha` und `beta` 0,05 liegen die
Grenzen bei +2,94 und -2,94. Dazwischen läuft das Match weiter.

- **Warum keine feste Partienzahl?** Eine klar gute oder schlechte Änderung ist schnell entschieden,
  nur knappe Fälle dauern. Im Mittel braucht das viel weniger Partien. Kleine Gewinne können
  trotzdem Tausende oder Zehntausende Partien brauchen.
- **Was kann schiefgehen?** `alpha` ist die Wahrscheinlichkeit, eine Änderung anzunehmen, die nur
  `elo0` bringt, `beta` die, eine abzulehnen, die `elo1` bringt. Einige Fehlentscheidungen sind
  also zu erwarten.
- **Elo** ist das übliche Maß für Spielstärke: +10 Elo sind etwa 51,4 % der Punkte gegen die alte
  Fassung. **Normalisierte Elo** (für die Grenzen) berücksichtigen auch, wie stark die Ergebnisse
  streuen.
- **Welche Vorlage?** `gain` für eine Änderung, die stärker machen soll, `small` für eine kleine
  Verbesserung (findet auch kleinere Gewinne, dauert länger), `noloss` für Aufräumarbeiten oder eine neue Funktion, die
  keine Stärke kosten darf.
- **Ergebnis lesen:** „angenommen“ heißt, der Test hält die Änderung für besser als die untere
  Grenze. Die dabei angezeigte Elo-Zahl ist bei einem gerade angenommenen Test meist zu hoch, und
  Gewinne gegen die Vorversion fallen größer aus als gegen fremde Engines.
- **Keine Entscheidung** beweist nicht, dass die Änderung nichts taugt; bewiesen ist dann keines.

### SPSA erklärt

**SPSA** heißt *simultaneous perturbation stochastic approximation*. Eine Engine hat Zahlen, die
ihre Suche steuern, etwa wie stark sie aussichtslose Züge verkürzt. Jeden Wert einzeln mit einem
Match zu probieren, dauerte ewig. SPSA ändert **alle gleichzeitig**:

1. Für jede Konstante wird zufällig eine Richtung gewählt.
2. Eine Kopie der Engine bekommt alle Konstanten in diese Richtungen verschoben, eine zweite in die
   Gegenrichtung.
3. Beide spielen ein paar Partiepaare.
4. Alle Konstanten rücken ein kleines Stück zu der Kopie, die besser abschnitt.

Ein Schritt sagt fast nichts, weil wenige Partien vor allem Zufall sind. Über Tausende Schritte
mittelt sich der Zufall heraus, und die Werte wandern dorthin, wo die Engine besser spielt. Die
Verschiebungen und Schritte werden zum Ende hin kleiner.

**SPSA sucht, SPRT beweist.** Die abgestimmten Werte sind ein Vorschlag: Prüfe sie mit einem SPRT
gegen die alten, bevor du sie übernimmst. Bei sehr kurzer Bedenkzeit abgestimmte Werte müssen bei
langer nicht die besten sein.

### Tempomessung erklärt

Ein schnelleres Programm sieht in derselben Zeit weiter. Die meisten Engines haben einen Befehl wie
`bench`, der feste Stellungen durchrechnet und Knoten je Sekunde meldet. Andere Programme, die
gleichzeitig laufen, verfälschen die Zahl, deshalb hält `quiet.py` sie an, misst und stellt sie
wieder her. Vergleiche nur Zahlen desselben Rechners und miss mehrmals. Tempo allein ist nicht
Stärke: Eine Änderung, die die Suche klüger macht, kann sie langsamer machen und trotzdem den SPRT
bestehen.

## Selbsttests von BenchLab

Der Ordner `tests/` prüft BenchLab selbst, nicht deine Engine. Nach der Installation oder
nach Änderungen ausführen:

    python3 -m unittest discover -s tests

| Datei | Was sie prüft |
| :-- | :-- |
| `test_bayes.py` | die Bayes-Optimierung: Partiepaare, logarithmische Bereiche, Auswahlwerte, mehr Einstellungen |
| `test_bayes_queue.py` | eine Bayes-Optimierung in der Warteschlange |
| `test_benchlab.py` | Einstellungsdatei, Vorbereiten von SPRT-Läufen, Bench-Prüfung und Rückgabewerte, Grundlagen der Seite, Dashboards, Tempomessung, Abstimmung, Engine-Prüflauf, Teststellungen, gleichzeitige Partien, Versionen, Bayes-Optimierung, Tuning-Stellungen, Ereignisse, KI-Anbindung, Doku |
| `test_tournament.py` | Rundenturnier, Tabelle, Kreuztabelle, Turnierseite |
| `test_cup.py` | K.-o.- und Schweizer Turniere, Einstellungen je Engine, Polyglot-Bücher, Formular „Neues Turnier“ |
| `test_go.py` | Go-Läufe von sigo-match, ihre Seiten |
| `test_gocup.py` | Go-Turniere, getrennte Engine-Ordner, das Formular für Go |
| `test_names.py` | Titel und Engine-Namen auf den Seiten |
| `test_tools.py` | Eichlauf, Elo-Stufen, Bedenkzeit nach Rechnertempo, Chess960 und die weiteren Werkzeuge, Ansichten des Dashboards |
| `test_icons.py` | die Symbole der Seiten für Tab und Home-Bildschirm |
| `test_strength.py` | die aktuelle Elo aus einem Match gegen Engines mit bekannter Wertung |
| `test_go_home.py` | Go auf der Startseite: Spielstärke, beendete Läufe |
| `test_queue.py` | Reihenfolge der Warteschlange, Start des nächsten Tests, Version auf der Seite |
| `test_token.py` | das Token der Seite und die Links, die es eintragen |
| `test_interim.py` | was der Seiten-Server auf der Platte behält, damit ein Neustart nur neue Partien liest |
| `test_loadtime.py` | Komprimierung, Zwischenspeicher im Browser und die Zahlen direkt nach einem Neustart |
| `test_watch_page.py` | die Zuschauerseite an einem nachgestellten Testordner: Zahlen, Warnungen, Nachspielen, Live-Bretter, Warteschlange, Rangliste, Bot; auch im Browser |
| `fake_engine.py` | eine winzige Engine mit Zufallszügen für die Tests |

Die Tests brauchen weder eine echte Engine noch fastchess. Welche Anforderung sie jeweils abdecken,
steht in [docs/SPEC.md](docs/SPEC.md).

## Der Testordner

Ein Ordner enthält die Einstellungen (`benchlab.ini`), die Läufe (`runs/`) und alles, was deine
Tests sonst schreiben. Rufe `sprt.py` von dort auf und gib ihn der Seite mit `--root`.

Jeder Befehl außer `quiet.py` nimmt auch `--json`: auf der Standardausgabe steht ein JSON-Objekt mit
`exit`, den ausgegebenen Zeilen in `output` und den Zahlen des Befehls; der Text geht auf die
Fehlerausgabe.

## SPRT-Matches

Ein sequenzieller Test (SPRT) spielt, bis das Ergebnis klar ist, statt eine feste Partienzahl zu
spielen. Er entscheidet in normalisierten Elo zwischen H0 „der Unterschied ist `elo0`“ und H1 „der
Unterschied ist `elo1`“. Der LLR wandert auf eine von zwei Grenzen zu; die obere nimmt die Änderung
an, die untere lehnt sie ab.

    sprt.py [--config DATEI] start --new PROGRAMM --base PROGRAMM [Optionen]
    sprt.py tournament ENGINE ENGINE ENGINE [ENGINE ...] [Optionen]
    sprt.py status [Laufordner]
    sprt.py stop   [Laufordner]
    sprt.py resume [Laufordner] [--max-games N] [--concurrency N] [--wait]
    sprt.py preview [--test gain] [--tc 10+0.1] [--concurrency N] [--nelo X [X ...]]

Ohne Laufordner ist der neueste Lauf gemeint. `--config` steht vor dem Befehl.

| Option von `start` | Vorgabe | Bedeutung |
| :-- | :-- | :-- |
| `--new` | Pflicht | Programm mit Änderung |
| `--base` | | Programm ohne Änderung; genau eines von `--base` und `--opponent` |
| `--opponent PROGRAMM` | | andere Engine; mehrfach für ein Gauntlet, braucht `--games` |
| `--round-robin` | aus | jeder gegen jeden: `--new` und zwei oder mehr `--opponent`, braucht `--games` |
| `--games N` | | feste Partienzahl statt SPRT |
| `--name` | `sprt` | Name des Laufordners: Buchstaben, Ziffern, `.`, `_`, `-` |
| `--test` | `gain` | `gain` = [0, 10], `small` = [0, 5], `noloss` = [-10, 0] |
| `--elo0`, `--elo1` | aus `--test` | eigene Grenzen; beide angeben, `elo0` kleiner |
| `--alpha` | 0,05 (`0.05`) | Risiko, eine nutzlose Änderung anzunehmen (zwischen 0 und 0,5) |
| `--beta` | 0,05 (`0.05`) | Risiko, eine gute Änderung abzulehnen (zwischen 0 und 0,5) |
| `--tc` | `6+0.06` | Sekunden je Partie + Zuschlag je Zug, oder `st=0.5` für eine feste Zeit je Zug |
| `--new-tc`, `--base-tc` | `--tc` | eigene Bedenkzeit für eine Seite (Zeitvorgabe); nicht mit `--ltc` |
| `--nodes N`, `--depth N` | | feste Knotenzahl oder Tiefe je Zug; ohne `--tc` läuft dann keine Uhr |
| `--ltc TC` | | besteht der SPRT, läuft derselbe Test mit dieser Bedenkzeit noch einmal |
| `--max-games` | 20000 | ohne Entscheidung aufhören nach so vielen Partien |
| `--concurrency` | schnelle Kerne | gleichzeitige Partien (wo die unbekannt sind: die halbe Kernzahl) |
| `--hash` | 16 | UCI-Option `Hash` in MB |
| `--threads` | 1 | UCI-Option `Threads` |
| `--option NAME=WERT` | | UCI-Option für beide, mehrfach möglich |
| `--new-option`, `--base-option` | | UCI-Option für eine Seite, mehrfach möglich |
| `--openings` | `sprt/openings.epd` | EPD- oder PGN-Datei mit Startstellungen; für ein Turnier auch ein Polyglot-Buch (`.bin`) |
| `--chess960` | aus | Chess960 aus den 960 Startstellungen in `sprt/chess960.epd` spielen (siehe unten) |
| `--plies N` | alle | so viele Halbzüge einer PGN-Eröffnung |
| `--tb ORDNER` | | Syzygy-Tabellen: Partien nach Tabelle werten; weglassen, wenn Endspiele getestet werden |
| `--tb-pieces N` | alle gefundenen | nur bis zu so vielen Steinen |
| `--no-adjudication` | aus | jede Partie zu Ende spielen |
| `--resign ZÜGE,WERT` | `3,600` | verloren, wenn beide Engines ZÜGE Züge lang WERT Hundertstelbauern oder mehr sehen; `off` schaltet ab |
| `--draw AB,ZÜGE,WERT` | `40,8,10` | Remis ab Zug AB, wenn die Bewertung ZÜGE Züge lang höchstens WERT abweicht; `off` schaltet ab |
| `--title`, `--text` | | Name und Beschreibung auf der Seite |
| `--new-rev`, `--base-rev` | Git-Stand beim Programm | Commit je Fassung, für den Vergleichslink |
| `--no-live` | aus | Engines nicht mitprotokollieren; dann keine Live-Bretter |
| `--new-bench N`, `--base-bench N` | | abbrechen, wenn `bench` dieses Programms nicht diese Knotenzahl meldet |
| `--no-bench` | aus | vor dem Match kein `bench` ausführen |
| `--fastchess` | ini, dann `PATH` | das fastchess-Programm |
| `--wait` | aus | im Vordergrund bis zum Ende bleiben; Strg+C hält das Match an |
| `--dry-run` | aus | nur den Laufordner vorbereiten; später mit `resume` starten |

**Matches mit fester Partienzahl** messen, wie stark eine Fassung ist, nicht nur ob eine Änderung
hilft: `--games 400` gegen deine Vorversion, oder gegen ein oder mehrere `--opponent`-Programme
(Gauntlet: die neue Fassung spielt gegen jedes). Gegner starten dort, wo sie liegen, ohne
`[engine] args`. `status` zeigt je Gegner Siege, Remis, Niederlagen, Punkte und Elo mit
95-%-Bereich; Rückgabewert 0, sobald alle Partien gespielt sind.

    sprt.py start --new build/engine --opponent /opt/a/a --opponent /opt/b/b --games 800 --tc 10+0.1

**Feste Knotenzahl oder Tiefe** (`--nodes`, `--depth`) ist eine schnelle Vorprüfung von
Bewertungsänderungen. Über verlorenes Tempo sagt sie nichts; die Seite kennzeichnet solche Läufe.

**Lange Bedenkzeit.** Mit `--ltc 60+0.6` startet ein angenommener Test noch einmal mit dieser
Bedenkzeit in einem eigenen Laufordner (`<name>-ltc_...`). Ein kleiner Prozess wartet auf das Ende
des ersten Laufs; nach einem Neustart des Rechners startet `resume` ihn wieder.

**Vorschau.** `preview` zeigt für angenommene wahre Unterschiede (normalisierte Elo) die Chance, dass
der Test besteht, die erwartete Partienzahl und die Stunden. Als Dauer einer Partie gelten beide Uhren
bei je 60 Zügen, oder `--seconds-per-game`. Es sind Mittelwerte einer Näherung.

**Latenz und Restzeit.** `status` und die Seite zeigen je Programm die Latenz (von fastchess
gemessene minus von der Engine gemeldete Zeit) und die kleinste Restzeit auf der Uhr, mit Warnung
unter 50 ms.

**Bench-Prüfung.** `start` führt `<Programm> bench` für beide Programme aus, hält die Knotenzahlen
fest und zeigt sie auf der Seite. Die Zahl ist ein Fingerabdruck der Suche: Haben beide Programme
dieselbe, ändert die Änderung die Suche nicht, und ein Hinweis sagt das (UCI-Optionen wirken nicht
auf `bench`). Mit `--new-bench` und der erwarteten Zahl stellst du sicher, dass der richtige Build
getestet wird. Programme ohne Befehl `bench` werden wie bisher getestet.

Jede Eröffnung wird zweimal mit vertauschten Farben gespielt. Wenn nicht abgeschaltet, wird eine
Partie als verloren gewertet, wenn beide Engines 3 Züge lang 6 Bauern oder mehr sehen, und als
Remis nach Zug 40, wenn die Bewertung 8 Züge lang höchstens 0,10 Bauern abweicht. `openings.epd`
enthält 5000 Stellungen; `--openings ~/benchlab/sprt/rook_endgames.epd` prüft
Turmendspiele mit 1079 Stellungen.

**Zeit je Seite.** `--tc 6+0.06 --new-tc 12+0.12` gibt der neuen Fassung die doppelte Zeit und zeigt so,
was mehr Zeit bringt; `--tc st=0.5` gibt jedem Zug eine halbe Sekunde (mit 50 ms Spielraum, damit eine
Engine nicht für eine knapp verspätete Antwort verliert).

**Sind die Schwellen sicher?** Ein Match zu Ende spielen und dann fragen, was eine Regel damit gemacht
hätte:

    sprt.py start --new engine --base engine-alt --games 1000 --no-adjudication --name voll
    sprt.py adjudication runs/voll_... --resign 3,400 --draw 30,6,15

Die Ausgabe nennt, wie viele Partien die Regeln beendet hätten, wie viele davon mit einem anderen
Ergebnis als dem wirklichen (dann Rückgabewert 1) und wie viele Züge das gespart hätte. Möglich sind ein
Laufordner oder eine PGN-Datei mit Bewertungen wie von fastchess; ohne `--resign` und `--draw` werden die
Voreinstellungen geprüft.

Das Match läuft abgekoppelt weiter, auch wenn das Terminal zugeht. Unter macOS schläft der Rechner
solange nicht ein. `stop` lässt fastchess die Ergebnisse speichern, `resume` macht weiter.

**Bedenkzeit nach Rechnertempo.** Dieselbe `--tc` gibt einem langsamen Rechner weniger Suche als
einem schnellen. Mit einem Bezugstempo misst BenchLab den Rechner vor einem Lauf und passt die
Bedenkzeit an:

```sh
python3 sprt/sprt.py nps --engine build-old/engine     # auf dem Rechner, für den die Zeiten gelten
```

Die ausgegebene Zeile kommt in die `benchlab.ini` (`[engine] reference_nps = …`), oder du gibst
`start` die Option `--reference-nps`. Ein halb so schneller Rechner spielt dann mit doppelter
Grundzeit und doppeltem Zuschlag, auch bei `--ltc`. `--no-scale` nimmt die Zeiten wie angegeben;
`--nodes` und `--depth` werden nie angepasst. Gemessen wird mit dem Programm von `--base` (gegen
fremde Engines von `--new`), mit so vielen Suchen gleichzeitig, wie das Match Kerne belegt,
`--speed-nodes` (1000000) Knoten je Stellung. `status` zeigt den Faktor. Der Bezugswert gehört zu der
Engine, mit der er gemessen wurde: Nach einer Änderung, die die Engine viel schneller oder langsamer
macht, neu messen. Ein fortgesetzter Lauf behält seine Zeiten. Fremde Engines bekommen denselben
Faktor.

**Chess960.** `--chess960` spielt Fischer Random: fastchess schickt den Engines `UCI_Chess960 true`
(alle brauchen diese Option, sonst bricht `start` ab), und die Rochade steht als „König schlägt
eigenen Turm“. Ohne `--openings` beginnen die Partien aus `sprt/chess960.epd`, allen 960
Startstellungen; `[paths] openings` wird nicht benutzt, weil dort Stellungen des normalen Schachs
stehen. Nachspielen, Live-Bretter und der Prüflauf (`check.py --chess960`) verstehen diese Rochaden.
Die Bedenkzeit wird wie im normalen Schach gemessen und angepasst. `datagen.py` und der Lichess-Bot
bleiben beim normalen Schach.

**Ergebnis von `status`** (auch Rückgabewert, ebenso bei `--wait`):

| Wert | Bedeutung |
| :-- | :-- |
| 0 | angenommen (H1) |
| 1 | abgelehnt (H0) |
| 2 | nicht verwertbar: Partien durch Absturz, Hänger oder illegalen Zug beendet, oder ein Fehler |
| 3 | keine Entscheidung: läuft noch, angehalten oder Partiegrenze erreicht |

Zeitüberschreitungen werden genannt, machen den Lauf aber nicht unverwertbar.

**Dateien eines Laufs** (`runs/<name>_<Datum>_<Zeit>/`): `engine-new`, `engine-base` (Kopien, du
kannst also währenddessen neu bauen), `run.json`, `state.json` (Einstellungen und Stand von
fastchess), `games.pgn`, `output.txt` (Ausgabe von fastchess), `events.ndjson` (Züge und Bewertungen für die Live-Bretter, bei einem fastchess mit `-events`), `fastchess.log` (ohne `events.ndjson` etwa 1 MB je
Partie, nach dem Lauf löschbar), `pid`, `summary.txt`.

### Aufbau und Engines prüfen

**Eichlauf.** `sprt.py start --new ENGINE --calibrate` lässt ein Programm gegen sich selbst spielen
(1000 Partien, oder `--games`). Das Ergebnis muss ungefähr null sein. Exit-Code von `status`: 0 im
Rauschen, 1 verdächtig. Durch Zufall passiert das in 1 von 20 Fällen, also erst wiederholen und dann
nach einem Fehler suchen.

**Einordnung gegen Stufen.** `sprt.py start --new ENGINE --opponent stockfish --levels 1500,1800,2100
--games 300` spielt gegen den Gegner, auf diese `UCI_Elo`-Werte begrenzt, und schätzt die Stärke der
eigenen Engine mit 95-%-Bereich. Das ist nur eine grobe Einordnung: Die Stufen einer Engine sind keine
Rangliste.

**Fremdlast.** Während eines Matches prüft BenchLab jede halbe Minute, was sonst den Prozessor belegt.
`status` warnt, wenn andere Programme mehr als einen halben Kern genutzt haben, und nennt sie.
`--no-load-check` schaltet das ab. Die Messwerte stehen in `load.json` des Laufs.

**Eröffnungsdatei.** `openings.py DATEI.epd` meldet unlesbare und unmögliche Stellungen, doppelte,
beendete Partien und Stellungen, in denen eine Seite nach allen Schlagzügen mindestens
`--max-material` (3) Bauern mehr hat. Mit `--engine PROGRAMM` auch Stellungen, die die Engine bei
`--nodes` (100000) mit mehr als `--max-score` (1,5) Bauern bewertet. `--out` schreibt die Datei ohne
sie, `--limit` (20) bestimmt, wie viele Funde ausgegeben werden. Exit-Code: 0 sauber, 1 Funde.

**Erste Abweichung.** `diverge.py games.pgn` zeigt für jedes Partiepaar eines SPRT die erste Stellung,
in der neue und alte Fassung verschieden gezogen haben; `diverge.py alt.pgn neu.pgn` vergleicht zwei
gleichartige Matches gegen fremde Engines (`--engine` und `--base` benennen die Spieler, `--limit` die
Zahl der gezeigten Stellungen). Mit `--nodes` wiederholen sich Partien genau, sonst spielt Zufall mit.

## Engine-Prüflauf

Findet Fehler im Verhalten einer Engine, ohne ein Match. Sinnvoll vor einer Veröffentlichung.

    check.py [--config DATEI] --engine PROGRAMM [Optionen]

Er führt `fastchess --compliance` aus (Start, UCI-Befehle, Stellungen) und, falls installiert,
[qapla-engine-tester](https://github.com/Mangar2/qapla-engine-tester) `--test` (Optionen,
Zeitverhalten, Partien gegen sich selbst). Danach prüft BenchLab selbst Folgendes:

- **Perft**: zählt die Stellungen von sechs bekannten Teststellungen und vergleicht sie mit den
  [veröffentlichten Zahlen](https://www.chessprogramming.org/Perft_Results). Eine Abweichung heißt:
  Fehler in der Zugerzeugung. Entfällt, wenn die Engine weder `go perft N` noch `perft N` kennt.
- **Stresstest**: kaputte und zufällige Befehle, Uhren mit 1 ms, `stop` direkt nach `go infinite`,
  eine Suche mit 1 MB Hash und eine Partie mit 400 Zügen. Die Engine muss am Leben bleiben und mit
  legalen Zügen antworten.
- **Symmetrie der Bewertung**: kennt die Engine den Befehl `eval` (mit einer Zeile
  `Eval (side to move): N` oder Stockfishs `Final evaluation`), müssen zwölf Stellungen und ihre
  Spiegelbilder (Reihen gespiegelt, Farben getauscht) gleich bewertet werden. Eine Abweichung deutet
  auf einen Term, der Weiß und Schwarz verschieden behandelt. Bei anderen Engines übersprungen;
  `--no-eval` für eine Engine, die das so soll.
- **Sanitizer-Meldungen**: jede Meldung von AddressSanitizer, LeakSanitizer,
  UndefinedBehaviorSanitizer, ThreadSanitizer oder MemorySanitizer in der Ausgabe der Engine lässt den
  Prüflauf durchfallen, auch wenn die Engine weiterläuft. BenchLab baut die Engine nicht: baue sie
  selbst mit dem Sanitizer (zum Beispiel `-fsanitize=address,undefined`) und gib dieses Programm bei
  `--engine` an. Ein solcher Build ist langsam, dann ist `--perft-depth 3` sinnvoll.

| Option | Vorgabe | Bedeutung |
| :-- | :-- | :-- |
| `--engine` | Pflicht | die Engine |
| `--name` | `check` | Name des Ergebnisordners |
| `--fastchess` | ini, dann `PATH` | das fastchess-Programm |
| `--qapla` | ini, dann `PATH` | qapla-engine-tester |
| `--games` | 10 | Partien der Engine gegen sich selbst (qapla) |
| `--tc` | `10+0.1` | Bedenkzeit dieser Partien |
| `--concurrency` | 2 | gleichzeitige Partien |
| `--timeout` | 3600 | Sekunden je Werkzeug; fastchess bekommt höchstens 600 |
| `--perft-depth` | 4 | Tiefe des Perft-Vergleichs, 0 lässt ihn weg; tiefer dauert viel länger |
| `--no-stress` | aus | den Stresstest weglassen |
| `--no-eval` | aus | die Symmetrie der Bewertung weglassen |
| `--chess960` | aus | zusätzlich Perft in sechs Chess960-Stellungen mit Rochaden vergleichen |
| `--config` | `benchlab.ini` | Einstellungsdatei |

`[engine] args` wird an die Engine weitergegeben. Die Ausgabe beider Werkzeuge, `summary.txt` und was an die
Engine ging und was sie antwortete (`perft.log`, `stress.log`, `eval.log`) liegen in
`checks/<name>_<Datum>_<Zeit>/`. Rückgabewert: 0 bestanden, 1 die Engine ist in einer
Prüfung durchgefallen, 2 eine Prüfung konnte nicht laufen. Ein nicht installiertes Werkzeug wird
als übersprungen genannt. Mit 10 Partien dauert ein Lauf wenige Minuten.

**Perft-Abweichung eingrenzen.** Von der ersten falschen Stellung aus wird mit den Zahlen je Zug
(`go perft N` mit Zeilen wie `e2e4: 20`) abgestiegen; `summary.txt` nennt die Stellung und den
fehlenden oder verbotenen Zug.

### In GitHub Actions

Das Repository ist auch eine Action. Nach dem Schritt, der die Engine baut:

    - uses: silitho/BenchLab@main
      with:
        engine: build/engine
        base: base/engine      # optional: kurzer SPRT

Sie baut fastchess, führt den Engine-Prüflauf mit Perft aus und mit `base` einen SPRT, der nur
fehlschlägt, wenn die Änderung abgelehnt wird oder der Lauf unbrauchbar ist. Eingaben: `perft-depth`
(4), `tc` (`4+0.04`), `max-games` (400), `test` (`noloss`), `fastchess-version`. Mit einer kleinen
C++-Engine dauert der Prüflauf etwa eine Minute; der SPRT über 400 Partien bei `4+0.04` kommt mit etwa
40 Minuten dazu. Die Runner sind geteilte
Rechner: Ergebnisse mit Vorsicht nehmen und die Spielstärke auf einem ruhigen Rechner bestätigen.

## Teststellungen

Ein Testsatz ist eine Datei im EPD-Format: je Zeile eine Stellung mit dem besten Zug (`bm`) oder
einem zu vermeidenden Zug (`am`), zum Beispiel Win at Chess, Bratko-Kopec oder die Strategic Test
Suite. BenchLab liefert keinen mit; nimm einen, dessen Lizenz dir passt. Zeilen mit `dm N` (Matt in N
Zügen) werden auch gelesen: eine solche Stellung ist gelöst, wenn die letzte Wertung der Engine
`mate N` ist und der Zug zu `bm` und `am` passt, falls angegeben. Das Ergebnis zählt gefundene,
längere, kürzere und nicht gefundene Matts. Die Zahl gelöster
Stellungen zeigt Taktik- oder Endspielpatzer zwischen Versionen. Ob eine Version stärker ist, sagt
sie nicht: dafür ist der SPRT da.

    epd.py run --engine PROGRAMM --suite DATEI.epd [Optionen]
    epd.py history

| Option | Vorgabe | Bedeutung |
| :-- | :-- | :-- |
| `--engine` | Pflicht | die Engine |
| `--suite` | Pflicht | EPD-Datei |
| `--label` | Name der Engine | Name der Version |
| `--movetime` | 1000 | Millisekunden je Stellung |
| `--depth`, `--nodes` | | stattdessen feste Tiefe oder Knoten (nur eine der drei Angaben) |
| `--hash` | 16 | Hashtabelle in MB |
| `--concurrency` | 1 | gleichzeitige Stellungen |
| `--go-mate` | aus | Stellungen mit `dm` mit `go mate N` suchen (kann nicht jede Engine) |
| `--timeout` | 600 | Sekunden je Stellung bei `--depth`, `--nodes` oder `--go-mate` |
| `--history` | `epd_history.json` | Datei mit allen Läufen |
| `--config` | `benchlab.ini` | Einstellungsdatei, vor `run` angeben |

Jeder Lauf kommt in die Verlaufsdatei im aktuellen Ordner und wird mit dem vorigen Lauf desselben
Testsatzes und derselben Grenze verglichen: neu gelöste und nicht mehr gelöste Stellungen. Im
Testordner ausgeführt, zeigt die Zuschauerseite den Verlauf. Rückgabewert: 0 gespeichert, 2 konnte
nicht laufen.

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
| `--events` | `events.json` neben `--cache` | Datei, die die Meldungen behält |
| `--allow-control` | aus | die Seite darf Läufe starten, anhalten, fortsetzen und löschen und die Warteschlange umsortieren (von anderen Geräten mit Token) |
| `--autostart` | aus | mit `--queue`: Tests der Warteschlange von selbst starten |
| `--autostart-interval` | 30 | Sekunden zwischen zwei Blicken von `--autostart` |
| `--open` | aus | die Seite im Browser dieses Rechners öffnen |
| `--keep-token` | aus | mit `--allow-control`: nach einem Neustart dasselbe Token |
| `--link` | | nur die Links mit dem Token des auf `--port` laufenden Servers zeigen |
| `--bot-log` | `<root>/lichess/lichess-bot/lichess_bot_auto_logs/lichess-bot.log` | Protokoll von lichess-bot |
| `--bot-pgn` | `<root>/lichess/games.pgn` | beendete Partien des Bots |
| `--ogs` | `[ogs] games`, sonst `<root>/ogs/games` | Ordner mit den Partien von SiGo auf OGS |

Die Seite erneuert sich etwa alle 3 Sekunden. Sie liest nur Dateien und startet keine Engine
(Ordo ist das einzige Programm, das sie ausführt). Sie antwortet nur privaten Netzen.

**Welche Matches gefunden werden:** Ordner bis vier Ebenen unter `--root` mit `games.pgn` +
`output.txt` (`sprt.py`) oder `match.pgn` + `match.log` (eigenes fastchess-Skript). Ordner namens
`build`, `src`, `external`, `docs`, `tests`, `tools`, `web`, `website`, `lichess`, `syzygy`,
`vibe-logs` und versteckte Ordner werden übergangen. Läufe mit `fehlstart` im Namen fehlen in
Listen und Zahlen; Läufe mit `spsa` im Namen gelten als Abstimmung, nicht als Test.

Für Live-Bretter eines eigenen Skripts fastchess mit
`-log file=<Ordner>/live.log level=trace engine=true realtime=true` aufrufen.

### Protokoll

Die Seite **Protokoll** (im Menü ganz hinten) ist das Protokoll des Testordners: Zeit, Ereignis, Gerät, Test und Kommentar. Festgehalten werden angelegte, gestartete, angehaltene, zurückgesetzte, verschobene, gelöschte und beendete Tests (mit Ergebnis), Abstürze, Hänger, illegale Züge und Zeitüberschreitungen, das Ein- und Ausschalten des automatischen Starts, Geräte, die das Token zum ersten Mal verwenden, und neue BenchLab-Versionen. Man kann nach Art filtern und suchen; je Seite stehen 25 Einträge. Ein Test mit Partien ist ein Link dorthin. Ein Klick auf ein Ergebnis oder ein Problem klappt die Zahlen des Tests auf, bei Störungen auch die Zeilen dazu. BenchLab behält die letzten 5.000 Einträge in `journal.ndjson` neben `events.json`. Die Logs in den Ordnern der Läufe bleiben unverändert.

### Meldungen, Eröffnungsbilanz, Zugzeiten

**Tests:** Die Knöpfe „Alle“, „Läuft“, „Wartet“ und „Fertig“ wählen, was die Liste zeigt; der Schalter „Fertige Tests anzeigen“ blendet fertige Tests aus „Alle“ aus. „Diagramme“ bei einem Test öffnet seine Kurven: LLR und Elo über die Partien mit ihrem Bereich oder die Parameterkurven einer Optimierung. Geschätzte Zeiten, die mehr als einen Tag entfernt sind, nennen nur die Tageszeit.

**Meldungen:** Endet ein Test, eine Parameter-Abstimmung oder eine Bayes-Optimierung, oder meldet ein laufender Test
Zeitüberschreitungen, Abstürze, Hänger oder illegale Züge, erscheint das oben auf der Seite und unter
macOS als Mitteilung. Dafür sieht der Server einmal je Minute nach, auch wenn niemand die Seite offen
hat.

**Eröffnungsbilanz** (Ergebnisse): welche Startstellungen über alle gespeicherten Partien fast nur
remis oder einseitig ausgehen, mit kleinen Brettern. Eine Stellung zählt ab 8 Partien, auch dann kann es Zufall sein. Mit
`[paths] evaluation_engine` (eine UCI-Engine) bekommt jede gezeigte Stellung deren Bewertung in Tiefe 18,
einmal gerechnet, mit einem Thread und niedriger Priorität; neu gerechnet
wird höchstens alle 10 Minuten. Die Namen sind ungefähr: die nächstliegende Stellung aus
`[paths] opening_names`, ohne die Datei nur der Bauernaufbau.

**Zugzeiten:** Beim Nachspielen zeigt ein Diagramm die Zeit je Zug, Weiß nach oben, Schwarz nach
unten.

**Alle Messungen** (Ergebnisse): jedes beendete Match ab 100 Partien mit Elo und 95-%-Bereich, auch
verworfene Änderungen, und getrennt davon die Spielstärke gegen Engines mit bekannter Wertung
(`[reference]`). Die Matches gehen von verschiedenen Ständen aus, ihre Werte lassen sich nicht addieren.

**Eröffnungen** (Ergebnisse): wie die Engine je Eröffnung in Partien gegen andere Engines punktet,
die Partien des Bots eingeschlossen. Jede Partie zählt einmal. Matches zweier eigener Versionen sagen
darüber nichts und fehlen.

**Ergebnisse auf Lichess** (Ergebnisse, mit Bot, zusammen mit den Verlusten in einem Abschnitt): Punkte nach Farbe, Zeitklasse, Gegnerwertung,
Bewertung beim Verlassen des Buchs und Zahl der Buchzüge. Welches Buch geladen war, steht nicht in den
gespeicherten Partien.

**Verschenkte Vorteile auf Lichess** (Ergebnisse, mit Bot): die Partien, in denen die eigene Bewertung
des Bots +1,5 Bauern erreicht hat, getrennt in gewonnen, remis und verloren. Für die nicht gewonnenen:
Phase und Restzeit beim letzten Zug mit diesem Vorteil, die Eröffnungen und eine Liste, die jede Partie
öffnet.

**Verluste auf Lichess** (Ergebnisse, mit Bot): wo die verlorenen Partien des Bots gekippt sind. Der
Kippzug ist der letzte eigene Zug, bevor die eigene Bewertung des Bots dauerhaft auf −1,5 Bauern oder
darunter fiel; er muss nicht der Fehler sein. Gezählt nach Phase und Restzeit, dazu die Eröffnungen und
eine Liste, die jede Partie öffnet. Die Stellungen vor den Kippzügen gibt es als EPD zum Herunterladen
(`sm` ist der gespielte Zug, keine Lösung). Nötig sind `[bot] account` und die Partien, die lichess-bot
speichert (`[bot] pgn`). Auf der Kommandozeile:
`python3 watch/losses.py games.pgn --account meinbot --epd losses.epd`.

**Verlorene Partien nachrechnen.** Die Bewertung des Bots zeigt nur, was er während der Partie sah.
BenchLab kann eine UCI-Engine jede verlorene Partie vom letzten Zug rückwärts nachrechnen lassen, ohne
dazwischen ihre Hashtabelle zu leeren. So kennt sie das Ende schon, wenn sie beim entscheidenden Zug
ankommt:

    python3 ~/benchlab/watch/losses.py games.pgn --account meinbot --analyse engine --movetime 500

Die Seite hat dann eine Spalte „Nachgerechnet“ mit dem so gefundenen Kippzug und, wo er abweicht, dem
besseren Zug. Die Zahlen liegen neben den Partien (`games.pgn.analysis.json`); ein späterer Aufruf rechnet
nur die neuen Verluste. Jede Stellung bekommt `--movetime` Millisekunden (500), einen Thread und 128 MB
Hash; `--concurrency` (1) Partien laufen gleichzeitig. Mit `--qapla PROGRAMM` rechnet stattdessen
[qapla-engine-tester](https://github.com/Mangar2/qapla-engine-tester) ab 0.7.0. Die Analyse belegt den
Prozessor: nicht während eines Tests starten.

### Sprache

Die Seite ist deutsch oder englisch. Es gilt in dieser Reihenfolge: `?lang=de` oder `?lang=en` in
der Adresse, die Wahl in der Sprachauswahl oben rechts (`DE ▾` oder `EN ▾`; der Browser merkt sie sich), `[project] language`
in `benchlab.ini`, sonst die Sprache des Browsers (Deutsch bei deutschem Browser, sonst Englisch).
Titel, Texte und Namen, die du selbst geschrieben hast, werden nicht übersetzt. Zeiten erscheinen in
der Zeitzone des Geräts, mit dem du zuschaust. `api/state`, `api/run`, `api/game` und `api/archive`
kennen `?lang=de` und `?lang=en`, ohne Angabe Englisch.

Für jede andere Sprache nimmst du die Übersetzung deines Browsers (Safari, Chrome, Edge und Firefox
bieten eine an). Öffne die Seite auf Englisch und lass sie vom Browser übersetzen. Namen, Züge und
Programmausgaben sind so markiert, dass sie bleiben; ein Name mitten in einem Satz kann trotzdem
mitübersetzt werden. Onlinedienste zur Übersetzung im Browser bekommen dabei den Text der Seite.

### Aufbau der Seite

Die Leiste oben enthält das Menü (am Handy steht es unten); die Adresse merkt sich die gewählte
Ansicht (`#now`, `#queue`, `#results`, `#games`, `#log`). „Turniere“ öffnet die Turnierseite. Warnungen und
Hinweise stehen über jeder Ansicht.

| Reiter | Überschrift | Inhalt |
| :-- | :-- | :-- |
| Jetzt | Läuft gerade | die laufenden Matches, je als Karte mit dem spätesten erwarteten Ende |
| Jetzt | Laufende Partie auf Lichess | laufende oder letzte Partie deines Bots: Brett, Uhren, Bewertung, Tiefe, Knoten, erwartete Zugfolge, Bewertungskurve. Während einer Partie offen, sonst zugeklappt. Ohne Bot-Dateien ausgeblendet |
| Jetzt | Als Nächstes, Zuletzt beendet, Spielstärke, Lichess oder OGS, Meldungen | kurz neben dem laufenden Test: die nächsten drei geplanten Tests, die letzten drei Ergebnisse, die Elo deiner Engine, was der Bot tut, die Meldungen |
| Jetzt | Laufende Partie auf OGS | laufende oder letzte Partie von SiGo auf OGS aus dem Ordner seiner Partien (`[ogs] games` in `benchlab.ini`, sonst `ogs/games`): Go-Brett, Spieler, Uhren, letzte Suche, Gewinnchance. Beendete Partien stehen unter „Partien“ (Quelle „OGS“), Siege und Niederlagen unter „Ergebnisse“. Ohne Partien ausgeblendet |
| Tests | Alle Tests auf einen Blick | eine Zeile je gespeichertem Match, laufende zuerst: LLR oder Elo (grün angenommen, rot abgelehnt, gelb läuft), Name, Datum, Code-Vergleich, Bedenkzeit, Partien, Siege/Niederlagen/Remis und Partiepaare; der Name öffnet das Match; Go-Läufe stehen ebenso darin, ein beendeter öffnet seine Partien. Die Liste lässt sich mit Alle, Läuft, Angenommen, Abgelehnt und Offen filtern und nach Titel, Ordner, Commit oder Datum durchsuchen; je Seite stehen 10 Tests; mit der Klappliste „Je Seite“ wählst du 5, 10, 25, 50, 100 oder Alle, die Seitenzahl richtet sich danach, und der Browser merkt sich die Wahl |
| Jetzt | Der Testrechner | Last und Kerne in der Überschrift; darunter Arbeitsspeicher und Rechenzeit von Testpartien, Bot, Seite und allem anderen |
| Tests | Warteschlange | geplante, laufende und beendete Tests mit Zeiten; ein Klick auf einen Eintrag oben führt zu seinen Details, gruppiert nach Läuft, Geplant und Erledigt, jede Gruppe einklappbar. Ein laufender Test mit bekannter Partienzahl hat einen eigenen Fortschrittsbalken mit Prozentangabe, auch eine Bayes-Optimierung |
| Ergebnisse | Beendete Tests | in den letzten 3 Tagen beendete Tests, je eine Zeile mit Urteil und Elo; Klick öffnet die Karte |
| Ergebnisse | Fortschritt von … | alle gespeicherten SPRT-Tests, je ein Balken: Er beginnt bei der Summe der bis dahin angenommenen Änderungen; abgelehnte Tests sind markiert und zählen nicht, unten steht die Gesamtsumme; Rangliste |
| Ergebnisse | Versionen, Teststellungen | gemessene Versionen und Testsätze, falls vorhanden |
| Ergebnisse | Archiv | alle Matches im Ordner; „Archiv laden“ drücken, dann auf einen Namen zum Öffnen |
| Ergebnisse | Gegner, Engine | Reiter neben „Spielstärke“, „Lichess“ und „Eröffnungen“: Elo gegen jede fremde Engine, die Gegner-Karten nach Name, stärkste, schwächste oder neueste zuerst sortiert. Eine Karte zeigt die Elo des letzten Matches (grün oder orange nur außerhalb des Fehlerbereichs), die Änderung zum letzten mit denselben Einstellungen, Siege, Remis und Niederlagen und je Match eine Zeile, die den Test öffnet; die Tabelle „Alle Ergebnisse“ darunter folgt derselben Reihenfolge, die Matches gegen einen Gegner zusammen, neueste zuerst (bei „neueste zuerst“ rein nach Datum); Zeitverluste, Abstürze, Tempo und Tiefe je Test; eine Farbe steht für gleiche Bedingungen, nur die sind vergleichbar |
| Partien | Alle Partien dieses Tests | Knopf „Partien laden“: jede Partie des gewählten Schachtests, gefiltert nach Sicht, Ergebnis und Ende; ein Klick auf die Nummer spielt sie nach |
| Partien | Partie nachspielen | beendete Partie nachspielen; Pfeiltasten oder die vier Knöpfe; PGN-Download |

Das Dashboard zeigt den Testrechner auch auf der Übersicht, die Kurven einer Parameter-Abstimmung
auf dem SPSA-Reiter.

**Eine Testkarte** zeigt Partien, Siege, Remis und Niederlagen der neuen Fassung, Elo und nElo mit
95-%-Bereich, den LLR-Balken zwischen „abgelehnt“ und „angenommen“, eine Hochrechnung und eine rote
Warnung bei Zeitüberschreitungen, Abstürzen, Hängern oder illegalen Zügen. Die Grafik
„LLR-Verlauf bis zur Grenze“ zeigt beide Grenzen mit ihren Werten: über null grün, unter null orange,
der aktuelle Wert am letzten Punkt und oben, wie weit der Weg zu einer Grenze ist. „Auffällige Partien“
nennt sehenswerte Partien (klarer Vorteil nicht gewonnen, oder ein Bewertungssprung); ein Klick
spielt sie ab diesem Zug nach. „Mehr Zahlen“ ergänzt Partien je Minute, voraussichtliches Ende,
LOS, Remisquote, Partiepaare, Elo- und LLR-Verlauf, Tiefe und Tempo je Fassung, Testbedingungen,
den Vergleichslink, Ergebnisse nach Farbe und Eröffnung, wie Partien endeten und die Partielänge.

**Rangliste:** höchstens alle 10 Minuten neu berechnet und nicht während einer Tempomessung. Das
älteste Programm steht auf 0. Ein Programm, das gegen den Rest nur gewonnen oder nur verloren hat,
hat keine Wertung und fehlt. Nur Programme mit gemeinsamen Gegnern erscheinen; Läufe ohne
`run.json`, deren Spieler nur `new` und `base` heißen, bleiben außen vor. Verschiedene
Bedenkzeiten machen den Vergleich grob.

**„Keine Verbindung“** heißt, der Browser erreicht den Server nicht.

**„Stand von … Der Testrechner liest die Partien neu ein.“** Nach einem Neustart liest der Server erst alle
Partien, was auf einem ausgelasteten Rechner eine Weile dauern kann. Bis dahin zeigt die Seite, was sie zuletzt
gezeigt hat (dafür braucht es `--cache`).
Was er gelesen hat, liegt neben dem Cache (`games/`, `openings.json`); beides darf jederzeit gelöscht werden.

**Lichess-Bot:** nutzt das Debug-Protokoll von
[lichess-bot](https://github.com/lichess-bot-devs/lichess-bot). `[bot] account` auf den
Benutzernamen des Bots setzen, damit die Seite seine Farbe kennt.

## Gewinnwahrscheinlichkeit bei Go-Partien

Ein Go-Lauf zeichnet Züge und Zeiten auf, aber keine Bewertung. Nenne in `benchlab.ini` eine GTP-Engine, die `lz-analyze` kennt (SiGo, Leela Zero oder KataGo, das dann die Gewinnwahrscheinlichkeit der Seite am Zug melden muss):

```ini
[go]
analyze = /pfad/zu/sigo
seconds = 0.3
```

Die Seite geht dann jede beendete Go-Partie von selbst durch, den neuesten Lauf zuerst, eine angesehene Partie vor den anderen, und speichert die Ergebnisse im Ordner `goeval` neben `--cache`. Solange ein Test oder eine Tempomessung läuft, wartet sie. Beim Nachspielen erscheint die Gewinnwahrscheinlichkeit als Kurve (Schwarz oben) und je Zug. Sie ist das nachträgliche Urteil dieser Engine, nicht das, was die Spieler während der Partie sahen. Eine Partie mit 80 Zügen dauert bei 0,3 Sekunden je Zug etwa 25 Sekunden.

## Schach oder Go

Gibt es von beiden Spielen etwas, steht in der Kopfzeile jeder Seite vor der Sprachauswahl ein Schalter
„Schach | Go“. Alle Seiten zeigen dann nur das gewählte Spiel: Tests, Warteschlange, Ergebnisse, Bretter und
Dashboard. Der Browser merkt sich die Wahl. Bei nur einem Spiel gibt es keinen Schalter. Läuft gerade ein
Test des anderen Spiels, sagt die Warteschlange das und bietet den Wechsel an.

## Turnierseite

Der Schalter „Schach | Go“ in der Kopfzeile wählt das Spiel, siehe [Schach oder Go](#schach-oder-go).

Ein Turnier ist ein Match mit drei oder mehr Engines: ein **Rundenturnier** (jeder gegen jeden), ein
**Gauntlet** (deine Engine spielt gegen jede andere, diese nicht untereinander), ein **K.-o.-Turnier**
(Matches in Runden, wer verliert, ist raus) oder ein **Schweizer System** (feste Rundenzahl, Engines
mit gleichen Punkten treffen sich).

### Ein Turnier einstellen

1. Du brauchst [fastchess](INSTALL_de.md) und mindestens drei Engines als Programme, die UCI sprechen.
2. Gehe in deinen Testordner und nenne die Engines. Die erste ist deine (die geprüfte Engine):

```sh
cd ~/enginetests
python3 ~/benchlab/sprt/sprt.py tournament /Pfad/zu/deiner-engine /Pfad/zu/engine-b /Pfad/zu/engine-c
```

3. Starte die Zuschauerseite, falls sie nicht läuft (nach einem Update von BenchLab einmal neu):
   `python3 ~/benchlab/watch/server.py --root ~/enginetests`
4. Öffne `http://<Rechner>:8765/tournament` (Knopf „Turniere“ auf der Zuschauerseite).

Das spielt ein **Rundenturnier** mit 100 Partien je Paarung bei `6+0.06` (6 Sekunden je Partie plus
0,06 je Zug). Ein Programm im `PATH` genügt mit seinem Namen. Ergänzen musst du nur, was anders sein
soll:

| Option von `tournament` | Vorgabe | Bedeutung |
| :-- | :-- | :-- |
| `--games N` | 100 je Paarung | Zahl aller Partien; jede Paarung bekommt gleich viele, jede Eröffnung mit beiden Farben |
| `--tc TC` | `6+0.06` | Sekunden je Partie + Zuschlag je Zug |
| `--gauntlet` | aus | deine Engine spielt gegen jede andere, diese nicht untereinander |
| `--knockout` | aus | K.-o.-Turnier mit 3 bis 64 Engines; `--games` ist dann die Zahl je Match (gerade, 4) |
| `--swiss RUNDEN` | aus | Schweizer System über 1 bis (Engines − 1) Runden; `--games` ist dann die Zahl je Paarung (2) |
| `--set "ENGINE:SCHLÜSSEL=WERT,..."` | | eigene `threads`, `hash`, `tc`, `nodes`, `depth` oder `book` einer Engine |
| `--openings DATEI.bin` | | Startstellungen aus einem Polyglot-Buch |
| `--book-depth N` | 16 | Halbzüge, die aus dem Buch genommen werden |
| `--seed N` | zufällig | der Auswahl aus dem Buch, um die Stellungen zu wiederholen |
| `--title TEXT` | | Name auf der Seite |
| `--name NAME` | `tournament` | Name des Laufordners |
| `--concurrency N` | schnelle Kerne | gleichzeitige Partien; nicht neben einem anderen Test laufen lassen |

Zum Beispiel `tournament a b c --games 60 --tc 10+0.1 --title "Pokal"`. Bei 3 Engines sind es 3
Paarungen, bei 4 Engines 6, bei 5 Engines 10, die Vorgabe also 300, 600 und 1000 Partien. Die
übrigen Match-Optionen von `start` (`--option`, `--openings`, `--tb`, `--dry-run`, …) gehen auch.

`sprt.py status` zeigt die Tabelle im Terminal, `sprt.py stop` und `resume` halten das Turnier an und
setzen es fort. `sprt.py start --new … --opponent … --opponent … --round-robin --games N` ist dasselbe
Match ausgeschrieben.

### K.-o. und Schweizer System

```sh
python3 ~/benchlab/sprt/sprt.py tournament deine-engine b c d e --knockout --games 4 --tc 10+0.1
python3 ~/benchlab/sprt/sprt.py tournament deine-engine b c d e f --swiss 3
```

BenchLab setzt, lost aus und wertet; fastchess spielt jede Partie. Alles kommt in einen Laufordner mit
einer `games.pgn` (PGN-Tag `Round` ist `Runde.Match.Partie`). `status` zeigt die Runden und endet mit 0,
sobald das Turnier entschieden ist; `stop` und `resume` spielen keine fertige Partie noch einmal.
`--concurrency` ist die Zahl der gleichzeitigen Partien.

**Setzliste:** Engines mit einer Wertung in `[reference]` der benchlab.ini stehen nach ihrer Wertung
vorn, die anderen folgen in der genannten Reihenfolge.

**K.-o.:** 1 trifft auf die letzte, 1 und 2 können sich erst im Finale treffen; ist die Zahl der Engines
keine Zweierpotenz, haben die höchsten Gesetzten in Runde 1 ein Freilos. Alle Partien eines Matches
werden gespielt, jede Eröffnung mit beiden Farben. Bei Gleichstand folgen zwei Partien mit neuer
Eröffnung, höchstens dreimal; danach kommt die höher Gesetzte weiter. Ein Spiel um Platz 3 gibt es nicht.

**Schweizer System:** In Runde 1 spielt die obere Hälfte der Setzliste gegen die untere, danach treffen
sich Engines mit gleichen Punkten. Niemand trifft sich zweimal; gibt es keine solche Runde mehr, endet
das Turnier früher. Bei ungerader Zahl setzt die am schlechtesten platzierte Engine ohne bisheriges
Freilos aus und bekommt die Punkte einer gewonnenen Paarung. Reihenfolge: Punkte, Buchholz (Summe der
Gegnerpunkte), Sonneborn-Berger, Siege, Name. Bei einer Partie je Paarung bekommt Weiß, wer seltener
Weiß hatte.

### Einstellungen je Engine

In jeder Turnierart kann eine Engine eigene Einstellungen haben; was nicht gesetzt ist, kommt vom
Turnier. Genannt wird die Engine wie in der Befehlszeile, mit ihrem Dateinamen oder ihrem UCI-Namen:

```sh
python3 ~/benchlab/sprt/sprt.py tournament a b c --set "b:threads=2,hash=128" --set "c:tc=5+0.05"
```

`book=DATEI` gibt einer Engine ein eigenes Eröffnungsbuch; sie braucht dafür die UCI-Optionen `OwnBook`
und `BookFile` (oder `MainBookFile` wie bei SiCE). Abweichende Einstellungen stehen hinter dem Namen,
zum Beispiel `SiCE [hash=128]`, und die Rangliste führt eine solche Engine getrennt. Hat deine geprüfte
Engine eine eigene Bedenkzeit oder Knoten- oder Tiefengrenze, zählt das Turnier nicht für die aktuelle
Elo. Braucht ein Turnier mehr Kerne als der Rechner hat, gibt es eine Warnung.

### Eröffnungen aus einem Polyglot-Buch

`--openings buch.bin` zieht die Startstellungen aus einem Polyglot-Buch: von der Grundstellung aus jeden
Zug nach seinem Gewicht, bis `--book-depth` Halbzüge (16) oder das Buch zu Ende ist. Die Stellungen sind
verschieden, solange das Buch es hergibt, sonst wiederholen sie sich und `start` sagt das. Der Zufallswert
bleibt beim Lauf, sodass `resume` und Stechpartien dieselben Stellungen nehmen; `--seed` wiederholt sie.
Das gilt nur für Turniere; `start` nimmt EPD und PGN.

### Das Formular „Neues Turnier“

Mit `--allow-control` hat die Turnierseite ein Formular für alle vier Arten. Ein Browser auf dem
Testrechner kann es sofort benutzen, ein anderes Gerät braucht das Token (siehe [Das Token](help_de.md#das-token));
ohne Token sagt die Seite, wie man das Gerät koppelt.
Angeboten werden

- als Engines die ausführbaren Dateien in `engines/chess/` oder direkt in `engines/` des Testordners
  (`[paths] engines` ändert den Ordner `engines/`); man tippt sie in der gewünschten Reihenfolge an, die erste ist die geprüfte Engine;
- als Eröffnungen die mitgelieferten und die `.bin`-Bücher in `books/`;
- Bedenkzeit, gleichzeitige Partien, Threads, Hash und die Einstellungen je Engine;
- die Abbruchregeln (Aufgabe, Remis) und Syzygy-Tabellen, wenn `[paths] tablebases` gesetzt ist.

„Jetzt starten“ wird abgelehnt, solange etwas anderes testet oder misst. „In die Warteschlange“ bereitet
den Lauf vor; er wartet unter „Tests“ wie jeder vorbereitete Lauf. Ist der Rechner dabei beschäftigt, wird
die Bedenkzeit nicht an sein Tempo angepasst. Andere Pfade nimmt die Seite nicht an, und sie lädt nichts hoch.

Liegen Engines in `engines/go/`, hat das Formular einen Schalter Schach | Go (gibt es den Schalter „Schach | Go“ in der Kopfzeile, wählt dieser auch das Spiel des Formulars). Für Go bietet es Brett,
Komi, Bedenkzeit, Eröffnungen (`.sgf`- und `.txt`-Dateien in `books/`) und je Engine eine eigene
Bedenkzeit; siehe [Go-Turniere](#go-turniere).

### Was die Seite zeigt

Den Fortschritt, die laufenden Partien, die Tabelle (Punkte, Siege, Remis, Niederlagen, Prozent und
Sonneborn-Berger) und die Kreuztabelle: je Paarung Punkte und Partien sowie die letzten 12 Ergebnisse. Zeigt man auf ein
Feld, erscheinen die Punkte mit Weiß und mit Schwarz. Ein Rundenturnier ist nach Punkten geordnet,
dann nach Sonneborn-Berger, Siegen und Name. Beim Gauntlet steht die geprüfte Engine oben, die
anderen folgen nach ihren Punkten in Prozent. Die Zahlen auf der Testkarte und im Dashboard bleiben
die von `--new` gegen die anderen. Das „?“ hinter SB im Tabellenkopf (am Handy unter der Tabelle)
erklärt Sonneborn-Berger.

Darunter listet ein Schachturnier seine letzten 40 beendeten Partien; ein Klick spielt eine auf der
Zuschauerseite nach.

Ein **K.-o.-Turnier** zeigt statt Tabelle und Kreuztabelle den Turnierbaum: eine Spalte je Runde (am
Handy untereinander), je Match beide Engines, ihre Punkte und die Einzelergebnisse; wer weiterkam, steht
fett, das laufende Match ist umrandet. Ein **Schweizer Turnier** zeigt die Tabelle mit Buchholz und
Sonneborn-Berger und darunter die Paarungen, je Runde ein Knopf. Beide listen alle beendeten Partien zum
Nachspielen und bieten das PGN aller Partien.

## Go-Läufe (SiGo)

BenchLab spielt kein Go, es zeigt, was `sigo-match`, das Match-Programm von
[SiGo](https://github.com/silitho/SiGo), beim Spielen schreibt. Gib jedem Lauf einen Ordner unter
deinem Testordner und nenne die Ereignisdatei `events.ndjson`:

```sh
cd ~/enginetests
mkdir -p runs/go-aenderung
/pfad/zu/sigo-match --new "/pfad/zu/sigo-neu" --base "/pfad/zu/sigo-alt" \
    --state runs/go-aenderung/state.txt --events runs/go-aenderung/events.ndjson
```

Der Ordnername ist der Titel; eine Datei `run.json` mit `{"title": "..."}` daneben gibt einen anderen.

- **Zuschauerseite:** Brettgröße, Komi, Regeln, Partien, bei zwei Engines Siege, Niederlagen, Elo,
  LOS, LLR mit Verlauf und das Urteil des SPRT, Punkte je Farbe, der mittlere Punktabstand und die
  laufenden Partien auf dem Brett: Zugnummer, letzter Zug (Ring), wer am Zug ist und die gefangenen
  Steine. 
- **Turnierseite:** Läufe mit drei oder mehr Engines, mit Tabelle und Kreuztabelle.

Der Punktabstand zählt nur ausgezählte Partien, keine Aufgaben, Zeitüberschreitungen oder Ausfälle.
Ab `sigo-match` 0.6.1 zeigen die Seiten auch die geplante Partienzahl, die Bedenkzeit, die
SPRT-Grenzen und ein Gauntlet. Liegen im Testordner nur Go-Läufe, lassen die Seiten weg, was für Schach ist: das Archiv
und auf dem Dashboard die Kacheln zu Elo, Tempo und Diagrammen. Die Dashboard-Ansicht „Partien“ listet die
beendeten Go-Partien jedes Laufs; eine Nummer öffnet das Nachspielen. Die Ansicht
„Warteschlange“, „Als Nächstes“ und die Warteschlangen-Kachel erscheinen, wenn ein Go-Lauf wartet. In der Ansicht
„Partien“ lassen sich die beendeten Partien eines Go-Laufs auf dem Go-Brett Zug für Zug nachspielen,
mit gefangenen Steinen und Zugzeit, auch als Kurve (Schwarz nach oben). Die Kurve der Gewinnwahrscheinlichkeit braucht [eine auswertende Engine](#gewinnwahrscheinlichkeit-bei-go-partien). Die Turnierseite bietet die Partien eines Turniers als SGF an, wenn BenchLab den Lauf gestartet hat; sonst schreibt sie `sigo-match --sgf`. Go-Läufe stehen [in der Warteschlange](#go-läufe-in-der-warteschlange), aber nicht im Archiv oder in den Meldungen.

Die Zuschauerseite zeigt für Go dieselben Ansichten wie für Schach, wo es Werte gibt, auch Fortschritt,
Gegner, Zustand der Engine und alle Partien eines Laufs; Tabellen, Karten und Zahlen sehen auf allen Seiten
gleich aus.

Das Dashboard zeigt immer nur ein Spiel und zählt die Werte für Go nie mit denen für Schach zusammen. Der Schalter „Schach | Go“ in der Kopfzeile wählt das Spiel (siehe [Schach oder Go](#schach-oder-go)). Für Go:

- **Übersicht:** der laufende Lauf, die Läufe der letzten 7 Tage, die Summe der angenommenen Änderungen,
  Gewinne und Rückschritte und der Testrechner.
- **SPRT:** jeder laufende oder neuere Lauf mit Grenzen: LLR und sein Verlauf, Partien, Siege und
  Niederlagen, Elo, LOS und die Partiepaare.
- **Engine:** wie im Schach je Lauf ein Balken für Zeit je Zug, längsten Zug und Partielänge der ersten
  Engine („neu“), eine Tabelle der Läufe und eine Farbe je Brettgröße und Bedenkzeit; Zeitverluste und
  Ausfälle über alle Engines. Mit einem `sigo-match`, das die Suche mitschreibt (SiGo ab 0.12.1),
  zusätzlich Simulationen je Sekunde und Besuche je Zug; das Nachspielen zeigt dann die Gewinnchance aus
  der Suche der Engines. Die Simulationen sind aus den Besuchen gerechnet und bei weiterverwendetem
  Suchbaum etwas zu hoch.
- **Gegner:** die Ergebnisse der Läufe zwischen mit `--engine` benannten Engines. Tests mit `--new` und
  `--base` stehen unter SPRT. Jede Paarung hat über der Tabelle eine Kachel mit der letzten Elo und dem
  Verlauf über ihre Läufe.
- **Rangliste:** die Ordo-Liste über die beendeten Partien von Engines mit eigenem Namen; „neu“ und
  „alt“ zählen nicht, weil sie nicht sagen, welches Programm gespielt hat.

- **SPSA** und **Bayes:** die Abstimmungen von [`gotune.py`](#die-go-engine-von-sigo-abstimmen).

### Go-Turniere

Für Go gibt es dieselben vier Turnierarten. Eine Go-Engine ist ein Programm, das GTP spricht, oder ein
Startskript dafür; die Partien spielt `sigo-match` (`[paths] sigo_match` in `benchlab.ini`, sonst aus dem
PATH). Die Engines gehören nach `engines/go/`, zum Beispiel eine Datei `engines/go/sigo`:

```sh
#!/bin/sh
exec /pfad/zu/sigo --playouts 2000
```

Mach sie ausführbar (`chmod +x`); der Pfad darf keine Leerzeichen enthalten. Ein Turnier startest du mit
dem Formular „Neues Turnier“ (Schalter Schach | Go) oder auf der Kommandozeile:

```sh
python3 ~/benchlab/sprt/gomatch.py tournament engines/go/a engines/go/b engines/go/c --knockout
```

| Option von `gomatch.py tournament` | Vorgabe | Bedeutung |
| :-- | :-- | :-- |
| `--gauntlet`, `--knockout`, `--swiss RUNDEN` | Rundenturnier | Turnierart |
| `--games` | 2, K.-o. 4 | Partien je Paarung oder Match, gerade: jede Eröffnung mit beiden Farben |
| `--size` | 9 | Brett: 9, 13 oder 19 |
| `--rules` | chinese | `chinese`, `japanese`, `korean`, `aga`, `new-zealand` oder `tromp-taylor` |
| `--komi` | nach Regeln: 7.5, japanese und korean 6.5, new-zealand 7 | Komi |
| `--time` | `st=1` | `st=S` je Zug, `GRUNDZEIT+ZUGABE`, `GRUNDZEIT,PERIODE,STEINE` oder `byoyomi:G,P,N`, ganze Sekunden |
| `--set ENGINE:tc=ZEIT` | | eigene Bedenkzeit einer Engine |
| `--openings`, `--opening-plies` | zufällig | Textdatei, SGF-Datei oder Ordner mit SGF-Dateien |
| `--concurrency` | halbe Kernzahl | Partien gleichzeitig |
| `--sigo-match` | `benchlab.ini`, PATH | das spielende Programm |
| `--config`, `--name`, `--title`, `--text`, `--runs` | | wie bei den anderen Befehlen |
| `--dry-run` | | nur vorbereiten; der Lauf wartet in der Warteschlange |

`gomatch.py resume` und `gomatch.py stop` mit dem Ordner des Laufs setzen ihn fort und halten ihn an;
eine beendete Partie wird nicht neu gespielt. Gespielt wird nach chinesischen Regeln, wenn `--rules` oder das
Formular nichts anderes wählt; `sigo-match` wertet nach ihnen. GTP überträgt sie nicht, deshalb stellt jede
Engine ihre Regeln selbst in ihrem Startskript ein, das sie in der Variablen `BENCHLAB_GO_RULES` bekommt,
zum Beispiel für GNU Go:

```sh
#!/bin/sh
case "$BENCHLAB_GO_RULES" in japanese|korean) r=--japanese-rules ;; *) r=--chinese-rules ;; esac
exec gnugo --mode gtp $r
```

Aufgabe entscheidet die Engine. Die Turnierseite
zeigt Fortschritt, Tabelle, Kreuztabelle, Turnierbaum oder Runden und die Partien zum Nachspielen und
bietet sie als SGF an.

## Dashboards

Jede Seite nennt oben die Version von BenchLab. `http://<Rechner>:8765/dashboard` (Knopf „Dashboard“ auf der Zuschauerseite) zeigt dieselben Daten als
Diagramme:

- **Übersicht:** die aktuelle Elo deiner Engine (siehe unten), der laufende Test, die Stärke über die Versionen (aus `history.py series`, sonst die
  Summe der angenommenen SPRT-Tests, das ist eine Obergrenze) mit dem 95-%-Bereich als Band und Releases als
  großen Ringen (ein Umschalter zeigt stattdessen den Schritt je Version), die Rückschritt-Suche (siehe
  Versionen), die Tests der letzten 7 Tage, das Tempo,
  Gewinne und Rückschritte und was als Nächstes kommt. Auf einem breiten Bildschirm steht die Liste der Gewinne und Rückschritte rechts und zeigt so viele Tests, wie neben den Rest passen, sonst die letzten 8 unter dem Graphen.
- **Jedes Diagramm:** Darauf zeigen, antippen oder die Pfeiltasten zeigen den nächsten Wert mit Bereich und
  Partien. Steht ein einzelner Test dahinter, führt ein Klick (oder „Test öffnen“ im Hinweisfeld) dorthin.
- **SPRT:** LLR-Kurve mit beiden Grenzen, Partien, Elo und eine grobe Schätzung, wann eine Grenze
  erreicht wird; Partiepaare (pentanomial), LOS, nElo; Zeit, Tiefe und Knoten je Zugnummer.
- **SPSA:** wie weit sich jeder Parameter bewegt hat, in Schrittweiten (`c_end` aus der Zustandsdatei
  im selben Ordner), Knöpfe zum Kopieren der Werte oder eines SPRT-Befehls, eine Kurve je Parameter.
- Das „?“ hinter der Überschrift jedes Tests unter SPRT und SPSA erklärt das Verfahren; unter SPRT haben auch
  LLR und Elo eines.
- **Engine:** Knoten je Sekunde, Tiefe, Zeitverluste, Abstürze, Hänger und illegale Züge je Test.
  Außerdem Zeit je Zug, Partielänge, Siege von Weiß, Remisquote und vorzeitig gewertete Partien; für Go
  dasselbe mit den Siegen von Schwarz und den aufgegebenen Partien.
- **Gegner:** Ergebnisse und Elo gegen fremde Engines (`sprt.py start --opponent`) über die Versionen;
  „Sortierung“ bestimmt die Reihenfolge der Karten, wie unter Ergebnisse → Gegner.
- **Partien:** alle Partien eines Tests, gefiltert nach Seite, Ergebnis und Ende; die Nummer öffnet die
  Nachspielansicht. Bei mehreren Engines auch Kreuztabelle und Punkteverlauf.
- **Rangliste:** die Ordo-Liste mit Fehlerbalken, Punkten von Weiß, Remisquote und CFS
  (Wahrscheinlichkeit, dass ein Platz wirklich vor dem nächsten liegt).
- **Bayes:** für Zustandsdateien von `bayes.py`, deren Name `bayes` enthält: geschätzte Stärke entlang
  jedes Parameters, seine Wichtigkeit und der Verlauf der Suche. Das „?“ hinter der Überschrift erklärt das
  Verfahren. Für Erklärungen zu deinen Werten legst du eine Datei neben die Zustandsdatei,
  `bayes_x.help.json` zu `bayes_x.json`: `{"MeinWert": {"de": "Was er tut.", "en": "What it does."}}`.
  Ein Text unter `""` steht bei der Überschrift.
- Läufe werden in der Ansicht „Warteschlange“ der Zuschauerseite gestartet, angehalten und gelöscht, nicht im Dashboard.

### Aktuelle Elo

Bei Go ist die Engine im Test das erste Programm eines Laufs (mindestens 40 Partien; „neu“ gegen „alt“
zählt nicht). Steht die Wertung des Gegners unter `[reference]`, ist der Wert die Elo, sonst der
Elo-Abstand zu diesem Gegner.

Die Übersicht des Dashboards und der Zuschauerseite nennen die Stärke deiner Engine: die Version, die
Elo mit ihrem 95-%-Bereich und das Datum des Matches, das Dashboard auch Gegner, Partien und Bedenkzeit.
Der Wert stammt aus dem neuesten beendeten Match mit mindestens 40 Partien gegen Engines, deren Wertung
BenchLab kennt. Ein Match, in dem deine Engine absichtlich gebremst war (`UCI_LimitStrength=true`,
`NpsLimit`, `EvalBlur`, gesenktes `Skill Level`), zählt nicht. Die
Wertungen kommen so zu BenchLab:

- `sprt.py start --levels 2800,3000 …` kennt die Wertungen aus den Stufen, oder
- du nennst sie in der benchlab.ini, mit dem Namen, den die Engine meldet:

      [reference]
      Stockfish 19 = 3000

  Nur eintragen, wenn die Engine in deinen Matches wirklich mit dieser Wertung spielt, etwa weil du sie
  mit `UCI_Elo` begrenzt hast. Gegner ohne Wertung zählen nicht.

`UCI_Elo` und veröffentlichte Wertungen wurden unter anderen Bedingungen gemessen (Bedenkzeit,
Rechner). Den Wert also als groben Maßstab lesen, nicht als Platz in einer Rangliste.

Die Nachspielansicht der Zuschauerseite zeigt die Bewertungen beider Programme als zwei Linien,
markiert, wo sie um mehr als 1,5 Bauern auseinanderliegen, und ein Klick auf die Kurve springt zum Zug.

## Das Token

Mit `--allow-control` kann ein Browser auf dem Testrechner selbst ohne Weiteres anhalten, fortsetzen und umsortieren. Jedes andere Gerät braucht ein Token. Abtippen muss man es
nicht:

1. Den Server starten. Er gibt zwei Links aus, die das Token enthalten, einen für diesen Rechner und
   einen für das Heimnetz:

       python3 watch/server.py --root <Testordner> --queue queue.json --allow-control

2. Einen davon öffnen. Der Browser merkt sich das Token; es verschwindet aus der Adresse.
3. Link verloren? Auf dem Testrechner als derselbe Benutzer wieder anzeigen:

       python3 watch/server.py --link                  # mit --port <n> bei anderem Port

Jeder Start erzeugt ein neues Token, alte Links gelten dann nicht mehr. Mit `--keep-token` bleibt es
über Neustarts gleich. `BENCHLAB_TOKEN=<eigenes>` legt es selbst fest. Der Server hält das aktuelle
Token in `~/.config/benchlab/link-<port>.json` (anderer Ordner: `BENCHLAB_STATE`), nur für dich
lesbar. Wer den Link hat, kann deine Tests anhalten: nicht weitergeben. Die Seite ist
unverschlüsselt, also nur in einem Netz benutzen, dem du vertraust. Ein behaltenes Token wechselt
man, indem man diese Datei löscht und den Server neu startet.

### iPad oder iPhone koppeln

Öffne die Seite in einem Browser auf dem Testrechner selbst und drücke in der Ansicht „Warteschlange“ auf **Gerät koppeln**. Ein QR-Code mit dem Heimnetz-Link samt Token erscheint; scanne ihn mit der Kamera von iPad oder iPhone und öffne die Seite. Das Gerät hat dann die Tasten und behält sie mit `--keep-token`; auf einem nicht gekoppelten Gerät sind sie nicht zu sehen. Der Testrechner selbst muss nicht gekoppelt werden. Ein Feld zum Eintippen des Tokens gibt es nicht; ein Rechner ohne Kamera öffnet den Link, den `server.py --link` anzeigt. Knopf und Code bekommen ein Browser auf dem Testrechner und ein Gerät, das das Token schon hat: Ein gekoppeltes iPad kann also das nächste Telefon koppeln. Wer gekoppelt ist, kann den Zugang damit weitergeben.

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

### Reihenfolge ändern

Mit `server.py --queue <Datei> --allow-control` hat jeder wartende Test in der Ansicht Warteschlange
die Knöpfe „Anfang“, „auf“, „ab“ und „Ende“. Ein anderes Gerät als der Testrechner muss dafür einmal gekoppelt sein (siehe „iPad oder iPhone koppeln“). Die
neue Reihenfolge wird in die Warteschlangendatei geschrieben; vorbereitete Läufe, die nicht darin
standen, kommen als `{"folder": "..."}` dazu. Eine fehlende Datei wird angelegt, eine fehlerhafte
bleibt unverändert.

### Starten, anhalten, beenden und löschen

Mit `--allow-control` hat ein Test in der Warteschlange, den `sprt.py` oder `gomatch.py` angelegt hat, diese Tasten; jede fragt nach, bevor sie etwas tut:

| Taste | Wirkung |
| :-- | :-- |
| Start, Weiter | startet einen vorbereiteten Test oder lässt einen angehaltenen weiterlaufen. Abgelehnt, solange ein anderer Test oder eine Tempomessung läuft |
| Pause | beendet das Programm des Tests; die gespielten Partien bleiben |
| Stop | beendet den Test und setzt ihn auf Anfang. Der automatische Start lässt ihn in Ruhe, bis du „Start“ drückst |
| Löschen | beendet den Test und nimmt seinen Ordner und seinen Eintrag in der Warteschlange weg; fragt zweimal, beim zweiten Mal tippst du LÖSCHEN ein |

Nichts wird vernichtet: Die Ergebnisse eines beendeten Tests und gelöschte Ordner liegen danach in `<root>/.geloescht/`. Von dort kannst du sie zurückschieben oder endgültig entfernen. Tests, die eigene Skripte steuern, haben keine Tasten.

### In dieser Reihenfolge starten

Die Reihenfolge bestimmt auch, welcher Test als Nächstes startet, wenn neben dem Server dies läuft:

    python3 watch/server.py --root <Testordner> --queue queue.json --autostart

Der Server führt dann `watch/queuerun.py` selbst aus und beendet es mit sich. `--autostart-interval` (30)
ist der Abstand zweier Blicke in Sekunden. Ohne Server oder getrennt davon startest du dasselbe Programm
von Hand:

    nohup python3 watch/queuerun.py --root <Testordner> --queue queue.json > queuerun.log &

Schalte es nicht ein, wo ein eigenes Skript Tests aus derselben Liste startet: ein Test könnte doppelt starten.

| Option | Vorgabe | Bedeutung |
| :-- | :-- | :-- |
| `--root` | Pflicht | der Testordner, wie bei `server.py` |
| `--queue` | Pflicht | die Warteschlangendatei |
| `--config` | `<root>/benchlab.ini` | Einstellungsdatei |
| `--interval` | 30 | Sekunden zwischen zwei Blicken |
| `--once` | | einmal nachsehen, höchstens einen Lauf starten und enden |
| `--list` | | nur sagen, was als Nächstes starten würde |

- Gestartet werden Läufe, die mit `sprt.py start --dry-run` vorbereitet und noch nie gestartet sind,
  der oberste in der Warteschlange zuerst. Einträge, die nicht vorbereitet sind, `not_before` oder
  `done` haben oder Tempomessungen sind, werden übergangen. Angehaltene Läufe werden nicht fortgesetzt.
- Es wartet, bis der Rechner zweimal hintereinander frei ist: kein fastchess oder cutechess (auch aus
  eigenen Skripten), keine Abstimmung, Messung, Datenerzeugung oder `sprt.py` bei der Arbeit, kein
  Bestätigungslauf in Wartestellung. Es hält nie etwas an.
- Lässt sich ein Lauf nicht starten, hält der automatische Start an und die Seite zeigt den Grund,
  damit ein Fehler nicht die ganze Warteschlange verbraucht.
- Der Schalter „Automatischer Start“ auf der Seite oder `"paused": true` in der Datei hält ihn an.
  Wird `queuerun.py` beendet, ist er aus; laufende Partien laufen weiter.
- Ohne `nice` starten: Die Partien übernehmen seine Priorität.

### Go-Läufe in der Warteschlange

Ein Lauf von `sigo-match` steht in der Warteschlange, nachdem er vorbereitet wurde; gestartet wird dabei
noch nichts:

    python3 ~/benchlab/sprt/gomatch.py prepare --name aenderung -- /pfad/zu/sigo-match --new "/pfad/zu/sigo-neu" \
        --base "/pfad/zu/sigo-alt" --games 200

`--state` und `--events` lässt du weg: sie werden beim Start gesetzt. `queuerun.py` und die Startknöpfe
des Dashboards starten ihn dann wie einen Schachlauf, und ein angehaltener Lauf macht dort weiter, wo er
war. Von Hand: `gomatch.py resume runs/aenderung_…` und `gomatch.py stop runs/aenderung_…`.

| Option | Vorgabe | Bedeutung |
| :-- | :-- | :-- |
| `--name` | `go` | Name des Laufordners |
| `--title` | der Name | auf den Seiten gezeigt |
| `--text` | | was getestet wird |
| `--runs` | `runs` | Ordner der Läufe |
| `--settle` (resume) | 2 | Sekunden Wartezeit auf einen Fehler beim Start |

Die Dauer wird geschätzt aus der Partienzahl (`--games`, mit SPRT die Höchstzahl; im Turnier aus
`--rounds`), den gleichzeitigen Partien und der Zeit je Zug, die in früheren Go-Läufen gemessen wurde,
zuerst auf demselben Brett. Gibt es keinen, liefert die Bedenkzeit (`--time`) eine Obergrenze; fehlt auch
die, bleibt die Dauer offen, bis die erste Partie läuft, oder du gibst `"plan": {"minutes": 90}` in der
Warteschlangendatei an.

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
| `--openings` | `sprt/openings.epd` | EPD-Datei mit Startstellungen; je Schritt zufällig gewählt |
| `--no-adjudication` | aus | jede Partie zu Ende spielen |
| `--time-margin` | 50 | Millisekunden, die eine Uhr überziehen darf, bevor die Partie durch Zeit verloren ist |
| `--alpha`, `--gamma`, `--A-ratio` | 0.602, 0.101, 0.1 | SPSA-Konstanten; ohne Grund nicht ändern |

Gibt es die Zustandsdatei schon, werden `--params` und `--params-file` nicht beachtet. Partien werden
nach denselben Aufgabe- und Remisregeln gewertet wie im SPRT-Match und enden nach 500 Halbzügen
remis. Eine durch Zeit, Absturz oder illegalen Zug verlorene Partie zählt als Niederlage und wird
nach dem Schritt und am Ende in der Summe genannt; viele solche Partien heißen, dass dem Ergebnis
nicht zu trauen ist. Am Ende stehen die Werte als `setoption`-Zeilen da. Die Seite zeigt die Kurven, wenn die Ausgabe in eine `.log`-, `.txt`- oder
`.out`-Datei unter dem Testordner geht.

### Bayes-Optimierung für wenige Werte

    bayes.py --engine PROGRAMM --param PARAM [--param ...] [Optionen]

Für wenige UCI-Optionen, am besten eine bis drei und höchstens acht; für mehr nimm `spsa.py`. Ein
`PARAM` ist

| Form | Bedeutung |
| :-- | :-- |
| `name,min,max[,start]` | eine ganze Zahl in diesem Bereich |
| `name,min,max[,start],log` | ein Bereich, der nach Faktoren durchsucht wird (`min` über 0): 16 bis 64 zählt so viel wie 64 bis 256 |
| `name,a\|b\|c[,start]` | eine dieser Möglichkeiten, auch für eine check- (`false\|true`) oder combo-Option |

Ohne Startwert gilt die Vorgabe der Option. Setze Auswahlwerte in Anführungszeichen, weil die Shell
`|` selbst liest: `--param "Style,solid|wild"`.

Jede Iteration spielt `--pairs` Partiepaare (16) der Engine mit bestimmten Werten gegen dieselbe
Engine mit den Startwerten. Ein Gauß-Prozess schätzt die Punktausbeute über den ganzen Bereich und
wählt als Nächstes die Werte, bei denen sie am höchsten sein könnte. Die beiden Partien eines Paars
beginnen mit derselben Eröffnung bei getauschten Farben, und die Unsicherheit einer Iteration kommt
aus den Paaren, nicht aus den Einzelpartien. Weitere Optionen: `--iterations` (40), `--tc`
(`5+0.05`), `--concurrency` (Kerne minus eins), `--hash` (16), `--openings` (EPD-Datei), `--state`
(`bayes_state.json`, setzt einen Lauf fort, auch einen einer älteren Version), `--seed` (1). Braucht
`python-chess`. Die Prozentzahl ist die geschätzte Ausbeute gegen die Startwerte mit ihrer
Unsicherheit; bei wenigen Partien ist diese groß. Bei vielen Einstellungen braucht es mehr
Iterationen. Das Ergebnis mit einem SPRT bestätigen.

### Stellungen zum Tunen der Bewertung

    positions.py PARTIEN.pgn [...] --out train.epd

Nimmt ruhige Stellungen aus gespielten Partien: nicht im Schach, der nächste Zug schlägt nicht und
wandelt nicht um, keine Buchzüge, keine Mattbewertungen. Jede steht einmal als
`<Stellung> c9 "1-0";` in der Datei, mit `--format bracket` als `<Stellung> [1.0]`. `--per-game` (10)
begrenzt die Stellungen je Partie, `--skip` (8) lässt die ersten Halbzüge weg, `--max-score` (10)
klar entschiedene Stellungen, `--seed` (1) legt die Auswahl fest. Partien mit Zeitverlust, Absturz
oder illegalem Zug werden nicht benutzt. Rückgabewert: 0 geschrieben, 2 nichts zu schreiben.

### Trainingsdaten aus Selbstspiel

    datagen.py --engine PROGRAMM --out train.epd --games 10000 [--nodes 5000]

Die Engine spielt mit fester Knotenzahl je Zug gegen sich selbst. Jede Partie beginnt mit
`--random-plies` (8) zufälligen Halbzügen. Ruhige Stellungen werden als
`<Stellung> c9 "1-0"; ce 35;` geschrieben (Ergebnis der Partie, Bewertung in Hundertstelbauern für die
Seite am Zug); `--max-score` (20 Bauern) lässt entschiedene Stellungen weg. `--concurrency`, `--hash`
(16) und `--seed` (1) wie üblich. Jederzeit abbrechbar: Derselbe Befehl macht weiter, der Stand steht in
`train.epd.state`.

### Die Go-Engine von SiGo abstimmen

    gotune.py spsa|bayes --engine "/pfad/zu/sigo ..." --param ... [Optionen] [-- Optionen von sigo-match]

`spsa/gotune.py` setzt die Werte mit `sigo --set NAME=WERT` und lässt `sigo-match` die Partien spielen;
außer diesen beiden Programmen braucht es nichts (kein `python-chess`, keine Änderung an SiGo). Ihre Pfade
dürfen keine Leerzeichen enthalten.

    python3 spsa/gotune.py spsa --match /pfad/zu/sigo-match --engine "/pfad/zu/sigo --playouts 500" \
        --param c_puct,0.3,0.05,1.5,0.05 --param widen_initial,5,1,20,1 --iterations 500 > go-spsa.log
    python3 spsa/gotune.py bayes --match /pfad/zu/sigo-match --engine "/pfad/zu/sigo --playouts 500" \
        --param c_puct,0.05,1.5,0.3 --iterations 40

Bei `spsa` ist ein `--param` `name,wert,min,max,c_end[,r_end]` (`r_end` 0.002), bei `bayes` (höchstens acht
Einstellungen) `name,min,max,start[,log]`. `expand_visits`, `max_nodes`, `widen_initial`, `threads`, `batch` und
`cache` bleiben ganze Zahlen, alle anderen sind Kommazahlen; Ein/Aus-Einstellungen lassen sich nicht abstimmen.

| Option | Vorgabe | Bedeutung |
| :-- | :-- | :-- |
| `--match` | `sigo-match` | das Programm, das spielt |
| `--engine` | nötig | Aufruf von `sigo` ohne die abgestimmten Einstellungen |
| `--iterations` | 500 (spsa), 40 (bayes) | Zahl der Schritte |
| `--pairs` | 4 (spsa), 16 (bayes) | Partiepaare je Schritt |
| `--concurrency` | halbe Kernzahl | Partien gleichzeitig |
| `--size`, `--komi` | 9, wie `sigo-match` | Brett und Komi |
| `--time` | | Bedenkzeit von `sigo-match`: `Grundzeit,Periode,Steine` |
| `--state` | `gotune_spsa.json`, `bayes_go.json` | Stand; derselbe Aufruf macht weiter |

Leite die Ausgabe von `spsa` in eine `.log`-Datei und lege die Zustandsdatei von `bayes` (mit `bayes` im
Namen) in den Testordner: das Dashboard zeigt beide bei Go. Solange ein Lauf rechnet, startet
`queuerun.py` nichts anderes; als Eintrag der Warteschlange erscheint er nicht. Prüfe die Werte mit einem
SPRT von `sigo-match`.

## Versionen

    history.py series --repo ORDNER --build BEFEHL --binary PFAD REV REV [REV ...]
    history.py bisect --repo ORDNER --build BEFEHL --binary PFAD --good REV --bad REV

`--repo` ist ein Git-Checkout der Engine. Jede Revision wird mit dem Shell-Befehl `--build` in einem
Git-Worktree unter `builds/` im aktuellen Ordner gebaut; `--binary` ist das gebaute Programm, relativ
dazu. Dein Checkout bleibt unverändert. Gebaute Programme werden aufgehoben und wiederverwendet.

**series** lässt jede Revision gegen die davor spielen, `--games` Partien (400), und zeigt die
Elo-Differenzen und ihre Summe. Sie stehen in `--file` (`versions.json`); im Testordner ausgeführt,
zeigen Zuschauerseite und Dashboard sie an. Die Summe mehrerer Messungen hat einen größeren Fehler als
jede einzelne: das Band der Kurve ist dieser Fehler. Eine Revision mit einem Tag wie `v1.2` gilt als Release.

**bisect** halbiert die Commits zwischen `--good` und `--bad`, bis der erste schlechte gefunden ist.
Ein Commit ist gut, wenn er gegen `--good` einen SPRT ohne Rückschritt besteht (höchstens
`--max-games`, 20000). Mit `--check BEFEHL` entscheidet stattdessen dein Shell-Befehl: `{engine}`
wird durch das Programm ersetzt, Rückgabewert 0 heißt gut. Entschiedene Commits merkt sich
`--state` (`bisect.json`). Im Testordner gestartet, zeigt das Dashboard den Stand der Suche (`--state` muss dann ein Name wie
`bisect*.json` sein).

Beide kennen `--tc` (`10+0.1`), `--concurrency` (halbe Kernzahl), `--openings` und `--fastchess`. Die
Einstellungen kommen aus `benchlab.ini` im aktuellen Ordner. Rückgabewert: 0 fertig, 2 konnte nicht
laufen oder ein Match blieb ohne Entscheidung.

## KI-Assistenten (MCP)

`mcp/benchlab_mcp.py` ist ein Server für das Model Context Protocol. Eine KI, die es spricht (etwa
Claude oder Mistral Vibe), kann fragen, welche Tests es gibt, wie einer steht, was alle Tests zusammen
sagen und welche Partien gespielt wurden, und, wenn du es erlaubst, Tests starten und die Warteschlange
verwalten. Die KI startet den Server selbst; du trägst nur den Befehl in
ihre Einstellungen ein, zum Beispiel

```
claude mcp add benchlab -- python3 /pfad/zu/benchlab/mcp/benchlab_mcp.py --root /pfad/zum/testordner
```

für Mistral Vibe (`--arg=--root` mit Gleichheitszeichen schreiben, ein einzelnes `--root` wird abgelehnt; geprüft mit Vibe 3.2.9)

```
vibe mcp add benchlab --transport stdio --command python3 --arg=/pfad/zu/benchlab/mcp/benchlab_mcp.py --arg=--root --arg=/pfad/zu/testordner
```

Vibe speichert das in `~/.vibe/config.toml`; `/mcp benchlab` zeigt in einer Vibe-Sitzung die Werkzeuge.

oder, für Programme, die eine JSON-Datei lesen:

```
{"mcpServers": {"benchlab": {"command": "python3",
  "args": ["/pfad/zu/benchlab/mcp/benchlab_mcp.py", "--root", "/pfad/zum/testordner"]}}}
```

Werkzeuge zum Lesen:

- `current_tests`: alles, was gerade läuft (Matches, Bayes- und SPSA-Optimierungen, Go-Matches), und ob
  eine Tempomessung läuft.
- `list_runs`, `run_status`: alle Matches bis vier Ebenen unter dem Testordner und der Stand eines Matches.
- `games`, `game`: die beendeten Partien eines Matches oder des Lichess-Bots (Lauf `lichess`), nach
  Ergebnis, nach Art des Endes oder nur die auffälligen, und die Züge einer Partie mit Bewertungen und
  Zeitangaben. Bei Go-Matches
  kommen die Züge mit Zeiten, Gewinnwahrscheinlichkeiten (wenn die Engine sie nennt) und dem Schlussbrett.
- `lichess`: die laufende oder letzte Partie des Lichess-Bots, seine letzten Partien und die Bilanz.
- `run_log`: durch Zeit, Absturz, Hänger oder illegalen Zug verlorene Partien, Warnungen und Fehler in der
  Ausgabe eines Laufs oder einer Optimierung und deren letzte Zeilen.
- `report`: ein Test als kurzer Text in Markdown, englisch oder deutsch, fertig für ein Ticket.
- `machine_status`: Auslastung, Speicher, freier Platz, was testet oder misst, die aktivsten Programme.
- `tuning_status`: die Optimierungen; mit Namen Fortschritt und bisher beste Werte. Bestätigen kann sie nur
  ein SPRT.
- `tournament_options`: Engines, Bücher und Vorgaben für `start_tournament`.
- `queue`: die Tests der Warteschlangendatei (braucht `--queue`) mit Schlüssel, Stand und geschätzten Zeiten.
- `results`, `preview_sprt`: Zahlen über alle Tests und wie lange ein SPRT dauern würde. `results` mit game
  `go` liefert die Go-Matches: progress, health und opponents. Schach und Go werden nicht vermischt.

Go: `run_status` nennt auch die Tabelle der Engines, und `list_runs` erfasst auch Ordner, in denen nur die
`events.ndjson` von `sigo-match` liegt. Ein Go-Match kommt so in die Warteschlange: vorbereiten
(`start_go_match` oder `start_tournament` mit `prepare_only`) und mit `queue_add` einreihen.

Werkzeuge, die etwas ändern, nur mit `--allow-control`:

- `start_test`, `stop_test`, `resume_test`: SPRT oder Match fester Länge; Anhalten und Fortsetzen geht auch
  für Turniere und Go-Matches im runs-Ordner.
- `start_tuning`, `stop_tuning`: eine SPSA- oder Bayes-Optimierung in `tuning/<Name>` im Testordner
  (braucht `python-chess`). Abgelehnt, solange auf diesem Rechner etwas anderes testet oder misst;
  angehalten werden nur so gestartete Optimierungen.
- `start_tournament`: Jeder gegen jeden, Gauntlet, K.-o.- oder Schweizer Turnier mit drei oder mehr Engines
  aus dem Engine-Ordner, Schach oder Go. `start_go_match`: ein Go-Match zweier Engines mit `sigo-match`.
- `queue_add`, `queue_move`, `queue_hold`, `queue_pause`, `queue_remove` (brauchen auch `--queue`): einen
  vorbereiteten Lauf oder geplanten Test einreihen, einen wartenden verschieben, einen oder den ganzen
  automatischen Start zurückhalten, einen Eintrag aus der Warteschlangendatei nehmen. Kein Laufordner wird
  gelöscht.

Optionen:

- `--root <Ordner>`: der Testordner (Vorgabe: der aktuelle).
- `--config <Datei>`: Einstellungsdatei statt `benchlab.ini` im Testordner.
- `--queue <Datei>`: die Warteschlangendatei des Testordners (wie bei `watch/server.py --queue`), für die
  Werkzeuge der Warteschlange. Ein relativer Name gilt ab dem Testordner.
- `--allow-control`: auch die Werkzeuge anbieten, die etwas starten, anhalten oder ändern. Ohne die Option
  liest die KI nur.
- `--engines <Ordner>`: auch Programme aus diesem Ordner dürfen getestet werden; mehrfach möglich. Ohne
  die Option lassen sich nur Programme aus dem Testordner starten.

Ein so gestartetes Match führt die Programme auf deinem Rechner aus. Erlaube die Steuerung nur einer KI,
der du das Ausführen dieser Programme erlauben würdest.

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

### Wie viele Partien gleichzeitig

    parallel.py --engine PROGRAMM [--max N] [--rounds N] [--loss PROZENT] [--command ARGUMENTE]

Lässt `bench` der Engine einmal laufen, dann zweimal gleichzeitig, bis `--max` (Zahl der Kerne), und
zeigt die Knoten je Sekunde jedes Prozesses und den Verlust gegenüber einem einzelnen. Als
`--concurrency` empfiehlt es die größte Zahl mit höchstens `--loss` Prozent Verlust (10). `--rounds`
(1) wiederholt jede Stufe, `--command` (`bench`) ist das Argument, das die Messung startet,
`--config` nennt eine Einstellungsdatei. Den Rechner dabei ruhig halten. Rückgabewert: 0 gemessen,
2 die Engine nennt kein Tempo.

### Tempo zweier Builds vergleichen

    speed.py --new PROGRAMM --base PROGRAMM [--nodes 1000000] [--runs 8] [--threads 1] [--hash 64]

Beide Programme durchsuchen dieselben vier Stellungen mit fester Knotenzahl, abwechselnd und nie
gleichzeitig. Die Antwort ist der Unterschied in Knoten je Sekunde mit 95-%-Bereich. Es warnt, wenn
andere Programme den Prozessor belegen.

### Suche zweier Builds vergleichen

    depth.py --new PROGRAMM --base PROGRAMM [--depth 10] [--positions DATEI] [--hash 64] [--timeout 600]

`bench/depth.py` lässt beide Programme dieselben Stellungen mit `go depth N` auf einem Thread
durchsuchen, jede Stellung nach `ucinewgame`. Es zeigt je Stellung und insgesamt Knoten, Zeit,
selektive Tiefe und besten Zug beider, dazu das Verhältnis der Knoten neu zu alt und wie viele beste
Züge sich geändert haben. `--positions` nimmt statt der sechs Perft-Stellungen eine EPD- oder
FEN-Datei, `--timeout` sind Sekunden je Stellung, `--config` nennt eine Einstellungsdatei. Weniger
Knoten für dieselbe Tiefe machen eine Engine nicht stärker: das sagt nur ein SPRT. Rückgabewert:
0 verglichen, 2 konnte nicht laufen.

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
| `[project] language` | leer | Seite | `de` oder `en` für alle, die die Sprachauswahl nicht benutzt haben; leer: Sprache des Browsers |
| `[project] notifications` | `yes` | Seite | Meldungen auch als macOS-Mitteilung; `no`: nur auf der Seite |
| `[project] repository_url` | leer | Seite | für Vergleichslinks, `<url>/compare/a...b` wie bei GitHub |
| `[project] ticket_pattern` | `(?<![a-z])[a-z]{2,5}-\d{2,5}` | Seite | Ticketnummern in Titeln, Groß/klein egal |
| `[engine] args` | leer | `sprt.py`, `check.py` | Argumente, mit denen beide Engines starten |
| `[engine] process_pattern` | `(fastchess\|engine-(new\|base))$` | Seite | Programmnamen, die in der CPU-Anzeige als Testpartien zählen |
| `[engine] measure_pattern` | `^\S+ (\S+ )*bench\b` | Seite | Kommandozeile, die „Tempomessung läuft“ bedeutet |
| `[engine] reference_nps` | leer | `sprt.py` | Knoten je Sekunde, für die die Bedenkzeiten gelten; passt sie an diesen Rechner an |
| `[paths] fastchess` | leer | `sprt.py`, `check.py` | fastchess-Programm |
| `[paths] qapla` | leer | `check.py` | Programm qapla-engine-tester |
| `[paths] ordo` | leer | Seite | Ordo-Programm |
| `[paths] evaluation_engine` | leer | Seite | UCI-Engine, die die Stellungen der Eröffnungsbilanz bewertet, zum Beispiel Stockfish |
| `[paths] opening_names` | leer | Seite | benannte Stellungen für die Eröffnungsbilanz: eine TSV-Datei von `lichess-org/chess-openings` oder Zeilen `{"ECO", "Name", "Züge"},` |
| `[paths] openings` | leer | `sprt.py` | EPD-Datei statt `sprt/openings.epd` |
| `[paths] engines` | `engines` | Seite | Ordner mit den Engines, die das Formular „Neues Turnier“ anbietet |
| `[paths] sigo_match` | leer | `gomatch.py`, Seite | das Programm, das Go spielt, sonst `sigo-match` aus dem PATH |
| `[paths] tablebases` | leer | Seite | Ordner mit Syzygy-Tabellen für dieses Formular |
| `[paths] runs` | leer | `sprt.py` | Ordner für Läufe statt `runs/` unter dem aktuellen Ordner |
| `[reference] <Name der Engine>` | keine | Seite | Wertung eines Gegners, für die aktuelle Elo |
| `[bot] account` | leer | Seite | Benutzername des Lichess-Bots |
| `[go] analyze` | leer | Seite | GTP-Engine mit `lz-analyze` für die Gewinnwahrscheinlichkeit beendeter Go-Partien; leer: keine |
| `[go] seconds` | `0.3` | Seite | Bedenkzeit je Zug dafür |
| `[ogs] games` | leer | Seite | Ordner mit den Partien von SiGo auf OGS |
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
| Windows | nur über WSL2, ungetestet: [Windows mit WSL2](INSTALL_de.md#windows-mit-wsl2-ungetestet) |
| `spsa.py needs python-chess` | das Python aus dem `venv` nehmen |

## Abkürzungen

| Kürzel | Bedeutung |
| :-- | :-- |
| CI | Continuous Integration: automatische Prüfungen bei jeder Codeänderung |
| CPU | der Prozessor |
| GPL | GNU General Public License, die Lizenz von BenchLab |
| HTTP | das Protokoll, mit dem Browser Seiten laden |
| INI | ein einfaches Textformat für Einstellungen |
| IP | Internet Protocol; die IP-Adresse benennt einen Rechner im Netz |
| JSON | JavaScript Object Notation, ein Textformat für Daten |
| KI | künstliche Intelligenz |
| LOS | Likelihood of Superiority: Wahrscheinlichkeit, dass eine Fassung die stärkere ist |
| MB | Megabyte |
| MIT | eine kurze, freizügige Softwarelizenz des Massachusetts Institute of Technology |
| nElo | normalisierte Elo, siehe [SPRT erklärt](#sprt-erklärt) |
| PGN | Portable Game Notation, das Dateiformat für Schachpartien |
| TSV | Tab-Separated Values, eine Tabelle als Textdatei |
| UCI | Universal Chess Interface, das Protokoll zwischen Engine und dem Programm, das sie benutzt |
| ZIP | eine gepackte Archivdatei |
