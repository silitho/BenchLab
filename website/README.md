# Website

The source of <https://silitho.github.io/BenchLab/>. `.github/workflows/pages.yml` builds and
publishes it when a change to this folder, `help*.md`, `INSTALL*.md` or the changelog reaches
`main`.

Try it locally (needs the Python package `markdown`):

    python3 website/build.py
    python3 website/check_links.py

The result is in `website/site/`, English at the root and German in `de/`.

- **Text:** `src/*.html`, `[[Deutsch||English]]` holds both languages. Feature texts are in `build.py`.
- **Documentation and install page:** from `help*.md` and `INSTALL*.md`.
- **News:** add `src/news/YYYY-MM-DD.md` (a second post on a day: `YYYY-MM-DD-topic.md`).
- **Version:** the newest heading of `docs/CHANGELOG.md`.
- **Abbreviations:** `TERMS` in `build.py` links SPRT, SPSA, Elo and others to the heading of `help.md` / `help_de.md` that explains them; `check_links.py` notices a renamed heading.
- **Screenshots:** `src/img/`, our own captures with made-up example data. All pictures are 1650x1035, taken without the page header. `openings-detail-*.webp` is the opening balance in a narrow window for the Features page, `live-*.webp` and `go-*.webp` show two running games of the "Now" tab (chess and Go), `go-replay-*.webp` the replay of a Go game, `spsa-*.webp` the SPSA tab of the dashboard, `tournament-*.webp` standings and crosstable of the tournament page.
