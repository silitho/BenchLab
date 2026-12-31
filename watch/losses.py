"""When and where the Lichess bot loses and lets won games slip, from the games it saved (ME-823, ME-832).

    python3 watch/losses.py games.pgn --account NAME [--epd positions.epd]
    python3 watch/losses.py games.pgn --account NAME --analyse ENGINE [--movetime 500]

The turning point of a lost game is the first own move from which on the bot's own score stays at or
below -LOST pawns. The position to look at is the one before the own move before that: there the score
was still better. This is where the score fell, not proof that this move was the mistake.
A game the bot did not win although its own score reached +WON pawns is a thrown advantage; the move
looked at is its last one with such a score.

With --analyse the lost games are computed again by an engine, from the last move back to the first
and without clearing its hash table in between, so that it already knows how the game ended when it
reaches the earlier positions (ME-903; with --qapla qapla-engine-tester does this). The figures are kept in games.pgn.analysis.json; a later call only adds the games
that are missing, and the page shows them beside the turning moves (ME-838)."""

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile

import analysis
import chessmini
import evals
import sources
from i18n import Msg

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import benchlab_config  # noqa: E402
import load as machine_load  # noqa: E402
import uciproc  # noqa: E402

LOST = 1.5  # pawns, from the bot's view
WON = 1.5  # an own score from here on counts as a won position
EVAL = re.compile(r"\[%eval (#?)(-?[\d.]+)")
ENDGAME = 6  # knights, bishops, rooks and queens of both sides
OPENING = 15  # last move number that still counts as the opening
CLOCKS = ((10, Msg("unter 10 s")), (30, Msg("10 bis 30 s")), (60, Msg("30 bis 60 s")), (None, Msg("über 60 s")))
PHASES = (Msg("Eröffnung"), Msg("Mittelspiel"), Msg("Endspiel"))


def bucket(clock):
    return next(i for i, (limit, _) in enumerate(CLOCKS) if limit is None or clock < limit)


def phase(fen):
    placement, move = fen.split()[0], int(fen.split()[5])
    if sum(c in "nbrqNBRQ" for c in placement) <= ENDGAME:
        return 2
    return 0 if move <= OPENING else 1


def own_value(ply, white):
    """The bot's score after its search for this move, in pawns from its view, or None."""
    if "mate" in ply:
        value = 100.0 if ply["mate"] > 0 else -100.0
    elif "score" in ply:
        value = ply["score"]
    else:
        return None
    return value if white else -value


def colour(tags, account):
    for name, white in (("White", True), ("Black", False)):
        if tags.get(name, "").lower() == account:
            return white
    return None


def turning(plies, white):
    """(index of the own move to look at, early): the move before the score stayed lost. early says
    that it was already lost at the first move with a score. None if the score never showed it."""
    scored = [(i, own_value(p, white)) for i, p in enumerate(plies) if i and own_value(p, white) is not None]
    first = len(scored)
    while first and scored[first - 1][1] <= -LOST:
        first -= 1
    if first == len(scored):
        return None
    return scored[max(first - 1, 0)][0], first == 0


def reached(game, white):
    """Whether the bot's own score was ever +WON or more; cheap, without replaying the game."""
    side = game["tags"].get("FEN", "x w").split()[1] == "w"
    for _, comments, variations in sources.movetext(game["text"]):
        if side == white:
            for c in variations + comments:
                m = EVAL.search(c)
                if m:
                    value = float(m.group(2)) if white else -float(m.group(2))
                    if value > 0 if m.group(1) else value >= WON:
                        return True
        side = not side
    return False


def held(plies, white):
    """(index of the last own move with a score of +WON or more, it was the last scored move), or None."""
    scored = [(i, own_value(p, white)) for i, p in enumerate(plies) if i and own_value(p, white) is not None]
    for k in range(len(scored) - 1, -1, -1):
        if scored[k][1] >= WON:
            return scored[k][0], k == len(scored) - 1
    return None


def at_move(row, plies, i, white):
    """Adds move i and the position before it to a row; returns the phase."""
    before, ply = plies[i - 1]["fen"], plies[i]
    stage = phase(before)
    value = own_value(ply, white)
    row.update(ply=i, move=int(before.split()[5]), san=ply["san"], fen=before, phase=PHASES[stage],
               eval=None if abs(value) == 100 else value, clock=ply.get("clock"))
    return stage


def timed(clocks, every):
    total, moves = sum(clocks), sum(every)
    return [[CLOCKS[i][1], k, round(100 * k / total) if total else None,
             round(100 * every[i] / moves) if moves else None] for i, k in enumerate(clocks)]


