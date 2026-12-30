"""Acceptance tests of the losses of the Lichess bot (SPEC WATCH-22, WATCH-36)."""

import json
import os
import sys
import unittest

from test_benchlab import ROOT, Folder, Watch, put

sys.path.insert(0, os.path.join(ROOT, "watch"))
import losses  # noqa: E402
import sources  # noqa: E402

MOVES = ("e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "d3", "d6")


def game(white, black, result, scores, clock="0:03:00", side=0):
    """A game as lichess-bot saves it; `scores` are White's view after the moves of the bot (`side`)."""
    text, own = [], iter(scores)
    for i, san in enumerate(MOVES):
        text.append("%s { [%%clk %s] }" % (san, clock))
        if i % 2 == side:
            score = next(own, None)
            if score is not None:
                text.append("( %s { [%%eval %s,20] } )" % (san, score))
    return ('[White "%s"]\n[Black "%s"]\n[Result "%s"]\n[Opening "Italian Game: Giuoco Piano"]\n'
            '[TimeControl "180+2"]\n\n%s %s\n\n' % (white, black, result, " ".join(text), result))


class Losses(Folder):
    def games(self, *texts):
        source = sources.PgnFile(put(self.dir, "lichess/games.pgn", "".join(texts)))
        source.update()
        return source.games

    def test_watch22_turning_move_is_the_last_one_before_the_score_stayed_lost(self):
        data = losses.report(self.games(game("Bot", "A", "0-1", [0.2, -0.3, -2.0, -5.0])), "bot")
        row = data["rows"][0]
        self.assertEqual((data["losses"], data["turned"], row["move"], row["san"]), (1, 1, 2, "Nf3"))
        self.assertEqual(data["openings"], [["Italian Game", 1, 1, 0, 0, 0]])

    def test_watch22_scores_count_from_the_side_of_the_bot(self):
        data = losses.report(self.games(game("A", "Bot", "1-0", [0.0, 0.4, 2.0, 5.0], side=1)), "Bot")
        self.assertEqual(data["rows"][0]["san"], "Nc6")

    def test_watch22_a_recovered_score_does_not_count_as_turned(self):
        data = losses.report(self.games(game("Bot", "A", "0-1", [-2.0, 0.0, 0.0, 0.0])), "bot")
        self.assertEqual((data["turned"], data["sudden"]), (0, 1))

    def test_watch22_only_losses_and_their_time_left(self):
        data = losses.report(self.games(game("Bot", "A", "1-0", [3, 3, 3, 3]), game("Bot", "A", "1/2-1/2", [0, 0]),
                                        game("Bot", "A", "0-1", [0, -3, -3, -3], clock="0:00:05")), "bot")
        self.assertEqual((data["games"], data["losses"]), (3, 1))
        self.assertEqual([row[1] for row in data["clocks"]], [1, 0, 0, 0])

    def test_watch22_epd_has_the_position_before_the_turning_move(self):
        data = losses.report(self.games(game("Bot", "A", "0-1", [0.2, -0.3, -2.0, -5.0])), "bot")
        line = losses.epd(data)
        self.assertTrue(line.startswith("rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq"), line)
        self.assertIn("sm Nf3;", line)

    def test_watch36_a_draw_from_a_won_position_is_a_thrown_advantage(self):
        data = losses.report(self.games(game("Bot", "A", "1/2-1/2", [0.2, 2.5, 0.1, 0.0])), "bot")
        slid = data["thrown"]
        self.assertEqual((slid["reached"], slid["won"], slid["drawn"], slid["lost"]), (1, 0, 1, 0))
        row = slid["rows"][0]
        self.assertEqual((row["san"], row["move"], row["still"]), ("Nf3", 2, False))
        self.assertEqual((data["draws"], data["losses"]), (1, 0))

    def test_watch36_wins_only_count_for_comparison(self):
        data = losses.report(self.games(game("Bot", "A", "1-0", [0.0, 2.0, 3.0, 5.0]),
                                        game("A", "Bot", "1-0", [0.0, -2.0, 0.0, 4.0], side=1),
                                        game("Bot", "A", "1-0", [0.0, 0.5, 1.0, 1.4])), "bot")
        slid = data["thrown"]
        self.assertEqual((data["wins"], slid["reached"], slid["won"], slid["lost"]), (2, 2, 1, 1))
        self.assertEqual([row["san"] for row in slid["rows"]], ["Nc6"])
        self.assertEqual(slid["openings"], [["Italian Game", 2, 1]])

    def test_watch36_an_advantage_seen_to_the_end_is_marked(self):
        data = losses.report(self.games(game("Bot", "A", "1/2-1/2", [0.0, 2.0, 2.0, 2.0])), "bot")
        self.assertEqual((data["thrown"]["still"], data["thrown"]["rows"][0]["san"]), (1, "d3"))

    def test_watch22_nothing_without_games_of_the_bot(self):
        self.assertIsNone(losses.report(self.games(game("A", "B", "1-0", [0])), "bot"))


class Page(Folder):
    serve = Watch.serve

    def test_watch22_page_serves_figures_and_positions(self):
        put(self.dir, "benchlab.ini", "[bot]\naccount = Bot\n")
        put(self.dir, "lichess/games.pgn", game("Bot", "A", "0-1", [0.2, -0.3, -2.0, -5.0]))
        get = self.serve()
        self.assertEqual(json.loads(get("/api/losses?lang=en"))["phases"][0], ["Opening", 1])
        self.assertIn("sm Nf3;", get("/api/losses.epd"))
        self.assertIn('id="lossessec"', get("/"))
        self.assertIn('id="thrownsec"', get("/"))
        self.assertIn("api/losses", get("/losses.js"))

    def test_watch22_nothing_without_an_account(self):
        put(self.dir, "lichess/games.pgn", game("Bot", "A", "0-1", [-3]))
        self.assertEqual(json.loads(self.serve()("/api/losses")), {})


if __name__ == "__main__":
    unittest.main()
