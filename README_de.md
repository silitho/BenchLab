# Chess BenchLab

Testwerkzeuge für UCI-Schachengines: SPRT-Matches, eine Zuschauerseite für das Heimnetz,
Parameter-Abstimmung (SPSA) und Tempomessungen auf einem ruhigen Rechner. Nur die
Python-Standardbibliothek (die Abstimmung braucht `python-chess`). macOS und Linux.

[English](README.md) · [Installation](INSTALL.md) · [Hilfe](help.md)

## Schnellstart

    python3 sprt/sprt.py start --new build/engine --base alt/engine --name aenderung --title "Test der Änderung"
    python3 sprt/sprt.py status
    python3 watch/server.py --root .        # http://<Rechnername>.local:8765/

| Werkzeug | Aufgabe |
| :-- | :-- |
| `sprt/sprt.py` | Lässt mit fastchess einen sequenziellen Test im Hintergrund laufen |
| `watch/server.py` | Live-Bretter, Ergebnisse, Fortschritt, Warteschlange, Rangliste |
| `spsa/spsa.py` | Stimmt Suchkonstanten durch Partien ab |
| `bench/quiet.py` | Hält andere Rechenlast an, misst, stellt wieder her |

Lizenz: GPL 3, siehe [LICENSE](LICENSE). Genutzte, nicht enthaltene Programme: [THIRD_PARTY.md](THIRD_PARTY.md).