def clocks_of_all(games, account):
    """How many of the bot's moves were made with how much time left, over all its games."""
    counts = [0] * len(CLOCKS)
    for game in games:
        white = colour(game["tags"], account)
        if white is None:
            continue
        side = game["tags"].get("FEN", "x w").split()[1] == "w"
        for _, comments, _ in sources.movetext(game["text"]):
            if side == white:
                for c in comments:
                    m = sources.CLOCK_TAG.search(c)
                    if m:
                        counts[bucket(sources.seconds(m.group(1)))] += 1
            side = not side
    return counts


BEST = re.compile(r"\(([a-h][1-8][a-h][1-8][qrbn]?)")
BATCH = 10  # games per call of qapla; what is done is saved after each
HASH = 128  # MB per engine; the later positions of a game must survive until the earlier ones


def analysis_file(pgn):
    return pgn + ".analysis.json"


def game_key(game):
    tags = game["tags"]
    moves = " ".join(san for san, _, _ in sources.movetext(game["text"]))
    text = "|".join([tags.get("GameId", ""), tags.get("White", ""), tags.get("Black", ""), tags.get("Date", ""),
                     tags.get("FEN", ""), moves])
    return hashlib.sha1(text.encode()).hexdigest()[:16]


def load_analysis(path):
    """{game key: figures} of an earlier analysis; empty without one or if it cannot be read."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def searched(comments):
    """(score in pawns for the side to move, best move as UCI or None) of a comment of the analysis."""
    for comment in comments:
        m = analysis.EVAL.match(comment)
        if m:
            value = 100.0 if m.group(2) else float(m.group(3))
            best = BEST.search(comment)
            return -value if m.group(1) == "-" else value, best.group(1) if best else None
    return None, None


def tipping(values, own):
    """(index of the own move after which the position stayed lost, early), or None. values[i] is the
    score before half move i from the bot's view or None, own[i] says whether the bot made it."""
    scored = [i for i, v in enumerate(values) if v is not None]
    first = len(scored)
    while first and values[scored[first - 1]] <= -LOST:
        first -= 1
    if first == len(scored):
        return None
    before = [i for i in range(scored[first]) if own[i] and values[i] is not None]
    if before:
        return before[-1], False
    later = [i for i in scored[first:] if own[i]]
    return (later[0], True) if later else None


def figures(game, scores, moves, account):
    """What the analysis says about one lost game. scores[i] is the computed score before half move i
    for the side to move or None, moves[i] the engine's move there as UCI or None."""
    white = colour(game["tags"], account)
    plies = sources.replay(game)["plies"]
    values, own = [], []
    best = list(moves[:len(plies) - 1])
    side = game["tags"].get("FEN", "x w").split()[1] == "w"
    for value in scores[:len(plies) - 1]:
        own.append(side == white)
        values.append(None if value is None else value if side == white else -value)
        side = not side
    found = tipping(values, own)
    if not found:
        return {"ply": None}
    i, early = found
    after = next((v for v in values[i + 1:] if v is not None), None)
    board = chessmini.Board(plies[i]["fen"])
    try:
        better = board.san(board.from_uci(best[i])) if best[i] else None
    except (ValueError, IndexError):
        better = None
    shown = lambda v: None if v is None or abs(v) == 100 else v
    return {"ply": i + 1, "early": early, "eval": shown(values[i]), "after": shown(after), "best": better}


def plain_pgn(game, key):
    """The game without comments and variations, marked with its key."""
    tags = dict(game["tags"], BenchLabKey=key)
    head = ["White", "Black", "Result", "FEN", "Variant", "BenchLabKey"]
    lines = ['[%s "%s"]' % (name, tags[name].replace('"', "'")) for name in head if name in tags]
    if "FEN" in tags:
        lines.append('[SetUp "1"]')
    fields = tags.get("FEN", "x w - - 0 1").split()
    number, white = int(fields[5]) if len(fields) > 5 else 1, fields[1] == "w"
    text = []
    for i, (san, _, _) in enumerate(sources.movetext(game["text"])):
        if white:
            text.append("%d. %s" % (number, san))
        else:
            text.append("%d... %s" % (number, san) if not i else san)
            number += 1
        white = not white
    return "\n".join(lines) + "\n\n" + " ".join(text + [tags["Result"]]) + "\n\n"


def uci_game(game):
    """(start board, the moves as UCI up to the first that cannot be read)."""
    start = chessmini.Board(game["tags"].get("FEN", chessmini.START))
    board, moves = start, []
    for san, _, _ in sources.movetext(game["text"]):
        try:
            move = board.from_san(san)
        except (ValueError, IndexError):
            break
        moves.append(chessmini.name(move[0]) + chessmini.name(move[1]) + move[2])
        board = board.after(move)
    return start, moves


