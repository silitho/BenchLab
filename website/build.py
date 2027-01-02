#!/usr/bin/env python3
"""Build the BenchLab website.

usage: python3 website/build.py

Writes the site for GitHub Pages to website/site/ (English at the root, German in de/). The
documentation page comes from help.md and help_de.md, the install page from INSTALL.md and
INSTALL_de.md. Needs the Python package "markdown".
"""
import hashlib, html, re, shutil
from pathlib import Path
import markdown

HERE = Path(__file__).resolve().parent
SRC, ROOT = HERE / 'src', HERE.parent
REPO = 'https://github.com/silitho/BenchLab'
SITE = 'https://silitho.github.io/BenchLab/'
VERSION = re.search(r'^## (\d+\.\d+\.\d+)', (ROOT / 'docs/CHANGELOG.md').read_text(), re.M).group(1)  # entries without a version number are skipped
LANGS = ('de', 'en')
MONTHS = {'de': 'Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split(),
          'en': 'January February March April May June July August September October November December'.split()}
PAGES = {'home': ('BenchLab', 'BenchLab'), 'install': ('BenchLab installieren', 'Install BenchLab'),
         'features': ('BenchLab: Funktionen', 'BenchLab features'), 'news': ('BenchLab: Neuigkeiten', 'BenchLab news'),
         'docs': ('BenchLab-Dokumentation', 'BenchLab documentation'),
         'contribute': ('Bei BenchLab mitmachen', 'Contribute to BenchLab'), 'about': ('Über BenchLab', 'About BenchLab')}
DESC = ('Testwerkzeuge für UCI-Schach-Engines: SPRT-Partien, Parameter-Abstimmung, Tempomessung und eine Zuschauerseite. Kostenlos und quelloffen.',
        'Test tools for UCI chess engines: SPRT matches, parameter tuning, speed measurement and a spectator page. Free and open source.')
# Sections of help.md that the home page links to
HOME_LINKS = {'what': ('Wofür die Tests sind', 'What the tests are for'), 'sprt': ('SPRT-Matches', 'SPRT matches'),
              'tuning': ('Parameter-Abstimmung', 'Parameter tuning'), 'speed': ('Tempomessung', 'Speed measurement')}
CARDS = [(('Nur Python', 'Just Python'), ('Die Standardbibliothek reicht. Nur die Abstimmung braucht zusätzlich python-chess.', 'The standard library is enough. Only tuning also needs python-chess.')),
         (('Jede UCI-Engine', 'Any UCI engine'), ('Du gibst zwei Programme an, mehr nicht. Ein Prüflauf findet Protokoll- und Zeitfehler.', 'You name two programs, that is all. A check run finds protocol and time errors.')),
         (('Alles bleibt bei dir', 'Stays with you'), ('Läuft auf deinem Rechner. Die Seite ist nur im Heimnetz erreichbar, ohne Konto und Cloud.', 'Runs on your computer. The page is only reachable in your home network, without account or cloud.')),
         (('Läuft im Hintergrund', 'Runs in the background'), ('Matches überstehen ein geschlossenes Terminal und lassen sich anhalten und fortsetzen.', 'Matches survive a closed terminal and can be stopped and resumed.')),
         (('Für Skripte und CI', 'For scripts and CI'), ('Ausgabe als JSON, eine GitHub Action und ein MCP-Server für KI-Assistenten.', 'JSON output, a GitHub Action and an MCP server for AI assistants.')),
         (('Frei', 'Free'), ('Kostenlos unter der GPL-3, mit offenem Quellcode.', 'Free of charge under GPL-3, with open source code.'))]
