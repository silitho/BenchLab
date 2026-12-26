# Chess BenchLab

Test tools for UCI chess engines: SPRT matches, a live spectator page for the home network,
SPSA parameter tuning and speed measurements on a quiet machine. Python 3 standard library only
(tuning needs `python-chess`). macOS and Linux.

[Deutsch](README_de.md) · [Installation](INSTALL.md) · [Help](help.md)

## Quick start

    python3 sprt/sprt.py start --new build/engine --base old/engine --name change --title "Test of the change"
    python3 sprt/sprt.py status
    python3 watch/server.py --root .        # http://<computer>.local:8765/

| Tool | What it does |
| :-- | :-- |
| `sprt/sprt.py` | Runs a sequential test with fastchess in the background |
| `watch/server.py` | Live boards, results, progress, queue, rating list (the page is in German) |
| `spsa/spsa.py` | Tunes search constants by playing games |
| `bench/quiet.py` | Stops other computing, measures, restores |

Licence: GPL 3, see [LICENSE](LICENSE). Programs used but not included: [THIRD_PARTY.md](THIRD_PARTY.md).
