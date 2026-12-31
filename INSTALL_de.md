# Installation

[English](INSTALL.md)

Die Befehle legen alles nebeneinander in deinen Benutzerordner. Andere Orte gehen auch.

## Fertiges Paket

Der kurze Weg: laden, entpacken, starten. Jedes [Release](https://github.com/silitho/BenchLab/releases/latest)
hat ein ZIP mit BenchLab und fastchess für macOS (`macos-arm64` für Apple-Chips, `macos-x86_64` für
Intel) und Linux (`linux-x86_64`, `linux-arm64`). Vorhanden sein muss nur Python 3.9 oder neuer
(siehe [Voraussetzungen](#1-voraussetzungen); Compiler und git braucht es nicht).

Linux:

    unzip BenchLab-*-linux-*.zip
    ./BenchLab-*-linux-*/start.sh

macOS: mit Doppelklick entpacken. Das Paket ist nicht bei Apple signiert, deshalb sperrt macOS
Heruntergeladenes. Wenn du ihm vertraust, nimm die Markierung einmal im Terminal weg und öffne dann
`start.command` mit Doppelklick:

    xattr -dr com.apple.quarantine ~/Downloads/BenchLab-*-macos-*

Das Startskript legt den Testordner `~/enginetests` an (ein anderer: `start.sh /pfad/zum/ordner`),
öffnet die Seite im Browser und zeigt den Befehl, der einen Test startet. Optionen der Seite lassen
sich anhängen, zum Beispiel `--port 8766` oder `--allow-control`.

Zum Aktualisieren das neue Paket entpacken und den alten Ordner löschen, sobald kein Test daraus mehr
läuft oder wartet. Der Testordner bleibt. Die Abstimmung braucht weiterhin
[python-chess](#5-python-chess-nur-für-die-abstimmung).

Die Schritte unten sind der andere Weg, aus dem Quelltext.

## 1. Voraussetzungen

| | macOS | Debian, Ubuntu |
| :-- | :-- | :-- |
| Compiler, git, make | `xcode-select --install` | `sudo apt install build-essential git` |
| Python 3.9 oder neuer | bei den Command Line Tools dabei, oder python.org / Homebrew | `sudo apt install python3 python3-venv` |

Prüfen mit `python3 --version`. Für die Seite braucht es einen Browser ab Baujahr 2024.
Windows wird nicht direkt unterstützt; zu WSL2 siehe
[Windows mit WSL2](INSTALL_de.md#windows-mit-wsl2-ungetestet) (ungetestet).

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

## Windows mit WSL2 (ungetestet)

> **Ungetestet.** BenchLab wurde unter Windows noch nicht ausprobiert. Die Schritte ergeben sich daraus,
> wie BenchLab unter Linux läuft, und aus Microsofts Dokumentation zu WSL (Windows-Subsystem für
> Linux). Rückmeldungen, was geht und was nicht, sind willkommen.

Nötig ist Windows 11 oder Windows 10 ab Version 2004 (Build 19041).

### WSL installieren

In PowerShell, geöffnet mit „Als Administrator ausführen“:

    wsl --install

Den Rechner neu starten, dann „Ubuntu“ im Startmenü öffnen und Benutzernamen und Passwort wählen.
`wsl -l -v` in PowerShell sollte Ubuntu mit Version 2 zeigen. Siehe
[Microsofts Anleitung](https://learn.microsoft.com/de-de/windows/wsl/install).

### BenchLab installieren

Im Ubuntu-Fenster den Schritten 1 bis 8 oben folgen, mit der Spalte „Debian, Ubuntu“. Vorher
`sudo apt update` ausführen. BenchLab, die Engines und den Testordner im Linux-Benutzerordner halten,
nicht unter `/mnt/c`, dort ist der Dateizugriff viel langsamer. Die Engines müssen Linux-Programme sein:
in Ubuntu bauen, eine Windows-`.exe` behandelt diese Anleitung nicht.

### Die Seite

In einem Browser unter Windows `http://localhost:8765/` öffnen.

### Einen Lauf am Laufen halten

WSL kann Ubuntu beenden, wenn das letzte Fenster geschlossen wird, auch trotz `nohup`. Lass ein
Ubuntu-Fenster offen, solange ein Lauf oder der Server arbeitet. Oder trage das in die Datei
`.wslconfig` in deinem Windows-Benutzerordner ein (`C:\Users\<Name>\.wslconfig`) und führe einmal
`wsl --shutdown` aus, während nichts läuft:

    [general]
    instanceIdleTimeout=-1

    [wsl2]
    vmIdleTimeout=-1

`vmIdleTimeout` gibt es nur unter Windows 11. Stelle Windows außerdem so ein, dass es während eines
Laufs nicht in den Energiesparmodus geht.

WSL bekommt in der Voreinstellung alle Prozessoren und die Hälfte des Speichers
([Einstellungen](https://learn.microsoft.com/de-de/windows/wsl/wsl-config)). Es ist eine virtuelle
Maschine: Tempomessungen können stärker schwanken als unter Linux selbst, und andere Windows-Programme
nehmen den Engines Zeit weg.

### Andere Geräte im Heimnetz

Dafür braucht es Windows 11 22H2 oder neuer. In `.wslconfig` eintragen (unter die vorhandene Zeile
`[wsl2]`, falls es sie gibt) und `wsl --shutdown` ausführen:

    [wsl2]
    networkingMode=mirrored

Dann in PowerShell als Administrator den Port freigeben. `192.168.1.0/24` durch den Adressbereich
deines Heimnetzes ersetzen und dieses Netz in Windows auf „Privat“ stellen:

    New-NetFirewallHyperVRule -Name BenchLab -DisplayName BenchLab -Direction Inbound -VMCreatorId '{40E0AC32-46A5-438A-A0B2-2B479E8F2E90}' -Protocol TCP -LocalPorts 8765 -Profiles Private -RemoteAddresses 192.168.1.0/24

Auf dem anderen Gerät `http://<IP-Adresse des Windows-Rechners>:8765/` öffnen (`ipconfig` zeigt die
Adresse). `Remove-NetFirewallHyperVRule -Name BenchLab` nimmt die Freigabe wieder weg.

Nimm dafür nicht `netsh interface portproxy`: Der Server sähe dann Windows als Absender jeder Anfrage,
und seine Prüfung, dass nur private Netze eine Antwort bekommen, griffe nicht mehr.

## Aktualisieren und entfernen

Aktualisieren: `git -C ~/benchlab pull`, dann den Server neu starten. Entfernen: den Ordner
löschen. Dein Testordner bleibt unberührt.