FEATURES = [(('MCP-Server', 'MCP server'), ('KI-Assistenten wie Claude oder Mistral Vibe fragen nach Tests, Ergebnissen, Partien, Fehlern und dem Lichess-Bot und schätzen, wie lange ein Test dauert. Nur wenn du es erlaubst, starten sie auch Tests, Turniere und Optimierungen und verwalten die Warteschlange.', 'AI assistants such as Claude or Mistral Vibe ask about tests, results, games, failures and the Lichess bot and estimate how long a test takes. Only if you allow it do they also start tests, tournaments and optimizations and manage the queue.')),
            (('SPRT-Matches', 'SPRT matches'), ('Alte gegen neue Version mit fastchess, bis ein sequenzieller Test entscheidet. Auch feste Partienzahl, Gauntlet, feste Knoten oder Tiefe, Wiederholung bei langer Bedenkzeit und eine Schätzung der Dauer.', 'Old against new version with fastchess until a sequential test decides. Also a fixed number of games, gauntlets, fixed nodes or depth, a repeat at long time control and an estimate of the duration.')),
            (('Turniere', 'Tournaments'), ('Rundenturnier, Gauntlet, K.-o. oder Schweizer System, mit einem Befehl oder dem Formular auf der Seite: Tabelle, Turnierbaum oder Runden füllen sich, während gespielt wird. Jede Engine kann eigene Zeit, Threads, Hash und ein eigenes Buch bekommen.', 'Round robin, gauntlet, knockout or Swiss system, started with one command or the form on the page: standings, bracket or rounds fill in while the games are played. Every engine can have its own time, threads, hash and book.')),
            (('Go mit SiGo', 'Go with SiGo'), ('Läufe von sigo-match anzeigen: Partien auf dem Go-Brett, SPRT, Turniere, Warteschlange, Dashboards und Abstimmung der SiGo-Engine. Schach und Go bleiben getrennt.', 'Shows the matches of sigo-match: games on a Go board, SPRT, tournaments, queue, dashboards and tuning of the SiGo engine. Chess and Go stay apart.')),
            (('Engine-Prüflauf', 'Engine check'), ('Protokoll, Optionen, Zeitverhalten, Perft gegen bekannte Zahlen und ein Belastungstest mit fehlerhaften Eingaben.', 'Protocol, options, time handling, perft against known counts and a stress test with broken input.')),
            (('Teststellungen', 'Test positions'), ('Führt eine EPD-Sammlung aus und merkt sich die gelösten Stellungen je Version.', 'Runs an EPD suite and keeps the solved positions per version.')),
            (('Zuschauerseite', 'Spectator page'), ('Laufende Partien mit Brettern und Uhren, Warteschlange, Ergebnisse mit Elo und LLR, Rangliste, Archiv und Nachspielen mit einem Diagramm der Zugzeiten. Auf Deutsch oder Englisch.', 'Running games with boards and clocks, queue, results with Elo and LLR, rating list, archive and replay with a chart of the time per move. In English or German.')),
            (('Meldungen', 'Messages'), ('Wenn ein Test endet oder etwas schiefgeht, steht es auf der Seite, auf dem Mac auch als Mitteilung.', 'When a test ends or goes wrong, the page says so, on macOS also as a notification.')),
            (('Eröffnungsbilanz', 'Opening balance'), ('Zeigt über alle gespeicherten Partien, welche Startstellungen fast nur Remis bringen und welche einseitig sind.', 'Shows over all stored games which start positions are almost only drawn and which are one-sided.')),
            (('Dashboards', 'Dashboards'), ('Diagramme zu SPRT, SPSA, Zustand der Engine, Gegnern, Partien und Rangliste.', 'Charts for SPRT, SPSA, engine health, opponents, games and ratings.')),
            (('Live-Bretter', 'Live boards'), ('Laufende Partien mit Uhren, Bewertung, Tiefe und erwarteter Zugfolge, auf jedem Gerät im Heimnetz.', 'Running games with clocks, score, depth and expected line, on any device in your home network.')),
            (('Warteschlange', 'Queue'), ('Geplante, laufende und erledigte Tests auf einen Blick, mit geschätzter Dauer und dem Zeitpunkt, an dem alles fertig ist. Wartende Tests lassen sich umsortieren (von anderen Geräten mit Token), und auf Wunsch startet der nächste von selbst, sobald der Rechner frei ist.', 'Planned, running and finished tests at a glance, with the estimated duration and the time when everything is done. Waiting tests can be reordered (with a token from other devices), and if you like, the next one starts by itself once the computer is free.')),
            (('Abstimmung im Bild', 'Tuning in pictures'), ('Wie sich die Werte bei SPSA bewegen, was die Bayes-Optimierung vermutet, und der fertige SPRT-Befehl zum Nachprüfen.', 'How the values move during SPSA, what Bayesian optimization expects, and the ready-made SPRT command to check them.')),
            (('Aktuelle Elo', 'Current Elo'), ('Zuschauerseite und Dashboard nennen die Elo deiner Engine mit Unsicherheit und Datum, aus dem neuesten Match gegen Engines mit bekannter Wertung.', 'The spectator page and the dashboard name the Elo of your engine with range and date, from the latest match against engines whose rating you know.')),
            (('Versionen', 'Versions'), ('Elo von Version zu Version, der erste schlechte Commit und der erste abweichende Zug.', 'Elo from version to version, the first bad commit and the first differing move.')),
            (('Tempomessung', 'Speed measurement'), ('Hält andere Rechnungen an, misst und stellt sie wieder her. Vergleicht auch zwei Builds.', 'Pauses other computing, measures and restores it. Also compares two builds.')),
            (('Aufbau prüfen', 'Check your setup'), ('Kalibrierlauf, Bewertung gegen UCI_Elo-Stufen, Warnung vor fremder Last und Prüfung der Eröffnungsdatei.', 'Calibration run, rating against UCI_Elo levels, warning about foreign load and a check of the opening file.')),
            (('Chess960', 'Chess960'), ('Matches und Prüflauf auch mit den 960 Startstellungen von Fischer Random.', 'Matches and check runs with the 960 Fischer Random start positions, too.')),
            (('Trainingsstellungen', 'Training positions'), ('Ruhige Stellungen mit Ergebnis, aus gespielten Partien oder aus Selbstspiel.', 'Quiet positions with results, from played games or from self-play.')),
            (('Tests im Browser starten', 'Start tests in the browser'), ('Vorbereitete Läufe in der Warteschlange starten, anhalten, fortsetzen und löschen. Andere Geräte brauchen ein Token, das sie per QR-Code bekommen.', 'Start, pause, resume and delete prepared runs in the queue. Other devices need a token, which they get by scanning a QR code.')),
            (('Dauer vorher schätzen', 'Estimate before you start'), ('Zeigt vor dem Start, wie viele Partien ein SPRT voraussichtlich braucht.', 'Shows before the start how many games an SPRT is likely to need.')),
            (('Bedenkzeit nach Rechnertempo', 'Time control scaled to the computer'), ('Passt die Zeit an die Geschwindigkeit des Rechners an, damit Ergebnisse vergleichbar bleiben.', 'Adapts the time to the speed of the computer, so that results stay comparable.')),
            (('GitHub Action und JSON', 'GitHub Action and JSON'), ('Prüflauf und kurzer SPRT bei jedem Push, Ausgaben als JSON für eigene Skripte.', 'Engine check and a short SPRT on every push, output as JSON for your own scripts.')),
            (('Endspieltabellen und PGN', 'Tablebases and PGN'), ('Partien über Syzygy-Tabellen abbrechen, Eröffnungen aus PGN-Dateien spielen.', 'Adjudicate games with Syzygy tables, play openings from PGN files.'))]