def backwards(game, engine, args, movetime):
    """(scores, best moves) of every position of a game, computed from the last one to the first by
    one engine that keeps its hash table. None for a Chess960 game the engine cannot play."""
    start, moves = uci_game(game)
    scores, best = [None] * len(moves), [None] * len(moves)
    base = "position fen " + start.fen() if "FEN" in game["tags"] else "position startpos"
    process = uciproc.Engine(engine, args)
    try:
        if start.chess960 and "UCI_Chess960" not in process.options:
            return None
        wanted = {"Threads": 1, "Hash": HASH, "OwnBook": "false"}
        if start.chess960:
            wanted["UCI_Chess960"] = "true"
        for name, value in wanted.items():
            if name in process.options:
                process.send("setoption name %s value %s" % (name, value))
        process.send("ucinewgame")
        process.ready(60)
        for i in range(len(moves) - 1, -1, -1):
            process.send(base + (" moves " + " ".join(moves[:i]) if i else ""))
            process.send("go movetime %d" % movetime)
            for line in process.until(lambda x: x.startswith("bestmove"), movetime / 1000 + process.timeout):
                found = evals.score(line, False) if line.startswith("info ") else None
                if found:
                    scores[i] = found["cp"] / 100 if "cp" in found else 100.0 if found["mate"] > 0 else -100.0
            words = line.split()
            if len(words) > 1 and words[1] not in ("(none)", "0000"):
                best[i] = words[1]
    finally:
        process.close()
    return scores, best


def missing(games, account, done):
    """[(key, game)] of the lost games without figures yet."""
    todo = []
    for game in games:
        white = colour(game["tags"], account)
        if white is None or game["tags"].get("Result") != ("0-1" if white else "1-0"):
            continue
        key = game_key(game)
        if key not in done:
            todo.append((key, game))
    return todo


def save(path, done):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(done, f)
    os.replace(path + ".tmp", path)


def analyse(games, account, engine, path, movetime=500, concurrency=1, args=(), say=print):
    """Computes the lost games that `path` does not have yet; returns how many were added."""
    account = account.lower()
    done = load_analysis(path)
    todo = missing(games, account, done)
    say("%d lost games to analyse" % len(todo))
    added, finished, failed = 0, 0, None
    with concurrent.futures.ThreadPoolExecutor(concurrency) as pool:
        running = {pool.submit(backwards, game, os.path.abspath(engine), list(args), movetime): (key, game)
                   for key, game in todo}
        for job in concurrent.futures.as_completed(running):
            if job.cancelled():
                continue
            key, game = running[job]
            try:
                found = job.result()
            except (uciproc.Gone, OSError) as e:
                failed = failed or e
                for other in running:
                    other.cancel()
                continue
            finished += 1
            if found is None:
                say("Chess960 game left out: the engine has no option UCI_Chess960")
            else:
                done[key] = dict(figures(game, *found, account), movetime=movetime)
                added += 1
                save(path, done)
            if finished % BATCH == 0 or finished == len(todo):
                say("%d of %d done" % (finished, len(todo)))
    if failed:
        raise OSError("the engine failed: %s" % failed)
    return added


def analyse_with_qapla(games, account, engine, path, qapla, movetime=500, concurrency=1, args=(), say=print):
    """The same with qapla-engine-tester --analysis."""
    account = account.lower()
    done = load_analysis(path)
    todo = missing(games, account, done)
    say("%d lost games to analyse" % len(todo))
    added = 0
    for start in range(0, len(todo), BATCH):
        batch = dict(todo[start:start + BATCH])
        with tempfile.TemporaryDirectory() as folder:
            source, target = os.path.join(folder, "lost.pgn"), os.path.join(folder, "analysed.pgn")
            with open(source, "w", encoding="utf-8") as f:
                f.write("".join(plain_pgn(game, key) for key, game in batch.items()))
            command = [qapla, "--concurrency=%d" % concurrency, "--logging", "path=" + folder,
                       "--analysis", "pgn=" + source, "--engine", "cmd=" + os.path.abspath(engine), "name=analysis",
                       "proto=uci", "tc=movetime(ms):%d" % movetime]
            if args:
                command.append("args=" + shlex.join(args))
            command += ["--pgnoutput", "file=" + target, "append=false", "pv=true"]
            p = subprocess.run(command, cwd=folder, stdin=subprocess.DEVNULL, capture_output=True,
                               text=True, errors="replace")
            result = sources.PgnFile(target)
            result.update()
        if p.returncode != 0 or not result.games:
            raise OSError("qapla-engine-tester ended with exit code %d: %s"
                          % (p.returncode, (p.stdout + p.stderr).strip()[-1000:]))
        for analysed in result.games:
            key = analysed["tags"].get("BenchLabKey")
            if key in batch:
                found = [searched(comments) for _, comments, _ in sources.movetext(analysed["text"])]
                done[key] = dict(figures(batch[key], [v for v, _ in found], [m for _, m in found], account),
                                 movetime=movetime)
                added += 1
        save(path, done)
        say("%d of %d done" % (min(start + BATCH, len(todo)), len(todo)))
    return added


