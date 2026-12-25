#!/usr/bin/env python3
"""Independent UCI/legality regression tests; never playing-strength evidence.

Uses the already pinned python-chess==1.999 / chess==1.11.2 oracle from README.
Build the native executable first. All engine interaction uses the real process.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import queue
import random
import re
import subprocess
import threading
import time
import unittest

import chess
import chess.engine

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path(os.environ.get("SKUA_ENGINE", ROOT / "_build/default/engine/skua.exe"))


@dataclass
class SearchResult:
    bestmove: str
    info: dict
    lines: list[str]
    elapsed: float


def parse_info(line: str) -> dict:
    tokens = line.split()
    result = {}
    for key in ("depth", "seldepth", "nodes", "time", "hashfull"):
        if key in tokens:
            index = tokens.index(key)
            result[key] = int(tokens[index + 1])
    if "score" in tokens:
        index = tokens.index("score")
        result["score"] = (tokens[index + 1], int(tokens[index + 2]))
    if "pv" in tokens:
        result["pv"] = tokens[tokens.index("pv") + 1 :]
    return result


class UCI:
    def __init__(self):
        self.process = subprocess.Popen(
            [str(ENGINE)], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, bufsize=1,
        )
        self.lines: queue.Queue[str | None] = queue.Queue()
        self.stderr: list[str] = []
        self.output: list[str] = []
        threading.Thread(target=self._read_stdout, daemon=True).start()
        threading.Thread(target=self._read_stderr, daemon=True).start()
        self.send("uci")
        self.handshake = self.until(lambda line: line == "uciok")
        self.ready()

    def _read_stdout(self):
        assert self.process.stdout is not None
        for line in self.process.stdout:
            self.lines.put(line.rstrip("\r\n"))
        self.lines.put(None)

    def _read_stderr(self):
        assert self.process.stderr is not None
        for line in self.process.stderr:
            self.stderr.append(line.rstrip("\r\n"))

    def send(self, command: str):
        assert self.process.stdin is not None
        self.process.stdin.write(command + "\n")
        self.process.stdin.flush()

    def until(self, predicate, timeout: float = 10.0) -> list[str]:
        deadline = time.monotonic() + timeout
        result = []
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise AssertionError(f"UCI response timed out: {result[-12:]}; stderr={self.stderr[-5:]}")
            try:
                line = self.lines.get(timeout=remaining)
            except queue.Empty as error:
                raise AssertionError(f"UCI response timed out: {result[-12:]}") from error
            if line is None:
                raise AssertionError(f"Engine exited ({self.process.poll()}): {result[-12:]}; stderr={self.stderr[-5:]}")
            self.output.append(line)
            result.append(line)
            if "fatal search error" in line:
                raise AssertionError(line)
            if predicate(line):
                return result

    def ready(self):
        self.send("isready")
        return self.until(lambda line: line == "readyok")

    def option(self, name: str, value: str | int | None = None):
        suffix = "" if value is None else f" value {value}"
        self.send(f"setoption name {name}{suffix}")
        return self.ready()

    def fresh(self, position: str = "startpos"):
        self.send("ucinewgame")
        self.send("position " + position)
        self.ready()

    def fen(self):
        self.send("d")
        lines = self.until(lambda line: line.startswith("info string fen "))
        return lines[-1].removeprefix("info string fen ")

    def search(self, limit: str, timeout: float = 10.0) -> SearchResult:
        start = time.monotonic()
        self.send("go " + limit)
        lines = self.until(lambda line: line.startswith("bestmove "), timeout)
        info = {}
        for line in lines:
            if line.startswith("info ") and " nodes " in line:
                info = parse_info(line)
        return SearchResult(lines[-1].split()[1], info, lines, time.monotonic() - start)

    def close(self):
        if self.process.poll() is None:
            try:
                self.send("quit")
                self.process.wait(timeout=3)
            except (BrokenPipeError, subprocess.TimeoutExpired):
                self.process.kill()
                self.process.wait(timeout=3)
        for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
            if stream is not None:
                stream.close()


class EngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not ENGINE.is_file():
            raise RuntimeError("Build the native engine first, or set SKUA_ENGINE to its executable")
        if chess.__version__ != "1.11.2":
            raise RuntimeError("The independent oracle must be the pinned chess==1.11.2")

    def setUp(self):
        self.engine = UCI()

    def tearDown(self):
        self.engine.close()

    def assert_legal_result(self, result: SearchResult, board: chess.Board):
        self.assertIn(chess.Move.from_uci(result.bestmove), board.legal_moves)
        replay = board.copy()
        for token in result.info.get("pv", []):
            move = chess.Move.from_uci(token)
            self.assertIn(move, replay.legal_moves, f"illegal PV move {token} in {replay.fen()}")
            replay.push(move)
        if result.info.get("pv"):
            self.assertEqual(result.bestmove, result.info["pv"][0])

    def test_handshake_and_depth5(self):
        handshake = "\n".join(self.engine.handshake)
        self.assertIn("id name skua-v1.0", handshake)
        self.assertRegex(handshake, r"option name Hash type spin .*min 1 max 1024")
        self.assertRegex(handshake, r"option name Threads type spin .*min 1 max 1")
        for name in ("EnableNMP", "EnableLMR", "EnableFutility"):
            self.assertIn(f"option name {name} type check", handshake)
        self.engine.fresh()
        result = self.engine.search("depth 5")
        self.assertEqual(result.info["depth"], 5)
        self.assertGreater(result.info["nodes"], 0)
        self.assert_legal_result(result, chess.Board())
        self.assertEqual(self.engine.fen(), chess.STARTING_FEN)

    def test_deterministic_depth_and_nodes_with_fresh_tt(self):
        for limit in ("depth 4", "nodes 2500"):
            results = []
            for _ in range(2):
                self.engine.fresh("startpos moves e2e4 e7e5 g1f3 b8c6")
                results.append(self.engine.search(limit))
            a, b = results
            self.assertEqual(a.bestmove, b.bestmove)
            for field in ("depth", "nodes", "score", "pv"):
                self.assertEqual(a.info[field], b.info[field], f"non-deterministic {limit}: {field}")

    def test_strict_node_budgets_restore_root(self):
        fen = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
        for nodes in (1, 25, 1000):
            self.engine.fresh("fen " + fen)
            result = self.engine.search(f"nodes {nodes}")
            self.assertLessEqual(result.info["nodes"], nodes)
            self.assertGreater(result.info["nodes"], 0)
            self.assert_legal_result(result, chess.Board(fen))
            self.assertEqual(self.engine.fen(), fen)

    def test_movetime_and_timer_do_not_stop_next_search(self):
        self.engine.fresh()
        timed = self.engine.search("movetime 30", timeout=3)
        self.assertLess(timed.elapsed, 1.0, "movetime must terminate under a generous scheduler tolerance")
        self.assert_legal_result(timed, chess.Board())
        self.assertEqual(self.engine.fen(), chess.STARTING_FEN)
        # A depth-limited search can finish before its timer. That old timer must
        # not cancel the next job, which owns a separate cancellation token.
        self.engine.fresh()
        self.assertEqual(self.engine.search("depth 1 movetime 80").info["depth"], 1)
        self.engine.fresh()
        depth = self.engine.search("depth 6")
        self.assertEqual(depth.info["depth"], 6)
        self.assert_legal_result(depth, chess.Board())

    def test_stop_and_isready_while_thinking(self):
        self.engine.fresh()
        self.engine.send("go infinite")
        self.engine.until(lambda line: line.startswith("info depth "))
        started = time.monotonic()
        ready_lines = self.engine.ready()
        self.assertLess(time.monotonic() - started, 1.0)
        self.assertFalse(any(line.startswith("bestmove ") for line in ready_lines))
        self.engine.send("stop")
        lines = self.engine.until(lambda line: line.startswith("bestmove "), timeout=2)
        self.assertIn(chess.Move.from_uci(lines[-1].split()[1]), chess.Board().legal_moves)
        self.assertEqual(self.engine.fen(), chess.STARTING_FEN)
        self.engine.fresh()
        self.assertEqual(self.engine.search("depth 3").info["depth"], 3)

    def test_invalid_options_and_position_are_atomic(self):
        self.engine.option("Hash", 1)
        self.engine.fresh("startpos moves e2e4")
        expected = self.engine.fen()
        for name, value in (("Threads", "2"), ("Hash", "0"), ("Hash", "nonsense"),
                            ("EnableNMP", "perhaps")):
            lines = self.engine.option(name, value)
            self.assertTrue(any("info string error" in line for line in lines), (name, value, lines))
            self.assertEqual(self.engine.fen(), expected)
        for invalid in ("fen malformed", "startpos moves e2e4 e7e5 e1e8"):
            self.engine.send("position " + invalid)
            lines = self.engine.ready()
            self.assertTrue(any("info string error" in line for line in lines))
            self.assertEqual(self.engine.fen(), expected)
        result = self.engine.search("depth 3")
        self.assert_legal_result(result, chess.Board(expected))

    def test_missing_go_values_are_rejected(self):
        self.engine.fresh()
        for name in ("depth", "nodes", "movetime", "wtime", "btime", "winc", "binc", "movestogo"):
            self.engine.send("go " + name)
            lines = self.engine.ready()
            self.assertTrue(any("info string error" in line for line in lines), (name, lines))
            self.assertFalse(any(line.startswith(("bestmove ", "info depth ")) for line in lines))
            self.assertEqual(self.engine.fen(), chess.STARTING_FEN)

    def test_whitespace_and_boolean_case(self):
        self.engine.send("position\tstartpos\tmoves\te2e4\r")
        self.engine.ready()
        board = chess.Board()
        board.push_uci("e2e4")
        self.assertEqual(self.engine.fen(), board.fen(en_passant="fen"))
        for value in ("TrUe", "FALSE"):
            self.engine.send("setoption\tname\tEnableNMP\tvalue\t" + value + "\r")
            lines = self.engine.ready()
            self.assertFalse(any("info string error" in line for line in lines), lines)
        self.assert_legal_result(self.engine.search("depth 2"), board)

    def test_terminal_infinite_waits_for_stop(self):
        self.engine.fresh("fen 7k/6Q1/6K1/8/8/8/8/8 b - - 0 1")
        self.engine.send("go infinite")
        first = self.engine.until(lambda line: line.startswith("info depth "))
        ready = self.engine.ready()
        self.assertFalse(any(line.startswith("bestmove ") for line in first + ready))
        self.engine.send("stop")
        lines = self.engine.until(lambda line: line.startswith("bestmove "), timeout=2)
        self.assertEqual(lines[-1], "bestmove 0000")

    def test_quit_during_search(self):
        self.engine.fresh()
        self.engine.send("go infinite")
        self.engine.until(lambda line: line.startswith("info depth "))
        self.engine.send("quit")
        self.assertEqual(self.engine.process.wait(timeout=2), 0)

    def test_special_position_moves(self):
        cases = [
            (chess.STARTING_FEN, ["e2e4", "e7e5", "g1f3"]),
            ("r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 3 8", ["e8c8", "e1g1"]),
            ("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2", ["e5d6"]),
            ("r3k3/1P6/8/8/8/8/8/4K3 w q - 0 1", ["b7a8n"]),
        ]
        for fen, moves in cases:
            board = chess.Board(fen)
            for token in moves:
                board.push_uci(token)
            self.engine.fresh("fen " + fen + " moves " + " ".join(moves))
            self.assertEqual(self.engine.fen(), board.fen(en_passant="fen"))
            result = self.engine.search("depth 2")
            self.assert_legal_result(result, board)
            self.assertEqual(self.engine.fen(), board.fen(en_passant="fen"))

    def test_mate_stalemate_and_fifty_move_precedence(self):
        cases = [
            ("7k/6Q1/6K1/8/8/8/8/8 b - - 0 1", ("mate", 0)),
            ("7k/6Q1/6K1/8/8/8/8/8 b - - 100 1", ("mate", 0)),
            ("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1", ("cp", 0)),
        ]
        for fen, score in cases:
            self.engine.fresh("fen " + fen)
            result = self.engine.search("depth 3")
            self.assertEqual(result.bestmove, "0000")
            self.assertEqual(result.info["score"], score)
            self.assertEqual(self.engine.fen(), fen)

    def test_cut_configuration_clears_stale_tt(self):
        self.engine.fresh()
        initial = self.engine.search("depth 5")
        for name in ("EnableNMP", "EnableLMR", "EnableFutility"):
            self.engine.option(name, "true")
        cut = self.engine.search("depth 5")
        self.assert_legal_result(cut, chess.Board())
        diagnostics = " ".join(cut.lines)
        counts = [int(x) for x in re.findall(r"(?:nmp_cuts|lmr_searches|futility_skips)=(\d+)", diagnostics)]
        self.assertEqual(len(counts), 3)
        self.assertGreater(sum(counts), 0)
        for name in ("EnableNMP", "EnableLMR", "EnableFutility"):
            self.engine.option(name, "false")
        restored = self.engine.search("depth 5")
        self.assertEqual(initial.bestmove, restored.bestmove)
        for field in ("depth", "nodes", "score", "pv"):
            self.assertEqual(initial.info[field], restored.info[field], f"stale cut TT: {field}")

    def test_python_chess_protocol_interoperability(self):
        with chess.engine.SimpleEngine.popen_uci(str(ENGINE), timeout=5) as engine:
            engine.configure({"Hash": 1, "Threads": 1})
            board = chess.Board()
            result = engine.play(board, chess.engine.Limit(depth=3), info=chess.engine.INFO_ALL)
            self.assertIn(result.move, board.legal_moves)
            self.assertEqual(result.info["depth"], 3)


class OracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not ENGINE.is_file():
            raise RuntimeError("Build the native engine before running oracle tests")
        if chess.__version__ != "1.11.2":
            raise RuntimeError("Pin the independent oracle to chess==1.11.2")

    def run_diagnostic(self, *args):
        result = subprocess.run([str(ENGINE), *args], cwd=ROOT, text=True,
                                capture_output=True, timeout=5, check=True)
        self.assertEqual(result.stderr, "")
        return result.stdout.splitlines()

    def test_corpus_and_seeded_legal_move_sets(self):
        corpus = [line.strip() for line in (ROOT / "oracle/corpus.fen").read_text().splitlines()
                  if line.strip() and not line.startswith("#")]
        rng = random.Random(0x534B5541)
        board = chess.Board()
        seeded = []
        for _ in range(128):
            seeded.append(board.fen(en_passant="fen"))
            legal = sorted(board.legal_moves, key=lambda move: move.uci())
            if not legal or board.is_game_over():
                board.reset()
            else:
                board.push(legal[rng.randrange(len(legal))])
        for fen in corpus + seeded:
            board = chess.Board(fen)
            expected = sorted(move.uci() for move in board.legal_moves)
            actual = self.run_diagnostic("--legal", fen)
            self.assertEqual(actual, expected, fen)

    def test_pinned_en_passant_divide(self):
        fen = "4k3/8/8/r4pPK/8/8/8/8 w - f6 0 2"
        board = chess.Board(fen)
        expected = {}
        for move in list(board.legal_moves):
            board.push(move)
            expected[move.uci()] = board.legal_moves.count()
            board.pop()
        actual = dict((line.split()[0], int(line.split()[1]))
                      for line in self.run_diagnostic("--fen", fen, "--divide", "2"))
        self.assertEqual(actual, expected)
        self.assertNotIn("g5f6", actual)


if __name__ == "__main__":
    unittest.main(verbosity=2)
