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

    def test_all_losses_bootstrap_does_not_replace_nonzero_pair_bound(self):
        rows = [game(pair, color, "L") for pair in range(50) for color in ("white", "black")]
        result = audit.pair_statistics(rows, 7, resamples=100)
        self.assertEqual(result["pair_bootstrap_percentiles_95"]["win_rate"], [0, 0])
        interval = result["pair_hoeffding_ci_95"]
        self.assertEqual(interval["n_pairs"], 50)
        self.assertEqual(interval["win_rate"]["low"], 0)
        self.assertAlmostEqual(interval["win_rate"]["high"], 0.19206455826398416)
        self.assertEqual(interval["win_rate"], interval["non_loss_rate"])
        self.assertIn("not a random population sample", interval["assumptions"])
        self.assertIsNone(audit.pair_hoeffding(0, 0, 0))
        self.assertEqual(audit.pair_hoeffding(1, 1, 1)["win_rate"]["high"], 1)
        with self.assertRaises(ValueError):
            audit.pair_hoeffding(.9, .8, 2)

    def test_timeouts_are_distinct_and_exclude_whole_pair(self):
        rows = [game(1, "white", "W"), game(1, "black", None, "TIMEOUT"),
                game(2, "white", "D"), game(2, "black", None, "ERROR")]
        result = audit.pair_statistics(rows, 7)
        self.assertEqual((result["W"], result["D"], result["L"], result["N"]), (0, 0, 0, 0))
        self.assertEqual(result["timeout_games"], 1)
        self.assertEqual(result["error_games"], 1)
        self.assertEqual(result["noncomplete_games"], 2)
        self.assertEqual(result["completed_games_before_pair_filter"], 2)
        self.assertIsNone(result["pair_hoeffding_ci_95"])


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

    def test_match_bound_score_is_explicit_and_never_exact(self):
        chess = audit.require_oracle()
        board = chess.Board()
        info = {"nodes": 1005, "depth": 4, "lowerbound": True,
                "score": chess.engine.PovScore(chess.engine.Cp(42), chess.WHITE)}
        value = audit.search_result(info, board, chess.Move.from_uci("e2e4"), .1, allow_bound=True)
        self.assertEqual(value["score_cp"], 42)
        self.assertEqual(value["score_bound"], "LOWER")
        self.assertFalse(value["completed"])
        self.assertEqual(value["nodes"], 1005)
        with self.assertRaises(audit.AuditError):
            audit.search_result(info, board, chess.Move.from_uci("e2e4"), .1)

    def test_latest_uci_score_clears_stale_python_chess_bound_flags(self):
        self.assertEqual(audit.uci_score_bound("info depth 6 score cp 42 lowerbound nodes 1000"), "LOWER")
        self.assertEqual(audit.uci_score_bound("info depth 6 score mate -2 upperbound nodes 1001"), "UPPER")
        self.assertEqual(audit.uci_score_bound("info depth 6 score cp 31 nodes 1002"), "EXACT")
        self.assertIsNone(audit.uci_score_bound("info string example score cp 42 lowerbound"))
        self.assertIsNone(audit.uci_score_bound("info nodes 1002 time 4"))
        merged = {"nodes": 1002, "lowerbound": True, "upperbound": True}
        engine = SimpleNamespace(protocol=SimpleNamespace(latest_score_bound="EXACT"))
        self.assertEqual(audit.latest_score_info(engine, merged), {"nodes": 1002})
        engine.protocol.latest_score_bound = "UPPER"
        self.assertEqual(audit.latest_score_info(engine, merged), {"nodes": 1002, "upperbound": True})
        self.assertIn("lowerbound", merged)

    def test_match_budget_does_not_modify_ablation(self):
        args = audit.arguments(["--budget", "depth", "--depth", "5", "--match-budget", "nodes", "--match-nodes", "12345"])
        match = audit.match_arguments(args)
        self.assertEqual(audit.budget(args)["value"], 5)
        self.assertEqual(audit.budget(match)["kind"], "nodes")
        self.assertEqual(audit.budget(match)["value"], 12345)
        self.assertEqual(audit.budget(audit.match_arguments(audit.arguments([])))["value"], 20000)

    def test_pgn_replay_preserves_uncapturable_ep_field(self):
        chess = audit.require_oracle()
        board = chess.Board()
        board.push_uci("e2e4")
        opening = board.fen(en_passant="fen")
        self.assertIn(" e3 ", opening)
        final = chess.Board(opening)
        final.push_uci("e7e5")
        game_record = chess.pgn.Game.from_board(final)
        game_record.headers.update({"SetUp": "1", "FEN": opening, "Result": "*"})
        pgn = str(game_record.accept(chess.pgn.StringExporter(headers=True, variations=False, comments=True)))
        audit.validate_game_pgn(pgn, opening, final, 1, "*")
        with self.assertRaises(audit.AuditError):
            audit.validate_game_pgn(pgn.replace(" e3 ", " - "), opening, final, 1, "*")
        with self.assertRaises(audit.AuditError):
            audit.validate_game_pgn(pgn, opening, final, 2, "*")

    def test_startup_timeout_is_not_a_loss_or_draw(self):
        chess = audit.require_oracle()
        args = audit.arguments([])
        opening = {"id": "test-only", "fen": chess.Board().fen(en_passant="fen")}
        writer, options = mock.Mock(), io.StringIO()
        with mock.patch.object(audit, "open_traced_engine", side_effect=TimeoutError("intentional test timeout")):
            row, pgn = audit.one_game(args, opening, 1, True, Path("test-only"), writer, options)
        self.assertEqual(row["status"], "TIMEOUT")
        self.assertEqual(row["result"], "*")
        self.assertIsNone(row["skua_result"])
        self.assertEqual(row["played_plies"], 0)
        self.assertEqual(json.loads(options.getvalue())["status"], "TIMEOUT")
        writer.writerow.assert_not_called()

    def test_per_game_failure_does_not_cancel_later_scheduled_pairs(self):
        # All synthetic rows remain in a temporary unit-test directory.
        with tempfile.TemporaryDirectory() as directory:
            args = audit.arguments([])
            args.output = Path(directory)
            opponent = args.output / "test-only-opponent"
            opponent.write_bytes(b"not an executable; mocked unit-test probe")
            openings = [{"id": f"test-{number}", "fen": f"test-fen-{number}"} for number in (1, 2)]
            calls = []
            def result(match, opening, pair_id, white, path, moves, options):
                calls.append((pair_id, white, match.budget, match.nodes))
                status = "TIMEOUT" if pair_id == 1 and white else "COMPLETE"
                return {"game_id": f"{pair_id}-{white}", "pair_id": pair_id, "fen": opening["fen"],
                        "skua_color": "white" if white else "black", "status": status,
                        "skua_result": None if status == "TIMEOUT" else "L"}, "test-only PGN mock"
            probe = mock.MagicMock()
            probe.__enter__.return_value.id = {"name": "test-only opponent"}
            with mock.patch.object(audit, "open_traced_engine", return_value=probe), \
                 mock.patch.object(audit, "configure", return_value={"Hash": 16, "Threads": 1}), \
                 mock.patch.object(audit, "option_metadata", return_value={}), \
                 mock.patch.object(audit, "one_game", side_effect=result), contextlib.redirect_stdout(io.StringIO()):
                measured, intervals, metadata = audit.stockfish_match(args, openings, opponent)
            self.assertEqual(len(calls), 4)
            self.assertEqual({(pair, white) for pair, white, _, _ in calls}, {(1, True), (1, False), (2, True), (2, False)})
            self.assertTrue(all(kind == "nodes" and value == 20000 for _, _, kind, value in calls))
            self.assertEqual(measured["status"], "PARTIAL")
            self.assertEqual(measured["timeout_games"], 1)
            self.assertEqual(measured["N"], 2)

    def test_export_checksums_are_standalone_relative_and_byte_exact(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            raw = output / "stockfish_games.pgn"
            raw.write_bytes(b"unit-test-only\n")
            summary = {"schema_version": "skua-audit/2.0", "status": "FAILED", "generated_utc": "test",
                       "metadata": {}, "ablation_summary": {}, "stockfish_wdl": {}, "wilson_ci_95": None}
            audit.export(summary, SimpleNamespace(output=output), [])
            record = json.loads((output / "summary.json").read_text())["raw_files"][raw.name]
            self.assertEqual(record["path"], raw.name)
            self.assertEqual(record["size_bytes"], len(b"unit-test-only\n"))
            self.assertEqual(record["sha256"], audit.sha256_file(raw))
            raw.write_bytes(b"changed unit-test-only\n")
            self.assertNotEqual(record["sha256"], audit.sha256_file(raw))

    def test_existing_evidence_is_preserved_before_any_gate_runs(self):
        with tempfile.TemporaryDirectory(dir=audit.ROOT / "bench") as directory:
            output = Path(directory)
            previous = output / "summary.json"
            previous.write_bytes(b"previous audit evidence; must remain byte-identical\n")
            raw = output / "stockfish_games.csv"
            raw.write_bytes(b"previous raw evidence\n")
            with mock.patch.object(audit, "require_oracle") as oracle, contextlib.redirect_stderr(io.StringIO()):
                result = audit.main(["--output", directory])
            self.assertEqual(result, 2)
            self.assertEqual(previous.read_bytes(), b"previous audit evidence; must remain byte-identical\n")
            self.assertEqual(raw.read_bytes(), b"previous raw evidence\n")
            oracle.assert_not_called()
            previous.unlink()
            raw.unlink()
            dangling = output / "summary.json"
            dangling.symlink_to("missing-unit-test-target")
            with mock.patch.object(audit, "require_oracle") as oracle, contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(audit.main(["--output", directory]), 2)
            self.assertTrue(dangling.is_symlink())
            oracle.assert_not_called()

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
