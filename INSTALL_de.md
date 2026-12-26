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

## 2. Chess BenchLab

    cd ~
    git clone <Adresse des Chess-BenchLab-Repositorys> chess-benchlab

Das Repository ist zurzeit privat, git fragt deshalb nach der Anmeldung. Zu bauen gibt es nichts.

## 3. fastchess (nötig für SPRT-Matches)

    cd ~
    git clone https://github.com/Disservin/fastchess
    make -C fastchess

Das Programm ist `~/fastchess/fastchess`. Mache es auf eine von drei Arten bekannt: in den `PATH`
legen, `--fastchess ~/fastchess/fastchess` angeben oder in `benchlab.ini` eintragen:

    [paths]
    fastchess = ~/fastchess/fastchess

## 4. Ordo (freiwillig, für die Rangliste)

[Ordo](https://github.com/michiguel/Ordo) (GPL 3) berechnet eine Rangliste aus allen
gespeicherten Partien. Ohne Ordo arbeitet die Seite wie sonst, nur die Rangliste fehlt.

    cd ~
    git clone https://github.com/michiguel/Ordo
    make -C Ordo
    ~/Ordo/ordo --version

Danach wieder eines davon: `[paths] ordo = ~/Ordo/ordo` in `benchlab.ini`,
`server.py --ordo ~/Ordo/ordo`, eine Kopie im `PATH` (`sudo make -C Ordo install`), oder gleich
nach `<Testordner>/tools/Ordo` klonen, dort findet die Seite es von selbst.

Der Bau ist unter Linux geprüft (Ordo 1.2.6), unter macOS nicht. Schlägt er dort fehl:
`make -C Ordo clean && make -C Ordo CC=clang`.

## 5. python-chess (nur für die Abstimmung)

    cd ~/chess-benchlab
    python3 -m venv venv
    venv/bin/pip install chess

Die Abstimmung dann mit `~/chess-benchlab/venv/bin/python` starten.

## 6. Prüfen

    cd ~/chess-benchlab
    python3 -m unittest discover -s tests

`OK` heißt, alles läuft. Tests, die etwas Nichtinstalliertes brauchen (python-chess, Node mit
Playwright), werden übersprungen.

## 7. Testordner einrichten

    mkdir -p ~/enginetests && cd ~/enginetests
    cp ~/chess-benchlab/benchlab.ini.example benchlab.ini

Die Datei anpassen, mindestens `[project] name`. Nicht benötigte Zeilen löschen; siehe
[die Einstellungen](help_de.md#einstellungsdatei-benchlabini).

## 8. Erster Lauf

    python3 ~/chess-benchlab/sprt/sprt.py start --new /pfad/neue-engine --base /pfad/alte-engine --max-games 100
    python3 ~/chess-benchlab/watch/server.py --root . --cache watch-cache.json

`http://localhost:8765/` auf demselben Rechner öffnen, oder `http://<Rechnername>.local:8765/` von
einem anderen Gerät im Heimnetz. macOS fragt eventuell, ob Python eingehende Verbindungen annehmen darf.

Der Server hat keine Anmeldung. Keine Portfreigabe, kein Tunnel.

Damit er nach dem Schließen des Terminals weiterläuft:

    nohup nice -n 15 python3 ~/chess-benchlab/watch/server.py --root . > watch.log 2>&1 &

`ps ax | grep watch/server.py` zeigt die Prozessnummer, `kill <Nummer>` beendet ihn.

## Aktualisieren und entfernen

Aktualisieren: `git -C ~/chess-benchlab pull`, dann den Server neu starten. Entfernen: den Ordner
löschen. Dein Testordner bleibt unberührt.
