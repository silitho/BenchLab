"""Perft against known node counts, a stress test with broken input and the symmetry of the static
evaluation, used by check.py."""

import os
import random
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "watch"))
import chessmini  # noqa: E402
from uciproc import Engine, Gone  # noqa: E402

# Positions and node counts of https://www.chessprogramming.org/Perft_Results
PERFT = [
    ("start position", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", {1: 20, 2: 400, 3: 8902, 4: 197281, 5: 4865609}),
    ("Kiwipete", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", {1: 48, 2: 2039, 3: 97862, 4: 4085603}),
    ("position 3", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", {1: 14, 2: 191, 3: 2812, 4: 43238, 5: 674624}),
    ("position 4", "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", {1: 6, 2: 264, 3: 9467, 4: 422333}),
    ("position 5", "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", {1: 44, 2: 1486, 3: 62379, 4: 2103487}),
    ("position 6", "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10", {1: 46, 2: 2079, 3: 89890, 4: 3894594}),
]
# Chess960 positions with castling on the board; counts from python-chess
PERFT960 = [
    ("Chess960 1", "1r1b1kbr/1nppnp1p/1p4p1/4P1q1/p2P4/1NP3P1/PPB1P2B/QR2NK1R w HBhb - 0 12", {1: 27, 2: 918, 3: 23951, 4: 831927}),
    ("Chess960 2", "1nrknqrb/p1p3p1/2b1p3/1p1P1Q1p/4Pp2/P4PP1/1P1P3P/BNRKN1RB b GCgc - 1 12", {1: 29, 2: 1128, 3: 31895, 4: 1201454}),
    ("Chess960 3", "rk2nr1b/ppp1p2b/3p1p1p/5N1P/q2nPQ2/1PPP1N2/P4PP1/RK3RBB b FAfa - 2 13", {1: 36, 2: 1382, 3: 48819, 4: 1763657}),
    ("Chess960 4", "r2nbkrn/3p1ppp/p1p5/1p2pP1P/1P4P1/4P3/P1Pb4/RBQN1KRN w GAga - 1 11", {1: 22, 2: 479, 3: 11438, 4: 259690}),
    ("Chess960 5", "bbrk1nr1/pp2q2p/2PppB2/5pp1/5n1P/P7/2PPPPPN/1BRK1QRN w GCgc - 4 10", {1: 30, 2: 882, 3: 26252, 4: 818900}),
    ("Chess960 6", "bbrkrq2/1p2pn2/2pp1B1n/p4ppp/4P3/1PPP3N/P4PPP/1BRKRQ1N b ECec - 0 9", {1: 23, 2: 702, 3: 17407, 4: 540704}),
]
TOTAL = re.compile(r"^(?:nodes(?: searched)?|total nodes|total)\s*[:=]?\s*(\d+)\b", re.I)


def late_count(engine, lines, wait):
    """Some engines (Stockfish) answer isready before the count is printed: waits for the total."""
    if any(map(TOTAL.match, lines)):
        return lines
    try:
        return lines + engine.until(TOTAL.match, wait)
    except Gone:  # nothing more: the engine does not have the command
        return lines


def perft_count(engine, command, fen, depth, timeout, late=None):
    """Node count the engine reports for 'go perft' or 'perft', or None if it has no such command.
    late: seconds to wait for a count that comes after 'readyok' (default: timeout)."""
    engine.send("position fen " + fen)
    engine.send("%s %d" % (command, depth))
    engine.send("isready")
    lines = engine.until(lambda x: x == "readyok" or x.startswith("bestmove"), timeout)
    if lines[-1].startswith("bestmove"):  # it searched instead of counting
        engine.until(lambda x: x == "readyok", timeout)
        return None
    lines = late_count(engine, lines, late or timeout)
    found = [int(m.group(1)) for m in map(TOTAL.match, lines) if m]
    return found[-1] if found else None


DIVIDE = re.compile(r"^([a-h][1-8][a-h][1-8][qrbn]?)\s*:?\s+(\d+)$", re.I)


def uci(move):
    return chessmini.name(move[0]) + chessmini.name(move[1]) + (move[2].lower() if len(move) > 2 else "")


def count(board, depth):
    """Perft of chessmini, the reference. Slow, so only for small trees."""
    if depth == 0:
        return 1
    moves = [m for m in board.pseudo() if board.legal(m)]
    return len(moves) if depth == 1 else sum(count(board.after(m), depth - 1) for m in moves)


def divide(engine, command, fen, depth, timeout):
    """{move: nodes} as the engine lists them after a perft, {} if it lists none."""
    engine.send("position fen " + fen)
    engine.send("%s %d" % (command, depth))
    engine.send("isready")
    lines = late_count(engine, engine.until(lambda x: x == "readyok", timeout), timeout)
    return {m.group(1).lower(): int(m.group(2)) for m in map(DIVIDE.match, lines) if m}


def narrow(engine, command, fen, depth, timeout=120, chess960=False):
    """One sentence that names the position and the move where the engine's counts go wrong."""
    board, path = chessmini.Board(fen), []
    board.chess960 = board.chess960 or chess960
    while depth > 0:
        theirs = divide(engine, command, board.fen(), depth, timeout)
        if not theirs:
            return "not narrowed down: '%s' lists no counts per move" % command
        ours = {uci(m): m for m in board.pseudo() if board.legal(m)}
        where = "in %s%s" % (board.fen(), " (after %s)" % " ".join(path) if path else "")
        missing, extra = sorted(set(ours) - set(theirs)), sorted(set(theirs) - set(ours))
        if missing or extra:
            return "%s: %s" % (where, "; ".join(
                text % " ".join(moves) for text, moves in (("the engine misses %s", missing),
                                                           ("the engine plays the illegal %s", extra)) if moves))
        for name, move in sorted(ours.items()):
            if theirs[name] != count(board.after(move), depth - 1):
                board, path, depth = board.after(move), path + [name], depth - 1
                break
        else:
            return "%s: the counts per move agree, only the total is wrong" % where
    return "not narrowed down"


def first_wrong_depth(engine, command, fen, counts, depth, timeout):
    for d in range(1, depth):
        if d in counts and perft_count(engine, command, fen, d, timeout) != counts[d]:
            return d
    return depth


def perft(path, args, depth=4, timeout=120, chess960=False, log=None):
    """("passed" | "failed" | "skipped", [notes]). depth is capped by the known counts per position."""
    engine = None
    try:
        engine = Engine(path, args, log=log)
        positions = PERFT960 if chess960 else PERFT
        if chess960:
            if "UCI_Chess960" not in engine.options:
                return "failed", ["the engine has no option UCI_Chess960"]
            engine.send("setoption name UCI_Chess960 value true")
        command = None
        for candidate in ("go perft", "perft"):
            if perft_count(engine, candidate, PERFT[0][1], 2, 30, late=2) is not None:
                command = candidate
                break
        if not command:
            return "skipped", ["the engine has neither 'go perft' nor 'perft'"]
        wrong = []
        for name, fen, counts in positions:
            d = min(depth, max(counts))
            got = perft_count(engine, command, fen, d, timeout)
            if got != counts[d]:
                wrong.append("%s, depth %d: %s nodes, expected %d" % (name, d, got, counts[d]))
                if len(wrong) == 1 and got is not None:  # one example is enough to find the fault
                    small = first_wrong_depth(engine, command, fen, counts, d, timeout)
                    wrong.append(narrow(engine, command, fen, small, timeout, chess960))
        if wrong:
            return "failed", wrong
        return "passed", ["%d positions up to depth %d with '%s'" % (len(positions), depth, command)]
    except Gone as e:
        return "failed", [str(e)]
    except OSError as e:
        return "failed", [str(e)]
    finally:
        if engine:
            engine.close()


BROKEN = [
    "", "   ", "xyzzy", "position", "position fen", "position fen 8/8/8/8 w - - 0 1", "position startpos moves e2e5",
    "position startpos moves a1a1 zz99", "position fen rnbqkbnr/pppppppp/9/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
    "setoption", "setoption name", "setoption name NoSuchOption value 1", "setoption name Hash value -1",
    "setoption name Hash value abc", "setoption name Threads value 0", "go depth -1", "go wtime -5 btime -5",
    "go movestogo 0 wtime 100 btime 100", "stop", "stop", "ponderhit", "isready isready", "uci uci",
    "debug maybe", "register later", "x" * 20000, "\t\u00e4\u00f6\u00fc \u265e",
]
LONG_GAME = "position startpos moves " + " ".join(["g1f3", "g8f6", "f3g1", "f6g8"] * 100)


def random_line(rng):
    words = ["position", "startpos", "moves", "fen", "go", "setoption", "name", "value", "depth", "movetime",
             "e2e4", "0000", "-1", "99999999999999999999", "/", "8", "w", "-"]
    return " ".join(rng.choice(words) for _ in range(rng.randint(1, 8))).replace("infinite", "")


def best_move(engine, board_fen, go, timeout):
    """Sends the position and a go command; the answer must be a legal move."""
    engine.send("position fen " + board_fen)
    engine.send(go)
    line = engine.until(lambda x: x.startswith("bestmove"), timeout)[-1]
    board = chessmini.Board(board_fen)
    words = line.split()
    legal = {chessmini.name(m[0]) + chessmini.name(m[1]) + (m[2] if len(m) > 2 else "")
             for m in board.pseudo() if board.legal(m)}
    if len(words) < 2 or words[1].lower() not in {x.lower() for x in legal}:
        raise Gone("illegal answer '%s' to '%s' in %s" % (line, go, board_fen))


def stress(path, args, search_ms=3000, seed=1, log=None):
    """("passed" | "failed", [notes]): broken input, tiny clocks and the smallest hash must not break the engine."""
    rng = random.Random(seed)
    start, middle = PERFT[0][1], PERFT[1][1]
    engine, step = None, "start"
    try:
        engine = Engine(path, args, log=log)

        step = "broken commands"
        for line in BROKEN + [random_line(rng) for _ in range(200)]:
            engine.send(line)
        engine.settle()  # a broken 'go' may still answer
        engine.send("ucinewgame")
        best_move(engine, start, "go depth 3", 30)

        step = "very short time"
        for go in ("go movetime 1", "go wtime 1 btime 1", "go wtime 20 btime 20 winc 0 binc 0", "go nodes 1", "go depth 1"):
            best_move(engine, middle, go, 30)

        step = "stop right after go infinite"
        for _ in range(20):
            engine.send("position fen " + middle)
            engine.send("go infinite")
            engine.send("stop")
            engine.until(lambda x: x.startswith("bestmove"), 30)

        step = "smallest hash, long search"
        if "Hash" in engine.options:
            engine.send("setoption name Hash value 1")
        engine.ready()
        best_move(engine, middle, "go movetime %d" % search_ms, search_ms / 1000 + 30)

        step = "long game"
        engine.send(LONG_GAME)
        engine.send("go depth 3")
        engine.until(lambda x: x.startswith("bestmove"), 30)
        engine.ready()
        return "passed", ["broken input, short time, stop, 1 MB hash and a 400 move game survived"]
    except (Gone, OSError) as e:
        return "failed", ["%s: %s" % (step, e)]
    finally:
        if engine:
            engine.close()


# Own positions for the evaluation, beside those of PERFT: middle game, endgames, unequal material.
EVAL_EXTRA = [
    "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 0 5",
    "r2q1rk1/pp2bppp/2n1pn2/3p4/3P1B2/2NBPN2/PP3PPP/R2Q1RK1 b - - 0 10",
    "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1",
    "8/5pk1/6p1/8/3B4/6P1/5PK1/2n5 w - - 0 1",
    "6k1/5ppp/8/8/8/8/1q3PPP/R2R2K1 w - - 0 1",
    "8/8/4k3/1p6/1P2R3/4K3/8/5r2 b - - 0 1",
]
OWN_EVAL = re.compile(r"^Eval \(side to move\):\s*([+-]?\d+(?:\.\d+)?)")
STOCKFISH_EVAL = re.compile(r"^Final evaluation:?\s+([+-]?\d+(?:\.\d+)?)\s+\(white side\)")


def mirror(fen):
    """The same position seen from the other side: ranks flipped, colours and side to move swapped."""
    board, side, castle, ep, *rest = fen.split()
    castle = "".join(sorted(castle.swapcase(), key=lambda c: (c.islower(), "KQABCDEFGH".find(c.upper())))) or "-"
    if ep != "-":
        ep = ep[0] + str(9 - int(ep[1]))
    return " ".join(["/".join(reversed(board.split("/"))).swapcase(), "b" if side == "w" else "w", castle, ep, *rest])


def static_eval(engine, fen, timeout):
    """The static evaluation for the side to move, or None if 'eval' shows none."""
    engine.send("position fen " + fen)
    engine.send("eval")
    engine.send("isready")
    value = None
    for line in engine.until(lambda x: x == "readyok", timeout):
        own, other = OWN_EVAL.match(line), STOCKFISH_EVAL.match(line)
        if own:
            value = float(own.group(1))
        elif other:
            value = float(other.group(1)) * (1 if fen.split()[1] == "w" else -1)
    return value


def symmetry(path, args, timeout=30, log=None):
    """("passed" | "failed" | "skipped", [notes]): a position and its mirror image must be worth the same."""
    engine, answered = None, False
    try:
        engine = Engine(path, args, log=log)
        compared, wrong = 0, []
        for fen in [f for _, f, _ in PERFT] + EVAL_EXTRA:
            other = mirror(fen)
            a, b = static_eval(engine, fen, timeout), static_eval(engine, other, timeout)
            answered = answered or a is not None or b is not None
            if a is None or b is None:  # no eval at all, or none in check
                continue
            compared += 1
            if a != b:
                wrong.append("%g in %s, %g in %s" % (a, fen, b, other))
        if wrong:
            return "failed", ["%d of %d positions differ from their mirror image" % (len(wrong), compared)] + wrong[:5]
        if not compared:
            return "skipped", ["the engine shows no static evaluation with 'eval'"]
        return "passed", ["%d positions are worth the same mirrored" % compared]
    except (Gone, OSError) as e:
        # an engine that never showed an evaluation does not have the command
        return ("failed" if answered else "skipped"), [str(e)]
    finally:
        if engine:
            engine.close()


# AddressSanitizer, LeakSanitizer, ThreadSanitizer, MemorySanitizer and UndefinedBehaviorSanitizer
SANITIZER = re.compile(r"(ERROR|WARNING): (HWAddress|Address|Leak|Thread|Memory)Sanitizer\b"
                       r"|SUMMARY: UndefinedBehaviorSanitizer|\S:\d+:\d+: runtime error: ")


def sanitizer(folder):
    """("passed" | "failed", [notes]): reports in everything the tools and BenchLab kept of the engine."""
    found = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if SANITIZER.search(line) and not line.startswith("> "):
                    report = "%s: %s" % (name, line.strip().removeprefix("< ")[:300])
                    if report not in found:
                        found.append(report)
    if found:
        return "failed", found[:10] + (["%d more" % (len(found) - 10)] if len(found) > 10 else [])
    return "passed", ["none in the engine's output"]