def report(games, account, deep=None):
    """The figures of the lost games of `account`, or None without finished games of it. `deep` is
    the result of analyse()."""
    account = account.lower()
    total, lost, rows, openings = 0, 0, [], {}
    results = [0, 0, 0]  # won, drawn, lost
    phases, clocks, sudden, early = [0] * len(PHASES), [0] * len(CLOCKS), 0, 0
    had, thrown, slipped, kept = [0, 0, 0], [], {}, 0  # games that reached +WON by result; rows; by opening
    stages, thrown_clocks = [0] * len(PHASES), [0] * len(CLOCKS)
    for n, game in enumerate(games):
        tags = game["tags"]
        white = colour(tags, account)
        result = tags.get("Result")
        if white is None or result not in ("1-0", "0-1", "1/2-1/2"):
            continue
        total += 1
        outcome = 1 if result == "1/2-1/2" else 0 if result == ("1-0" if white else "0-1") else 2
        results[outcome] += 1
        family = tags.get("Opening", "?").split(":")[0]
        opening = openings.setdefault(family, [0, 0, 0])
        opening[outcome] += 1
        ahead = reached(game, white)
        if ahead:
            had[outcome] += 1
            slip = slipped.setdefault(family, [0, 0])
            slip[0] += 1
            slip[1] += outcome > 0
        if not outcome or outcome == 1 and not ahead:
            continue
        row = {"n": n, "opponent": tags.get("White" if not white else "Black", "?"), "date": tags.get("Date", ""),
               "tc": tags.get("TimeControl", ""), "opening": tags.get("Opening", ""),
               "termination": tags.get("Termination", "")}
        plies = sources.replay(game)["plies"]
        found = held(plies, white) if ahead else None
        if found:
            i, still = found
            slide = dict(row, result=Msg("Remis") if outcome == 1 else Msg("Niederlage"), still=still)
            stages[at_move(slide, plies, i, white)] += 1
            kept += still
            if slide["clock"] is not None:
                thrown_clocks[bucket(slide["clock"])] += 1
            thrown.append(slide)
        if outcome != 2:
            continue
        lost += 1
        rows.append(row)
        entry = (deep or {}).get(game_key(game))
        if entry:
            i = entry.get("ply")
            if i and i < len(plies):
                row["deep"] = dict(entry, move=int(plies[i - 1]["fen"].split()[5]), san=plies[i]["san"],
                                   fen=plies[i - 1]["fen"], white=plies[i - 1]["fen"].split()[1] == "w")
            else:
                row["deep"] = {"ply": None}
        found = turning(plies, white)
        if not found:
            sudden += 1
            continue
        i, was_early = found
        early += was_early
        phases[at_move(row, plies, i, white)] += 1
        row["early"] = was_early
        if row["clock"] is not None:
            clocks[bucket(row["clock"])] += 1
    if not total:
        return None
    every = clocks_of_all(games, account)
    analysed = [row for row in rows if "deep" in row]
    agree = sum(1 for row in analysed if row["deep"]["ply"] and row["deep"]["ply"] == row.get("ply"))
    return {"analysed": len(analysed), "agree": agree, "games": total, "wins": results[0], "draws": results[1], "losses": lost, "turned": sum(phases),
            "sudden": sudden, "early": early, "lost_from": LOST,
            "phases": [[PHASES[i], k] for i, k in enumerate(phases)],
            "clocks": timed(clocks, every),
            "openings": [[name, sum(o), o[2], round(100 * (o[0] + o[1] / 2) / sum(o)), o[0], o[1]]
                         for name, o in sorted(openings.items(), key=lambda x: (
                             -x[1][2], (x[1][0] + x[1][1] / 2) / sum(x[1]), x[0])) if o[2]][:12],
            "rows": rows[::-1],
            "thrown": {"won_from": WON, "reached": sum(had), "won": had[0], "drawn": had[1], "lost": had[2],
                       "still": kept, "phases": [[PHASES[i], k] for i, k in enumerate(stages)],
                       "clocks": timed(thrown_clocks, every),
                       "openings": [[name, g, k] for name, (g, k) in
                                    sorted(slipped.items(), key=lambda x: (-x[1][1], -x[1][0], x[0])) if k][:12],
                       "rows": thrown[::-1]}}


