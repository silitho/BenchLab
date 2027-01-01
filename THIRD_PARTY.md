# Third-party programs

Nothing below is part of the source; the tools call these programs if you install them. The ready-made
packages of a release also contain fastchess, built from its tag named in `.github/workflows/release.yml`,
with its licence in `bin/fastchess-LICENSE.txt`.

| Program | Used by | Licence |
| :-- | :-- | :-- |
| [fastchess](https://github.com/Disservin/fastchess) | `sprt/sprt.py`, `check/check.py` | MIT |
| [qapla-engine-tester](https://github.com/Mangar2/qapla-engine-tester) | `check/check.py`, `watch/losses.py --qapla` (both optional) | GPL 3 |
| [Ordo](https://github.com/michiguel/Ordo) | rating list of the page | GPL 3 |
| [python-chess](https://github.com/niklasf/python-chess) | `spsa/spsa.py`, `spsa/bayes.py`; the random numbers of the Polyglot position key in `sprt/polyglot.py` are taken from it | GPL 3 or later |

The code, the piece drawings (`watch/pieces.py`) and the opening positions (`sprt/*.epd`) come
from the SiCE project (GPL 3) by the same author.
