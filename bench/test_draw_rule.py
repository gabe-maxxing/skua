"""Referee counterexamples; replay real moves, never assign new game scores."""

import json
from pathlib import Path
from types import SimpleNamespace
import threading
import unittest
from unittest.mock import patch

import chess
import day_game


FIXTURE = Path(__file__).with_name("fixtures") / "train00269-early-draw.json"


def historical_board():
    fixture = json.loads(FIXTURE.read_text())
    board = chess.Board(fixture["fen"])
    for move in fixture["moves"]:
        board.push_uci(move)
    return fixture, board


class DrawRuleRegression(unittest.TestCase):
    def test_train00269_calls_engine_before_any_possible_repetition(self):
        fixture, board = historical_board()
        self.assertTrue(board.can_claim_threefold_repetition())
        self.assertFalse(board.is_repetition(3))
        self.assertEqual(len(board.pieces(chess.QUEEN, chess.BLACK)), 1)
        self.assertEqual(len(board.pieces(chess.BISHOP, chess.BLACK)), 1)
        self.assertEqual(len(board.piece_map()), 4)

        class ContinueSearch(Exception):
            pass

        class ReplayEngine:
            def play(self, position, *args, **kwargs):
                ply = len(position.move_stack)
                if ply == len(fixture["moves"]):
                    raise ContinueSearch("the side to move still chooses its move")
                return SimpleNamespace(
                    move=chess.Move.from_uci(fixture["moves"][ply]),
                    info={"nodes": 1, "depth": 1},
                )

        settings = dict(mode="judge", depth=None, engine="fixture", opponent="fixture",
                        run="REGRESSION_ONLY", engine_sha256="a", opponent_sha256="b")
        with patch("day_game.launch", return_value=ReplayEngine()):
            with self.assertRaises(ContinueSearch):
                day_game.one_game(1, 1, dict(id=fixture["opening"], fen=fixture["fen"]),
                                  settings, threading.Event())


if __name__ == "__main__":
    unittest.main()
