#!/usr/bin/env python3
"""Finite checks of statistics, corpus provenance and failure semantics."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import run_audit as audit


def game(pair, color, result, status="COMPLETE", fen="same"):
    return {"pair_id": pair, "skua_color": color, "skua_result": result,
            "status": status, "fen": fen}


class StatisticsTests(unittest.TestCase):
    def test_wilson_known_symmetric_case_and_boundaries(self):
        value = audit.wilson(50, 100)
        self.assertAlmostEqual(value["low"], 0.4038315303659956, places=14)
        self.assertAlmostEqual(value["high"], 0.5961684696340044, places=14)
        self.assertEqual(value["estimate"], .5)
        self.assertAlmostEqual(audit.wilson(0, 100)["low"], 0)
        self.assertAlmostEqual(audit.wilson(100, 100)["high"], 1)
        self.assertIsNone(audit.wilson(0, 0))
        for successes, trials in [(-1, 10), (11, 10), (1, 0), (1.5, 2)]:
            with self.assertRaises(ValueError):
                audit.wilson(successes, trials)

    def test_incomplete_pairs_are_not_draws_or_independent_games(self):
        rows = [game(1, "white", "W"), game(1, "black", "D"),
                game(2, "white", "L"), game(2, "black", None, "CENSORED"),
                game(3, "white", "W")]
        result = audit.pair_statistics(rows, 7)
        self.assertEqual((result["W"], result["D"], result["L"], result["N"]), (1, 1, 0, 2))
        self.assertEqual(result["complete_pairs"], 1)
        self.assertEqual(result["excluded_pairs"], 2)
        self.assertEqual(result["completed_games_before_pair_filter"], 4)
        self.assertEqual(result["censored_games"], 1)
        self.assertEqual(result["wilson_ci_95"]["win_rate"]["estimate"], .5)
        self.assertEqual(result["wilson_ci_95"]["non_loss_rate"]["estimate"], 1)
        self.assertIsNone(result["pair_bootstrap_percentiles_95"])

    def test_mismatched_fens_and_duplicate_color_exclude_pair(self):
        rows = [game(1, "white", "W", fen="a"), game(1, "black", "W", fen="b"),
                game(2, "white", "W"), game(2, "white", "W")]
        result = audit.pair_statistics(rows, 7)
        self.assertEqual(result["N"], 0)
        self.assertIsNone(result["wilson_ci_95"]["win_rate"])

    def test_pair_bootstrap_reproducible_without_splitting_pairs(self):
        rows = [game(1, "white", "W"), game(1, "black", "W"),
                game(2, "white", "L"), game(2, "black", "D")]
        first = audit.pair_statistics(rows, 121, resamples=100)
        self.assertEqual(first, audit.pair_statistics(rows, 121, resamples=100))
        self.assertEqual(first["N"], 4)
        self.assertEqual(first["pair_bootstrap_percentiles_95"]["resampling_unit"], "whole opening pair")
        self.assertEqual(first["pair_bootstrap_percentiles_95"]["win_rate"], [0, 1])


class CorpusTests(unittest.TestCase):
    def test_corpora_counts_legality_and_unique_positions(self):
        self.assertEqual(len(audit.read_epd(audit.ROOT / "bench/openings.epd", 50)), 50)
        self.assertEqual(len(audit.read_epd(audit.ROOT / "bench/ablation.epd", 20, 50)), 32)

    def test_each_opening_replays_from_its_declared_san_path(self):
        chess = audit.require_oracle()
        for record in audit.read_epd(audit.ROOT / "bench/openings.epd", 50):
            prefix = "Original legal prefix from startpos: "
            self.assertTrue(record["provenance"].startswith(prefix))
            board = chess.Board()
            for san in record["provenance"][len(prefix):].split():
                board.push_san(san)
            self.assertEqual(board.fen(en_passant="fen"), record["fen"])

    def test_terminal_or_duplicate_fixture_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "bad.epd"
            fixture.write_text('7k/6Q1/6K1/8/8/8/8/8 b - - id "mate";\n')
            with self.assertRaises(audit.AuditError):
                audit.read_epd(fixture, 1)
            source = (audit.ROOT / "bench/openings.epd").read_text().splitlines()[3]
            fixture.write_text(source + "\n" + source + "\n")
            with self.assertRaises(audit.AuditError):
                audit.read_epd(fixture, 2)


class ProtocolAndGateTests(unittest.TestCase):
    def test_mate_score_never_becomes_fabricated_centipawns(self):
        chess = audit.require_oracle()
        board = chess.Board()
        info = {"nodes": 15, "depth": 4, "score": chess.engine.PovScore(chess.engine.Mate(3), chess.WHITE)}
        result = audit.search_result(info, board, chess.Move.from_uci("e2e4"), .1)
        self.assertIsNone(result["score_cp"])
        self.assertEqual(result["score_mate"], 3)
        self.assertTrue(result["completed"])
        with self.assertRaises(audit.AuditError):
            audit.search_result({**info, "upperbound": True}, board, chess.Move.from_uci("e2e4"), .1)
        with self.assertRaises(audit.AuditError):
            audit.search_result({**info, "nodes": -1}, board, chess.Move.from_uci("e2e4"), .1)
        with self.assertRaises(audit.AuditError):
            audit.search_result(info, board, chess.Move.from_uci("e2e5"), .1)

    def test_depth_zero_legal_fallback_is_not_a_completed_iteration(self):
        chess = audit.require_oracle()
        board = chess.Board()
        info = {"nodes": 1, "depth": 0, "score": chess.engine.PovScore(chess.engine.Cp(0), chess.WHITE)}
        result = audit.search_result(info, board, chess.Move.from_uci("a2a3"), .01)
        self.assertFalse(result["completed"])
        self.assertEqual(result["depth"], 0)
        self.assertEqual(result["nodes"], 1)
        self.assertEqual(result["bestmove"], "a2a3")

    def test_invariant_json_must_explicitly_pass_all_three_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            binary = output / "invariants"
            binary.touch()
            args = SimpleNamespace(output=output, invariants=binary, invariant_timeout=10)
            invalid = ["not JSON", '{}', '{"perft_ok":true,"roundtrip_ok":true,"zobrist_ok":false}',
                       '{"perft_ok":1,"roundtrip_ok":true,"zobrist_ok":true}']
            for stdout in invalid:
                with mock.patch.object(audit.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=stdout, stderr="")):
                    with self.assertRaises(audit.AuditError):
                        audit.run_invariants(args)
                self.assertFalse((output / "invariants.json").exists())
            good = {"perft_ok": True, "roundtrip_ok": True, "zobrist_ok": True}
            with mock.patch.object(audit.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=json.dumps(good), stderr="")):
                self.assertTrue(audit.run_invariants(args)["perft_ok"])

    def test_failed_gate_prevents_search_and_writes_failed_report(self):
        with tempfile.TemporaryDirectory(dir=audit.ROOT / "bench") as directory:
            with mock.patch.object(audit, "machine_metadata", return_value={}), \
                 mock.patch.object(audit, "write_build_commands", return_value={"status": "UNVERIFIED"}), \
                 mock.patch.object(audit, "run_invariants", side_effect=audit.AuditError("intentional test failure")), \
                 mock.patch.object(audit, "run_search_tests") as search_gate, \
                 mock.patch.object(audit, "ablation") as search, \
                 contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                result = audit.main(["--output", directory])
            self.assertEqual(result, 1)
            search.assert_not_called()
            search_gate.assert_not_called()
            summary = json.loads((Path(directory) / "summary.json").read_text())
            self.assertEqual(summary["status"], "FAILED")
            self.assertIsNone(summary["perft_ok"])
            self.assertIsNone(summary["wilson_ci_95"])
            self.assertEqual(summary["invariant_status"], "FAILED")
            self.assertEqual(summary["ablation_summary"]["status"], "NOT_RUN")

    def test_failed_search_gate_prevents_benchmarks(self):
        with tempfile.TemporaryDirectory(dir=audit.ROOT / "bench") as directory:
            # Unit-test inputs live only in this temporary directory; they are
            # never written to bench/out or used as measured audit evidence.
            invariant_input = {"perft_ok": True, "roundtrip_ok": True, "zobrist_ok": True,
                               "counter_passthrough_test": 7}
            with mock.patch.object(audit, "machine_metadata", return_value={}), \
                 mock.patch.object(audit, "write_build_commands", return_value={"status": "UNVERIFIED"}), \
                 mock.patch.object(audit, "run_invariants", return_value=invariant_input), \
                 mock.patch.object(audit, "run_search_tests", side_effect=audit.AuditError("intentional search gate test failure")), \
                 mock.patch.object(audit, "ablation") as benchmark, \
                 contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                result = audit.main(["--output", directory])
            self.assertEqual(result, 1)
            benchmark.assert_not_called()
            summary = json.loads((Path(directory) / "summary.json").read_text())
            self.assertEqual(summary["status"], "FAILED")
            self.assertEqual(summary["search_status"], "FAILED")
            self.assertEqual(summary["invariant_checks"], invariant_input)
            self.assertEqual(summary["ablation_summary"]["status"], "NOT_RUN")

    def test_search_json_requires_every_guard(self):
        keys = ("search_ok", "pvs_reference_ok", "terminals_ok", "budget_cancel_ok",
                "pv_legality_ok", "determinism_ok", "tt_bounds_context_ok")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            binary = output / "search-tests"
            binary.touch()
            args = SimpleNamespace(output=output, search_tests=binary, invariant_timeout=10)
            for missing in keys:
                data = {key: key != missing for key in keys}
                with mock.patch.object(audit.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=json.dumps(data), stderr="")):
                    with self.assertRaises(audit.AuditError):
                        audit.run_search_tests(args)
                self.assertFalse((output / "search_checks.json").exists())

    def test_missing_stockfish_emits_no_games_or_numerical_statistics(self):
        with tempfile.TemporaryDirectory() as directory:
            args = SimpleNamespace(output=Path(directory))
            wdl, intervals, metadata = audit.stockfish_match(args, [], None)
            self.assertEqual(wdl["status"], "SKIPPED")
            self.assertTrue(all(wdl[key] is None for key in ("W", "D", "L", "N")))
            self.assertIsNone(intervals)
            self.assertEqual(metadata["reason"], "stockfish not found")
            self.assertEqual((Path(directory) / "stockfish_games.pgn").read_text(), "")
            self.assertEqual(len((Path(directory) / "stockfish_games.csv").read_text().splitlines()), 1)

    def test_html_escapes_external_engine_metadata(self):
        summary = {"status": "FAILED", "generated_utc": "test", "metadata": {"cpu_model": "<script>alert(1)</script>"},
                   "ablation_summary": {}, "stockfish_wdl": {}, "wilson_ci_95": None,
                   "unverified_or_skipped": ["<img src=x onerror=alert(1)>"], "raw_paths": {}}
        document = audit.render_html(summary, [])
        self.assertNotIn("<script>", document)
        self.assertNotIn("<img ", document)
        self.assertIn("&lt;script&gt;", document)


if __name__ == "__main__":
    unittest.main()
