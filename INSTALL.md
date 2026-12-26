# Installation · Installation (deutsch unten)

1. Python 3.9 or newer.
2. [fastchess](https://github.com/Disservin/fastchess):

       git clone https://github.com/Disservin/fastchess && make -C fastchess

   Put it on your `PATH`, pass `--fastchess`, or name it in `benchlab.ini` (`[paths] fastchess`).
3. `git clone` this repository.
4. Copy `benchlab.ini.example` to your test folder as `benchlab.ini` and adjust it (optional).
5. For tuning only: `python3 -m venv venv && venv/bin/pip install chess`
6. For the rating list only (optional): [Ordo](https://github.com/michiguel/Ordo).
7. Check: `python3 -m unittest discover -s tests`

The spectator page answers private networks only. Do not forward its port and do not tunnel it.

---

# Deutsch

1. Python 3.9 oder neuer.
2. [fastchess](https://github.com/Disservin/fastchess) bauen (Befehl oben) und in den `PATH` legen,
   mit `--fastchess` angeben oder in `benchlab.ini` unter `[paths] fastchess` eintragen.
3. Dieses Repository klonen.
4. `benchlab.ini.example` als `benchlab.ini` in den Testordner kopieren und anpassen (freiwillig).
5. Nur für die Abstimmung: `python3 -m venv venv && venv/bin/pip install chess`
6. Nur für die Rangliste (freiwillig): [Ordo](https://github.com/michiguel/Ordo).
7. Prüfen: `python3 -m unittest discover -s tests`

Die Zuschauerseite antwortet nur privaten Netzen. Keine Portfreigabe, kein Tunnel.
