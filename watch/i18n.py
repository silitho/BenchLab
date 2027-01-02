"""German and English for the texts the server makes. German is the source; a text is a `Msg`, a
string that reads German and remembers its template, so that it can be given out in English too.
Titles, names and notes written by people stay as they are."""

LANGUAGES = ("de", "en")


class Msg(str):
    def __new__(cls, template, *args):
        self = str.__new__(cls, template % args if args else template)
        self.template, self.args = template, args
        return self

    def english(self):
        text = EN[self.template]
        return text % tuple(translate(a, "en") for a in self.args) if self.args else text


class Both(Msg):
    """A text already made in both languages, as kept in a file."""

    def __new__(cls, german, english):
        self = str.__new__(cls, german)
        self.other = english
        return self

    def english(self):
        return self.other


class Dec(str):
    """A number with a decimal point in English and a decimal comma in German."""

    def __new__(cls, form, value):
        self = str.__new__(cls, (form % value).replace(".", ","))
        self.plain = form % value
        return self


def translate(value, lang):
    """A copy of JSON-like data in the language; German data is returned as it is."""
    if lang != "en":
        return value
    if isinstance(value, Msg):
        return value.english()
    if isinstance(value, Dec):
        return value.plain
    if isinstance(value, dict):
        return {translate(k, lang): translate(v, lang) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [translate(v, lang) for v in value]
    return value


EN = {
    'Siege': 'Wins',
    'Niederlagen': 'Losses',
    'Elo (95 %)': 'Elo (95 %)',
    '%s ± %s': '%s ± %s',
    '%s (Grenzen %s und %s)': '%s (bounds %s and %s)',
    'Partiepaare': 'Game pairs',
    'Neue Version': 'New version',
    'Alte Version': 'Old version',
    # the log (ME-888)
    'Test angenommen': 'Test accepted',
    'Test abgelehnt': 'Test rejected',
    'Meldung': 'Message',
    'Neue BenchLab-Version': 'New BenchLab version',
    'Gerät gekoppelt': 'Device paired',
    'Test gestartet': 'Test started',
    'Turnier angelegt': 'Tournament added',
    'Test angehalten': 'Test stopped',
    'Test zurückgesetzt': 'Test reset',
    'Test gelöscht': 'Test deleted',
    'Test verschoben': 'Test moved',
    'Test angelegt': 'Test created',
    'Test beendet': 'Test finished',
    'Test abgebrochen': 'Test aborted',
    '%d %s.': '%d %s.',
    'Automatischer Start aus': 'Automatic start off',
    'Automatischer Start ein': 'Automatic start on',
    'Automatischer Start: Fehler': 'Automatic start: error',
    'Abstimmung gestartet': 'Tuning started',
    'Abstimmung beendet': 'Tuning finished',
    'Problem in Partien': 'Problem in games',
    'nach oben': 'up',
    'nach unten': 'down',
    'ganz nach oben': 'to the top',
    'ganz nach unten': 'to the bottom',
    'Testrechner': 'Test computer',
    # messages and opening balance
    'läuft nicht mehr, ohne eine gespielte Partie (Absturz oder angehalten).': 'is no longer running and has not played a game (crash or stopped).',
    ' %d %s%s.': ' %d %s%s.',
    'Partie': 'game',
    'Partien': 'games',
    ', %s ± %s Elo': ', %s ± %s Elo',
    '%s%s': '%s%s',
    'ist beendet: angenommen.': 'has ended: accepted.',
    'ist beendet: abgelehnt.': 'has ended: rejected.',
    'ist beendet: alle Partien gespielt.': 'has ended: all games played.',
    'läuft nicht mehr, ohne Ergebnis (abgestürzt oder angehalten).': 'is no longer running, without a result (crashed or stopped).',
    '„%s“ %s': '"%s" %s',
    'Die Parameter-Abstimmung (%s) läuft nicht mehr.': 'The parameter tuning (%s) is no longer running.',
    'ist beendet: alle %d Iterationen gerechnet.': 'has ended: all %d iterations done.',
    'läuft nicht mehr, nach %d von %d Iterationen (abgestürzt oder angehalten).': 'is no longer running, after %d of %d iterations (crashed or stopped).',
    'Abstürze': 'crashes',
    'Hänger': 'hangs',
    'illegale Züge': 'illegal moves',
    'Zeitüberschreitungen': 'time forfeits',
    'Achtung, „%s“ meldet %s.': 'Attention, "%s" reports %s.',
    'Endspiel': 'Endgame',
    'Offene Stellung (e4 e5)': 'Open position (e4 e5)',
    'Sizilianischer Aufbau': 'Sicilian structure',
    'e4-Aufbau': 'e4 structure',
    'Damenbauern-Aufbau (d4 d5)': "Queen's pawn structure (d4 d5)",
    'd4-Aufbau': 'd4 structure',
    'Englischer Aufbau': 'English structure',
    'Flankenaufbau': 'Flank structure',
    'ähnlich %s': 'like %s',
    # how games ended
    "Matt": "Mate",
    "Stellungswiederholung": "Repetition",
    "50-Züge-Regel": "Fifty-move rule",
    "zu wenig Material": "Insufficient material",
    "Patt": "Stalemate",
    "Zeit abgelaufen": "Time forfeit",
    "vorzeitig gewertet": "Adjudicated",
    "Absturz oder Hänger": "Crash or hang",
    "illegaler Zug": "Illegal move",
    "unbekannt": "Unknown",
    # striking games
    "Weiß": "White",
    "Schwarz": "Black",
    "Niederlage": "Loss",
    "Remis": "Draw",
    "%s sah sich klar im Vorteil (%s) und gewann nicht": "%s saw a clear advantage (%s) and did not win",
    "Bewertung von %s springt von %s auf %s": "Score of %s jumps from %s to %s",
    "ab %d": "%d and more",
    # conditions of a test
    "Neu": "New",
    "Vergleich": "Base",
    "%s (Programm %s)": "%s (program %s)",
    "Bench-Knoten": "Bench nodes",
    "neu %s, Vergleich %s": "new %s, base %s",
    "Gegner": "Opponents",
    "Bestätigung bei langer Bedenkzeit": "Confirmation at the long time control",
    "Bestätigt den Lauf": "Confirms the run",
    "Feste Grenze": "Fixed limit",
    "%d Knoten je Zug (sagt nichts über das Tempo)": "%d nodes per move (says nothing about speed)",
    "Tiefe %d je Zug (sagt nichts über das Tempo)": "depth %d per move (says nothing about speed)",
    "Tablebases": "Tablebases",
    "Partien werden nach Syzygy gewertet": "games are ended by Syzygy tables",
    "Bedenkzeit": "Time control",
    "Eröffnungen": "Openings",
    "keine Datei (Buch der Engines)": "no file (the engines' books)",
    "Gleichzeitige Partien": "Games at the same time",
    "Vorzeitige Wertung": "Adjudication",
    "Remis und Aufgabe durch fastchess": "draw and resign by fastchess",
    "%s s je Zug": "%s s per move",
    "%s: %s, %s: %s": "%s: %s, %s: %s",
    "Aufgabe nach %d Zügen jenseits von %s Bauern": "resignation after %d moves beyond %s pawns",
    "keine Aufgabe": "no resignation",
    "Remis ab Zug %d nach %d Zügen innerhalb von %s Bauern": "draw from move %d after %d moves within %s pawns",
    "kein Remis": "no draw",
    "%s; %s": "%s; %s",
    "aus": "off",
    "SPRT": "SPRT",
    "[%g, %g] normalisierte Elo, alpha %g, beta %g": "[%g, %g] normalized Elo, alpha %g, beta %g",
    # pace and estimates
    "Endzeiten der letzten Partien": "end times of the latest games",
    "von dieser Seite beobachtet": "observed by this page",
    "seit dem Start von fastchess": "since fastchess started",
    "Start bis letzte Partie": "start to latest game",
    "Zug %s nicht lesbar": "Move %s cannot be read",
    "Partienzahl, Bedenkzeit oder gleichzeitige Partien nicht bekannt":
        "number of games, time control or games at the same time unknown",
    "kein früherer Lauf mit gemessenem Tempo": "no earlier run with a measured speed",
    "%d Partien, %s s + %s s, %d gleichzeitig; %s s je Partie gemessen in „%s“ (%s s + %s s)":
        "%d games, %s s + %s s, %d at the same time; %s s per game measured in \"%s\" (%s s + %s s)",
    "%d Partien, %s s + %s s, %d gleichzeitig; %s s je Partie hochgerechnet aus „%s“ (%s s + %s s)":
        "%d games, %s s + %s s, %d at the same time; %s s per game scaled from \"%s\" (%s s + %s s)",
    # queue
    "Automatisch aus dem Testordner erkannt.": "Found in the test folder.",
    "seit dem Start": "since the start",
    "noch kein Go-Lauf mit gemessenen Zugzeiten": "no Go match with measured move times yet",
    "Partienzahl nicht bekannt": "number of games not known",
    "%d Partien, %d gleichzeitig; %s s je Partie, gemessen in „%s“": "%d games, %d at once; %s s per game, measured in \"%s\"",
    "%d Partien, %d gleichzeitig; höchstens, was die Bedenkzeit erlaubt": "%d games, %d at once; at most what the time control allows",
    "gemessenes Tempo: %s Partien je Minute (%s)": "measured speed: %s games per minute (%s)",
    "tatsächlich, aus dem Testordner": "actual, from the test folder",
    "Dauer nicht erkennbar (unterbrochen oder ohne Zeitstempel)":
        "duration unknown (interrupted or without time stamps)",
    "von Hand als erledigt eingetragen": "entered as done by hand",
    "ein späterer Test läuft schon; hier liegt kein Testordner vor":
        "a later test is already running; there is no test folder for this one",
    "Dauer nicht festgelegt, von Hand angesetzt": "duration not fixed, set by hand",
    "Bayes-Optimierung %s": "Bayesian optimization %s",
    "Parameter-Abstimmung (SPSA) %s": "Parameter tuning (SPSA) %s",
    "Iteration %d von %d.": "Iteration %d of %d.",
    "%s gegen %d Gegner": "%s against %d opponents",
    "%s · %s": "%s · %s",
    "bisheriges Tempo der Abstimmung": "speed of the tuning so far",
    "%s; %s": "%s; %s",
    # computer
    "Testpartien (Engines und Matchprogramm)": "Test games (engines and match runner)",
    "Lichess-Bot": "Lichess bot",
    "Bots (Lichess, OGS)": "Bots (Lichess, OGS)",
    "Zuschauerseite": "Spectator page",
    "Alles andere": "Everything else",
    # scores of the bot
    "ohne Uhr": "no clock",
    "%s s + %s s": "%s s + %s s",
    "Schnellschach": "Rapid",
    "Klassisch": "Classical",
    "über 100 schwächer": "over 100 weaker",
    "etwa gleich (± 100)": "about equal (± 100)",
    "über 100 stärker": "over 100 stronger",
    "schlechter (unter −0,5)": "worse (below −0.5)",
    "ausgeglichen": "level",
    "besser (über +0,5)": "better (above +0.5)",
    "ohne Buchzug": "no book move",
    "1 bis 6 Züge": "1 to 6 moves",
    "7 und mehr Züge": "7 moves and more",
    # losses of the bot
    "unter 10 s": "under 10 s",
    "10 bis 30 s": "10 to 30 s",
    "30 bis 60 s": "30 to 60 s",
    "über 60 s": "over 60 s",
    "Eröffnung": "Opening",
    "Mittelspiel": "Middlegame",
}