def epd(data):
    """The positions to look at as EPD; sm is the move the bot played, not a solution."""
    out = []
    for row in data["rows"] if data else []:
        if "fen" not in row:
            continue
        fields = row["fen"].split()
        clean = row["opponent"].replace('"', "").replace(";", "")
        out.append('%s sm %s; hmvc %s; fmvn %s; id "%s %s %d";\n'
                   % (" ".join(fields[:4]), row["san"], fields[4], fields[5], clean, row["date"], row["n"] + 1))
    return "".join(out)


def main():
    p = argparse.ArgumentParser(description="When and where the Lichess bot loses or lets a won game slip.")
    p.add_argument("pgn", help="the games saved by lichess-bot")
    p.add_argument("--account", required=True, help="name of the bot")
    p.add_argument("--epd", help="write the positions of the turning points to this file")
    p.add_argument("--analyse", metavar="ENGINE", help="compute the lost games again with this UCI engine")
    p.add_argument("--movetime", type=int, default=500, help="milliseconds per position (default 500)")
    p.add_argument("--concurrency", type=int, default=1, help="games analysed at the same time (default 1)")
    p.add_argument("--qapla", help="let this qapla-engine-tester do the analysis instead of BenchLab")
    p.add_argument("--config", help="default: benchlab.ini in the current folder")
    a = p.parse_args()
    source = sources.PgnFile(a.pgn)
    source.update()
    if a.analyse:
        config = benchlab_config.load(a.config, os.getcwd())
        if a.qapla and not os.access(a.qapla, os.X_OK):
            print("ERROR: qapla-engine-tester not found (%s)" % a.qapla, file=sys.stderr)
            return 2
        if not os.access(a.analyse, os.X_OK) or a.movetime < 1 or a.concurrency < 1:
            print("ERROR: --analyse needs a program, --movetime and --concurrency at least 1", file=sys.stderr)
            return 2
        total, used = machine_load.sample(2)
        if total >= machine_load.LIMIT:
            print("WARNING: other programs use %d %% of a core (%s); the analysis disturbs a running test"
                  % (total, machine_load.describe(used)))
        try:
            common = dict(movetime=a.movetime, concurrency=a.concurrency, args=config.engine_args())
            if a.qapla:
                analyse_with_qapla(source.games, a.account, a.analyse, analysis_file(a.pgn),
                                   os.path.abspath(a.qapla), **common)
            else:
                analyse(source.games, a.account, a.analyse, analysis_file(a.pgn), **common)
        except OSError as e:
            print("ERROR: %s" % e, file=sys.stderr)
            return 2
    data = report(source.games, a.account, load_analysis(analysis_file(a.pgn)))
    if not data:
        print("No finished games of %s in %s." % (a.account, a.pgn), file=sys.stderr)
        return 2
    print("%(games)d games, %(losses)d lost; turning point found in %(turned)d (%(early)d already at the "
          "first score), %(sudden)d without warning in the score" % data)
    slid = data["thrown"]
    print("Own score reached +%s in %d games: %d won, %d drawn, %d lost" %
          (slid["won_from"], slid["reached"], slid["won"], slid["drawn"], slid["lost"]))
    for title, rows in (("Phase", data["phases"]), ("Time left at the turning point", data["clocks"]),
                        ("Openings (games, lost, score %, won, drawn)", data["openings"]),
                        ("Advantage gone: phase", slid["phases"]), ("Advantage gone: time left", slid["clocks"]),
                        ("Advantage gone: openings (with the advantage, not won)", slid["openings"])):
        print("\n" + title)
        for row in rows:
            print("  " + "  ".join(str(x.english() if isinstance(x, Msg) else x) for x in row))
    if data["analysed"]:
        print("\nAnalysed again: %(analysed)d lost games; in %(agree)d the same turning move as the bot's "
              "own score" % data)
        for row in data["rows"]:
            deep = row.get("deep")
            if deep and deep["ply"]:
                print("  %s  %s  %d%s %s%s" % (row["date"], row["opponent"], deep["move"],
                      "." if deep["white"] else "...", deep["san"],
                      "  better: " + deep["best"] if deep["best"] and deep["best"] != deep["san"] else ""))
    if a.epd:
        with open(a.epd, "w", encoding="utf-8") as f:
            f.write(epd(data))
        print("\nPositions written to " + a.epd)
    return 0


if __name__ == "__main__":
    sys.exit(main())