PICTURES = {'Spectator page': 'games', 'SPRT matches': 'results', 'Tournaments': 'tournament', 'Dashboards': 'dashboard', 'Opening balance': 'openings-detail',
            'Live boards': 'live', 'Queue': 'queue', 'Tuning in pictures': 'spsa', 'Go with SiGo': 'go-replay'}
SHOTS = [('results', ('Ergebnisse', 'Results'), ('Beendete Tests mit Urteil und Elo, darunter der Fortschritt.', 'Finished tests with verdict and Elo, with the progress below.')),
         ('queue', ('Warteschlange', 'Queue'), ('Jeder Test als farbiges Stück im Balken, mit Dauer und Ende.', 'Every test as a coloured part of the bar, with duration and end.')),
         ('games', ('Partien', 'Games'), ('Jede Partie nachspielen, mit Bewertung, Tiefe und Zugzeiten.', 'Replay any game, with score, depth and time per move.')),
         ('go', ('Go', 'Go'), ('Die Go-Partien von SiGo live auf dem Brett, Zug für Zug.', 'The Go games of SiGo live on the board, move by move.')),
         ('openings', ('Eröffnungen', 'Openings'), ('Welche Startstellungen fast nur Remis bringen und welche einseitig sind.', 'Which start positions are almost only drawn and which are one-sided.')),
         ('dashboard', ('Dashboard', 'Dashboard'), ('Der Überblick als Diagramme.', 'The overview as charts.')),
         ('tournament', ('Turniere', 'Tournaments'), ('Tabelle und Kreuztabelle füllen sich, während gespielt wird.', 'Standings and crosstable fill in while the games are played.'))]
