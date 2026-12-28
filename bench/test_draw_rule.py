import gzip
import json
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import chess
import day_game


class DrawRule(unittest.TestCase):
    def test_train00269_requires_another_move(self):
        path = Path(__file__).resolve().parents[1] / "night/ladder/615bea3/sf3-depth-4/games.jsonl.gz"
        with gzip.open(path, "rt") as f:
            old = next(g for g in map(json.loads, f) if g["opening"] == "train00269"
                       and g["termination"] == "THREEFOLD_REPETITION")
        b = chess.Board(old["fen"])
        for m in old["moves"]:
            b.push_uci(m)
        self.assertTrue(b.can_claim_threefold_repetition())
        self.assertFalse(b.is_repetition(3))
        for move in b.legal_moves:
            b.push(move)
            if b.is_repetition(3):
                break
            b.pop()
        self.assertTrue(b.is_repetition(3))
        moves = iter(b.move_stack)
        def play(*args, **kwargs):
            return SimpleNamespace(move=next(moves), info={"nodes": 1})
        settings = dict(mode="judge", depth=None, engine="a", opponent="b",
                        engine_sha256="a", opponent_sha256="b", run="test")
        with patch.object(day_game, "launch", return_value=SimpleNamespace(play=play)):
            result = day_game.one_game(1, 0, dict(id=old["opening"], fen=old["fen"]),
                                       settings, threading.Event())
        self.assertEqual(result["moves"], old["moves"] + [move.uci()])
        self.assertEqual(result["termination"], "THREEFOLD_REPETITION")

    def test_clock_and_terminal_priority(self):
        from draw_rule import actual_outcome
        b = chess.Board("7k/8/8/8/8/8/R7/K7 w - - 99 51")
        self.assertTrue(b.can_claim_fifty_moves())
        self.assertIsNone(actual_outcome(b))
        b.push_uci("a2b2")
        self.assertEqual(actual_outcome(b).termination, chess.Termination.FIFTY_MOVES)
        for fen, reason in [
            ("7k/6Q1/6K1/8/8/8/8/8 b - - 100 51", "CHECKMATE"),
            ("7k/5Q2/6K1/8/8/8/8/8 b - - 100 51", "STALEMATE"),
            ("7k/8/6K1/8/8/8/8/8 b - - 100 51", "INSUFFICIENT_MATERIAL"),
        ]:
            self.assertEqual(actual_outcome(chess.Board(fen)).termination.name, reason)
