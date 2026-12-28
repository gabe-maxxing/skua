"""Referee counterexamples; replay real moves, never assign new game scores."""

import json
from pathlib import Path
from types import SimpleNamespace
import threading
import tempfile
import unittest
from unittest.mock import patch

import chess
import day_game
from draw_rules import CURRENT, LEGACY, adjudicate, opening_board, validate_game


FIXTURE = Path(__file__).with_name("fixtures") / "train00269-early-draw.json"


def historical_board():
    fixture = json.loads(FIXTURE.read_text())
    board = chess.Board(fixture["fen"])
    for move in fixture["moves"]:
        board.push_uci(move)
    return fixture, board


class DrawRuleRegression(unittest.TestCase):
    def test_match_binary_identity_checked_before_launch(self):
        from contextlib import ExitStack
        from backfill import digest
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "engine"
            binary.write_bytes(b"first build")
            original = digest(binary.read_bytes())
            binary.write_bytes(b"changed build")
            with ExitStack() as stack, patch("day_game.chess.engine.SimpleEngine.popen_uci") as spawn:
                with self.assertRaisesRegex(ValueError, "binary SHA"):
                    day_game.launch(stack, binary, {}, expected_sha=original)
                spawn.assert_not_called()

    def test_possible_and_actual_repetition_are_distinct(self):
        board = chess.Board()
        for move in "g1f3 g8f6 f3g1 f6g8 g1f3 g8f6 f3g1".split():
            board.push_uci(move)
        self.assertTrue(board.can_claim_threefold_repetition())
        self.assertIsNone(adjudicate(board))
        board.push_uci("f6g8")
        self.assertEqual(adjudicate(board).termination, chess.Termination.THREEFOLD_REPETITION)

    def test_halfmove_99_is_not_100(self):
        board = chess.Board("7k/8/6K1/8/8/8/R7/8 w - - 99 1")
        self.assertTrue(board.can_claim_fifty_moves())
        self.assertIsNone(adjudicate(board))
        board.push_uci("a2a3")
        self.assertEqual(adjudicate(board).termination, chess.Termination.FIFTY_MOVES)

    def test_mate_stalemate_and_insufficient_material_precedence(self):
        for fen, termination in [
            ("7k/6Q1/6K1/8/8/8/8/8 b - - 100 1", chess.Termination.CHECKMATE),
            ("7k/5Q2/6K1/8/8/8/8/8 b - - 100 1", chess.Termination.STALEMATE),
            ("7k/8/6K1/8/8/8/8/8 w - - 100 1", chess.Termination.INSUFFICIENT_MATERIAL),
        ]:
            with self.subTest(fen=fen):
                self.assertEqual(adjudicate(chess.Board(fen)).termination, termination)

    def test_legacy_replay_is_named_and_does_not_change_default(self):
        _, board = historical_board()
        self.assertEqual(adjudicate(board, LEGACY).termination, chess.Termination.THREEFOLD_REPETITION)
        self.assertIsNone(adjudicate(board))
        with self.assertRaisesRegex(ValueError, "unknown draw rule"):
            adjudicate(board, "invented")

    def test_known_opening_prefix_preserves_repetition_history(self):
        prefix = "g1f3 g8f6 f3g1 f6g8 g1f3 g8f6"
        expected = chess.Board()
        for move in prefix.split():
            expected.push_uci(move)
        board, origin, moves = opening_board(dict(fen=expected.fen(), prefix=prefix))
        self.assertEqual((origin, moves), ("startpos", prefix.split()))
        board.push_uci("f3g1")
        self.assertIsNone(adjudicate(board))
        board.push_uci("f6g8")
        self.assertEqual(adjudicate(board).termination, chess.Termination.THREEFOLD_REPETITION)
        with self.assertRaisesRegex(ValueError, "prefix/FEN mismatch"):
            opening_board(dict(fen=chess.STARTING_FEN, prefix="e2e4"))

    def test_relabelling_the_old_draw_cannot_make_a_valid_checkpoint(self):
        fixture, _ = historical_board()
        forged = dict(fixture, draw_rule=CURRENT, history_origin="opening-fen", opening_prefix=[])
        with self.assertRaisesRegex(ValueError, "not terminal"):
            validate_game(forged, dict(fen=fixture["fen"]))

    def test_completed_game_checkpoint_replays_and_detects_score_tampering(self):
        row = dict(id="mate", fen="7k/5Q2/6K1/8/8/8/8/8 w - - 0 1")
        engine = SimpleNamespace(play=lambda *a, **k: SimpleNamespace(
            move=chess.Move.from_uci("f7f8"), info={"nodes": 1, "depth": 1}))
        settings = dict(mode="judge", depth=None, engine="fixture", opponent="fixture",
                        run="REGRESSION_ONLY", engine_sha256="a", opponent_sha256="b")
        with patch("day_game.launch", return_value=engine):
            record = day_game.one_game(1, 0, row, settings, threading.Event())
        validate_game(record, row)
        self.assertEqual((record["score"], record["termination"]), (1, "CHECKMATE"))
        with self.assertRaisesRegex(ValueError, "disagrees with replay"):
            validate_game(dict(record, score=0), row)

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