# Links between the Markdown files become links between the pages
FILES = {'help.md': 'docs', 'help_de.md': 'docs', 'INSTALL.md': 'install', 'INSTALL_de.md': 'install'}


def slug(title):
    return re.sub(r'[^\w\- ]', '', title.lower()).replace(' ', '-')


def doc(name, lang, here):
    """A Markdown file of the repository as HTML with GitHub's heading ids, without its title and language line.
    Returns the HTML and the (id, title) of every "##" heading."""
    text = (ROOT / name).read_text()
    text = text[re.search(r'^## ', text, re.M).start():]
    suffix = '_de' if lang == 'de' else ''
    if here == 'docs':  # the contents list is the side bar
        text = re.sub(r'(?m)^- \[.*\]\(#.*\n(?:  .*\n)*', '', text)
    body = markdown.markdown(text, extensions=['tables', 'fenced_code', 'sane_lists'])
    seen, heads = {}, []

    def head(m):
        level, inner = m[1], m[2]
        title = html.unescape(re.sub(r'<[^>]+>', '', inner))
        i = slug(title)
        seen[i] = seen.get(i, -1) + 1
        i = f'{i}-{seen[i]}' if seen[i] else i
        if level == '2':
            heads.append((i, title))
        return f'<h{level} id="{i}">{inner}</h{level}>'

    body = re.sub(r'<h([2-4])>(.*?)</h\1>', head, body)

    def link(m):
        target, _, anchor = m[1].partition('#')
        if m[1].startswith(('http', '#')):
            return m[0]
        if target in FILES:
            page = FILES[target]
            return f'href="{"" if page == here else page + ".html"}{"#" + anchor if anchor else "" if page != here else "#"}"'
        return f'href="{REPO}/blob/main/{m[1]}"'

    body = re.sub(r'href="([^"]+)"', link, body)
    body = body.replace('<table>', '<div class="scroll"><table>').replace('</table>', '</table></div>').replace('<pre>', '<pre tabindex="0">')
    return body, heads


def day(iso, lang):
    y, m, d = map(int, iso.split('-'))
    return f'{d}{"." if lang == "de" else ""} {MONTHS[lang][m - 1]} {y}'


def news(lang):
    posts = []
    # newest first; the posts of one day are all from 27 December: Chess960 is the latest
    # newest first; "rang" orders the posts of one day, the higher the newer
    def order(f):
        rank = re.search(r'^rang: (\d+)$', f.read_text(), re.M)
        return f.stem[:10], int(rank[1]) if rank else 0

    for f in sorted((SRC / 'news').glob('*.md'), key=order, reverse=True):
        head, body = f.read_text().split('\n\n', 1)
        meta = dict(line.split(': ', 1) for line in head.splitlines())
        posts.append((f.stem, day(f.stem[:10], lang), meta[lang], meta['kurz' if lang == 'de' else 'short'],
                      markdown.markdown(body.split('\n---\n')[LANGS.index(lang)])))
    return posts


