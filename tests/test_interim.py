"""ME-1087: after a restart only games added since are read (PAGE-13, PAGE-14)."""

import json
import os
import shutil
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "watch"))
import interim  # noqa: E402
import openings  # noqa: E402
import sources  # noqa: E402
from i18n import Msg, translate  # noqa: E402

MOVES = "1. e4 {+0.30/12 0.100s} e5 {+0.20/11 0.200s, nps=1000000} 2. Nf3 {%s} Nc6 {+3.10/12 0.200s, White mates} "


def game(n, result="1-0", comment="+0.40/14 0.100s"):
    white, black = ("new", "base") if n % 2 == 0 else ("base", "new")
    return ('[Event "t"]\n[White "%s"]\n[Black "%s"]\n[Result "%s"]\n[Round "%d"]\n'
            '[GameStartTime "2027-01-01T10:00:00 +0100"]\n[GameEndTime "2027-01-01T10:01:00 +0100"]\n\n%s%s\n\n'
            % (white, black, result, n // 2 + 1, MOVES % comment, result))


class Kept(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.folder = os.path.join(self.root, "sprt", "one")
        os.makedirs(self.folder)
        with open(os.path.join(self.folder, "run.json"), "w") as f:
            json.dump({"new": "a", "base": "b"}, f)
        self.pgn = os.path.join(self.folder, "games.pgn")
        self.cache = os.path.join(self.root, "data", "archive.json")
        os.makedirs(os.path.dirname(self.cache))

    def write(self, games, mode="a"):
        with open(self.pgn, mode) as f:
            f.write("".join(games))

    def read(self, cache=None):
        """(summary, run) as a server that has just started reads the match."""
        matches = sources.Matches(self.root, cache or self.cache)
        run = matches.make(self.folder)
        run.update()
        data = run.summary(None)
        data.pop("pace")
        return data, run

    def fresh(self):
        """The same without anything kept."""
        elsewhere = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, elsewhere)
        return self.read(os.path.join(elsewhere, "archive.json"))

    def test_a_restart_gives_the_same_figures_and_moves(self):
        self.write([game(n, ("1-0", "0-1", "1/2-1/2")[n % 3]) for n in range(12)])
        first, run = self.read()
        again, restored = self.read()
        self.assertIsInstance(restored.pgn.games[0], sources.Game)
        self.assertEqual(again, first)
        self.assertEqual(translate(again, "en"), translate(first, "en"))  # texts stay translatable
        self.assertEqual([g["text"] for g in restored.pgn.games], [g["text"] for g in run.pgn.games])

    def test_only_games_added_since_are_read(self):
        self.write([game(n) for n in range(6)])
        self.read()
        half = game(8)
        self.write([game(6, "0-1"), game(7), half[:len(half) // 2]])
        data, run = self.read()
        self.assertEqual([type(g).__name__ for g in run.pgn.games], ["Game"] * 6 + ["dict"] * 2)
        self.write([half[len(half) // 2:]])
        data, run = self.read()
        self.assertEqual(data["played"], 9)
        self.assertEqual(data, self.fresh()[0])

    def test_a_file_written_anew_is_read_from_the_start(self):
        self.write([game(n) for n in range(6)])
        self.read()
        self.write([game(n, "0-1") for n in range(8)], "w")
        data, run = self.read()
        self.assertEqual(data, self.fresh()[0])
        self.assertNotIn("Game", [type(g).__name__ for g in run.pgn.games])

    def test_another_format_or_a_damaged_file_is_ignored(self):
        self.write([game(n) for n in range(6)])
        first, _ = self.read()
        store = interim.Store(os.path.join(self.root, "data", "games"))
        with open(store.path(self.pgn)) as f:
            kept = json.load(f)
        for damaged in (dict(kept, format=interim.FORMAT + 1), dict(kept, tally={"~d": []}), None):
            with open(store.path(self.pgn), "w") as f:
                f.write("{" if damaged is None else json.dumps(damaged))
            self.assertEqual(self.read()[0], first)

    def test_texts_in_two_languages_and_tuples_survive(self):
        value = {("a", "b"): [1, Msg("Matt")], 3: float("inf")}
        back = interim.unpack(json.loads(json.dumps(interim.pack(value))))
        self.assertEqual(back, value)
        self.assertEqual(translate(back[("a", "b")][1], "en"), translate(Msg("Matt"), "en"))


class Names(unittest.TestCase):
    def test_names_of_positions_are_not_searched_again(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        self.addCleanup(openings.use, None)
        listed = os.path.join(root, "names.tsv")
        with open(listed, "w") as f:
            f.write("B00\tKing's Pawn\t1. e4\n")
        kept = os.path.join(root, "data", "openings.json")
        fens = ["rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b", "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w",
                "4k3/8/8/8/8/8/4P3/4K3 w"]
        openings.use(listed)
        openings.keep_in(kept)
        first = [openings.label(f) for f in fens]
        openings.save()
        openings.use(listed)
        openings.keep_in(kept)
        ones, openings._ones = openings._ones, None  # a search would fail now
        self.addCleanup(setattr, openings, "_ones", ones)
        again = [openings.label(f) for f in fens]
        self.assertEqual(again, first)
        self.assertEqual([translate(n, "en") for n in again], [translate(n, "en") for n in first])
        with open(listed, "a") as f:  # another list: the kept names do not count
            f.write("C20\tOpen Game\t1. e4 e5\n")
        openings._ones = ones
        openings.use(listed)
        openings.keep_in(kept)
        self.assertEqual(openings.label(fens[1]), "Open Game")


if __name__ == "__main__":
    unittest.main()
