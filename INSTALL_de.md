# Installation

[English](INSTALL.md)

Die Befehle legen alles nebeneinander in deinen Benutzerordner. Andere Orte gehen auch.

## 1. Voraussetzungen

| | macOS | Debian, Ubuntu |
| :-- | :-- | :-- |
| Compiler, git, make | `xcode-select --install` | `sudo apt install build-essential git` |
| Python 3.9 oder neuer | bei den Command Line Tools dabei, oder python.org / Homebrew | `sudo apt install python3 python3-venv` |

Prüfen mit `python3 --version`. Für die Seite braucht es einen Browser ab Baujahr 2024.
Windows wird nicht unterstützt.

## 2. BenchLab

    cd ~
    git clone https://github.com/silitho/BenchLab.git benchlab

Zu bauen gibt es nichts.

## 3. fastchess (nötig für SPRT-Matches und den Engine-Prüflauf)

    cd ~
    git clone https://github.com/Disservin/fastchess
    make -C fastchess

Das Programm ist `~/fastchess/fastchess`. Mache es auf eine von drei Arten bekannt: in den `PATH`
legen, `--fastchess ~/fastchess/fastchess` angeben oder in `benchlab.ini` eintragen:

    [paths]
    fastchess = ~/fastchess/fastchess

Optional für den Engine-Prüflauf (`check.py`):
[qapla-engine-tester](https://github.com/Mangar2/qapla-engine-tester) (GPL 3). Nimm ein Programm aus
den [Releases](https://github.com/Mangar2/qapla-engine-tester/releases) oder baue es mit CMake, dann
`[paths] qapla`, `--qapla` oder der `PATH`. Unter macOS musst du selbst bauen, und das Projekt
sichert nicht zu, dass es dort läuft.

## 4. Ordo (freiwillig, für die Rangliste)

[Ordo](https://github.com/michiguel/Ordo) (GPL 3) berechnet eine Rangliste aus allen
gespeicherten Partien. Ohne Ordo arbeitet die Seite wie sonst, nur die Rangliste fehlt.

    cd ~
    git clone https://github.com/michiguel/Ordo
    make -C Ordo                 # Linux
    ~/Ordo/ordo --version

Unter macOS schlägt das einfache `make` fehl (`unknown type name 'pthread_spinlock_t'`). Dort:

    make -C Ordo CFLAGS="-DNDEBUG -DMY_SEMAPHORES -DNSPINLOCKS -flto -I myopt -I sysport"

Danach wieder eines davon: `[paths] ordo = ~/Ordo/ordo` in `benchlab.ini`,
`server.py --ordo ~/Ordo/ordo`, eine Kopie im `PATH` (`sudo make -C Ordo install`), oder gleich
nach `<Testordner>/tools/Ordo` klonen, dort findet die Seite es von selbst.

Beide Wege sind mit Ordo 1.2.6 geprüft.

## 5. python-chess (nur für die Abstimmung)

    cd ~/benchlab
    python3 -m venv venv
    venv/bin/pip install chess

Die Abstimmung dann mit `~/benchlab/venv/bin/python` starten.

## 6. Prüfen

    cd ~/benchlab
    python3 -m unittest discover -s tests

`OK` heißt, alles läuft. Tests, die etwas Nichtinstalliertes brauchen (python-chess, Node mit
Playwright), werden übersprungen.

## 7. Testordner einrichten

    mkdir -p ~/enginetests && cd ~/enginetests
    cp ~/benchlab/benchlab.ini.example benchlab.ini

Die Datei anpassen, mindestens `[project] name`. Nicht benötigte Zeilen löschen; siehe
[die Einstellungen](help_de.md#einstellungsdatei-benchlabini).

## 8. Erster Lauf

    python3 ~/benchlab/sprt/sprt.py start --new /pfad/neue-engine --base /pfad/alte-engine --max-games 100
    python3 ~/benchlab/watch/server.py --root . --cache watch-cache.json

`http://localhost:8765/` auf demselben Rechner öffnen, oder `http://<Rechnername>.local:8765/` von
einem anderen Gerät im Heimnetz. macOS fragt eventuell, ob „Python“ nach Geräten in lokalen Netzwerken
suchen oder (bei eingeschalteter Firewall) eingehende Verbindungen annehmen darf. Erlauben, wenn
andere Geräte die Seite erreichen sollen.

Der Server hat keine Anmeldung (`--allow-control` verlangt zum Starten und Anhalten ein Token, über
unverschlüsseltes HTTP). Keine Portfreigabe, kein Tunnel. Mit `--allow-control` gibt der Server
Links aus, die das Token eintragen; `watch/server.py --link` zeigt sie wieder (siehe
[Das Token](help_de.md#das-token)).

Damit er nach dem Schließen des Terminals weiterläuft:

    nohup nice -n 15 python3 ~/benchlab/watch/server.py --root . > watch.log 2>&1 &

`ps ax | grep watch/server.py` zeigt die Prozessnummer, `kill <Nummer>` beendet ihn.

## 9. Dashboards und KI-Assistent (freiwillig)

Die Seite hat auch Diagramme unter `http://localhost:8765/dashboard`; dafür ist nichts zu installieren.
Damit eine KI deine Ergebnisse über das Model Context Protocol lesen kann, siehe
[KI-Assistenten (MCP)](help_de.md#ki-assistenten-mcp).

## Aktualisieren und entfernen

Aktualisieren: `git -C ~/benchlab pull`, dann den Server neu starten. Entfernen: den Ordner
löschen. Dein Testordner bleibt unberührt.