def fragments(lang):
    i = LANGS.index(lang)
    manual, heads = doc('help_de.md' if i == 0 else 'help.md', lang, 'docs')
    ids = {title: anchor for anchor, title in heads}
    posts = news(lang)
    return {
        'ver': VERSION,
        'docs': manual,
        'toc': ''.join(f'<a href="#{a}">{html.escape(t)}</a>' for a, t in heads),
        'install': doc('INSTALL_de.md' if i == 0 else 'INSTALL.md', lang, 'install')[0],
        'cards': ''.join(f'<div><div class="mark"></div><h3>{t[i]}</h3><p>{d[i]}</p></div>' for t, d in CARDS),
        # the features with a screenshot come first and large, the others as tiles
        'shown': ''.join(f'<div class="show"><div><h2>{t[i]}</h2><p>{d[i]}</p></div><img src="{{{{img}}}}{PICTURES[t[1]]}-{lang}.webp" width="1650" height="1035" alt="BenchLab: {t[i]}"{" loading=lazy" if n else ""}></div>'
                         for n, (t, d) in enumerate(sorted((f for f in FEATURES if f[0][1] in PICTURES), key=lambda f: list(PICTURES).index(f[0][1])))),
        'others': ''.join(f'<div><h3>{t[i]}</h3><p>{d[i]}</p></div>' for t, d in FEATURES if t[1] not in PICTURES),
        'news3': ''.join(f'<li><time datetime="{s[:10]}">{t}</time><h3><a href="{{{{u:news}}}}#n{s}">{title}</a></h3><p>{short}</p></li>' for s, t, title, short, _ in posts[:3]),
        'news': ''.join(f'<article id="n{s}"><time datetime="{s[:10]}">{t}</time><h2>{title}</h2>{body}</article>' for s, t, title, _, body in posts),
        'gallery': '<div class="gal" id="gal"><div class="tabs">' + ''.join(f'<button type="button" aria-pressed="{str(n == 0).lower()}">{s[1][i]}</button>' for n, s in enumerate(SHOTS))
                   + '</div><div class="reel" id="reel" tabindex="0" role="region" aria-label="Screenshots">'
                   + ''.join(f'<figure><div><img src="{{{{img}}}}{f}-{lang}.webp" width="1650" height="1035" alt="BenchLab: {name[i]}"{" loading=lazy" if n else ""}></div><figcaption>{text[i]}</figcaption></figure>' for n, (f, name, text) in enumerate(SHOTS))
                   + '</div><button class="arr" id="prev" type="button" aria-label="←">‹</button><button class="arr" id="next" type="button" aria-label="→">›</button></div>',
        **{f'a:{k}': ids[v[i]] for k, v in HOME_LINKS.items()},
    }


# Abbreviations in the text link to where the docs explain them: the heading of help.md / help_de.md
TERMS = {'MCP-Server': ('ki-assistenten-mcp', 'ai-assistants-mcp'), 'MCP server': ('ki-assistenten-mcp', 'ai-assistants-mcp'),
         'SPRT': ('sprt-erklärt', 'sprt-explained'), 'LLR': ('sprt-erklärt', 'sprt-explained'), 'Elo': ('sprt-erklärt', 'sprt-explained'),
         'SPSA': ('spsa-erklärt', 'spsa-explained'), 'Gauntlet': ('sprt-matches', 'sprt-matches'), 'UCI_Elo': ('aufbau-und-engines-prüfen', 'checking-the-setup-and-the-engines'),
         'Perft': ('engine-prüflauf', 'engine-check'), 'perft': ('engine-prüflauf', 'engine-check'), 'EPD': ('teststellungen', 'test-positions'),
         'MCP': ('ki-assistenten-mcp', 'ai-assistants-mcp'),
         **dict.fromkeys(('UCI', 'PGN', 'GPL', 'MIT', 'CI', 'AI', 'KI', 'CPU', 'JSON', 'ZIP', 'HTTP', 'IP', 'INI', 'TSV', 'LOS', 'MB', 'nElo'), ('abkürzungen', 'abbreviations'))}
NO_TERMS = {'a', 'button', 'code', 'pre', 'svg', 'nav', 'title'}  # no links inside these; headings are linked too


def link_terms(body, i):
    parts, depth, plain = re.split(r'(<[^>]+>)', body), 0, False  # <p class="plain">: a paragraph without links
    for n, part in enumerate(parts):
        if n % 2:
            tag = re.match(r'</?(\w+)', part)
            plain = part.startswith('<p class="plain"') or plain and part != '</p>'
            if tag and tag[1] in NO_TERMS and not part.endswith('/>'):
                depth += -1 if part.startswith('</') else 1
        elif not depth and not plain:
            parts[n] = re.sub(r'\b(' + '|'.join(TERMS) + r')\b', lambda m: f'<a class="ex" href="docs.html#{TERMS[m[1]][i]}">{m[1]}</a>', part)
    return ''.join(parts)


def nav(page, lang, switch):
    logo = (SRC / 'logo.svg').read_text().replace(' xmlns="http://www.w3.org/2000/svg"', ' aria-hidden="true"').strip()
    items = [('install', 'Installieren', 'Install'), ('news', 'Neuigkeiten', 'News'), ('features', 'Funktionen', 'Features'),
             ('docs', 'Doku', 'Docs'), ('contribute', 'Mitmachen', 'Contribute'), ('about', 'Über', 'About')]
    links = ''.join(f'<a href="{{{{u:{k}}}}}"{" aria-current=page" if k == page else ""}>{(a, b)[LANGS.index(lang)]}</a>' for k, a, b in items)
    return f'<nav><a class="logo" href="{{{{u:home}}}}">{logo}BenchLab</a>{links}{switch}</nav>'


def build():
    out = HERE / 'site'
    shutil.rmtree(out, ignore_errors=True)
    (out / 'de').mkdir(parents=True)
    for f in ('style.css', 'gallery.js', 'favicon.svg', 'apple-touch-icon.png'):
        shutil.copy(SRC / f, out / f)
    shutil.copytree(SRC / 'img', out / 'img')
    (out / '.nojekyll').touch()
    # a changed file gets a new address, so that no browser shows new pages with the old one from its cache
    ver = {f: hashlib.sha256((SRC / f).read_bytes()).hexdigest()[:8] for f in ('style.css', 'gallery.js')}
    fname = lambda p: 'index.html' if p == 'home' else p + '.html'
    for i, lang in enumerate(LANGS):
        frag, up = fragments(lang), '../' if lang == 'de' else ''
        for page, titles in PAGES.items():
            target = fname(page)
            switch = f'<a id="sw" lang="en" href="../{target}">English</a>' if lang == 'de' else f'<a id="sw" lang="de" href="de/{target}">Deutsch</a>'
            body = (SRC / f'{page}.html').read_text() + (SRC / 'footer.html').read_text()
            body = re.sub(r'(?s)\[\[(.*?)\|\|(.*?)\]\]', lambda m: m[1 + i], body)
            body = body.replace('{{nav}}', nav(page, lang, switch))
            body = re.sub(r'\{\{([\w:]+)\}\}', lambda m: frag.get(m[1], m[0]), body)
            body = re.sub(r'\{\{u:(\w+)\}\}', lambda m: fname(m[1]), body).replace('{{img}}', up + 'img/')
            if page != 'docs':
                body = link_terms(body, i)
            url = SITE + ('de/' if lang == 'de' else '') + ('' if page == 'home' else target)
            share = ''.join(f'<meta property="og:{k}" content="{html.escape(v)}">' for k, v in {
                'type': 'website', 'site_name': 'BenchLab', 'title': titles[i], 'description': DESC[i], 'url': url,
                'locale': ('de_DE', 'en_GB')[i], 'image': f'{SITE}img/share-{lang}.png', 'image:width': '1200', 'image:height': '630',
                'image:alt': ('BenchLab: Testwerkzeuge für Schach-Engines', 'BenchLab: test tools for chess engines')[i]}.items())
            script = f'<script src="{up}gallery.js?v={ver["gallery.js"]}"></script>' if page == 'home' else ''
            alt = f'<link rel="alternate" hreflang="{LANGS[1 - i]}" href="{"../" if lang == "de" else "de/"}{target}">'
            (out / up.replace('../', 'de') / target).write_text(
                f'<!DOCTYPE html>\n<html lang="{lang}"><head><meta charset="utf-8"><title>{titles[i]}</title>\n'
                f'<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{html.escape(DESC[i])}">{alt}\n'
                f'{share}<meta name="twitter:card" content="summary_large_image">\n'
                f'<link rel="icon" type="image/svg+xml" href="{up}favicon.svg"><link rel="apple-touch-icon" href="{up}apple-touch-icon.png">'
                f'<link rel="stylesheet" href="{up}style.css?v={ver["style.css"]}"></head><body>\n{body}{script}</body></html>\n')


build()
print('built', VERSION)
