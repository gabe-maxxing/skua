#!/usr/bin/env python3
"""Synthetic temporary fixtures for independent audit verification.

These records are test inputs, never measured benchmark evidence or exports.
The production verifier does not import run_audit; the fixtures deliberately use
its writer field names and statistics to check interoperability independently.
"""

import copy
import csv
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import chess
import chess.pgn
import run_audit as audit
import verify_audit as verify
from draw_rules import CURRENT, LEGACY


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.path = self.directory / "summary.json"
        self.depth = {"kind": "depth", "value": 1, "units": "plies"}
        self.nodes = {"kind": "nodes", "value": 100, "units": "reported search nodes"}
        self.summary = {
            "schema_version": "skua-audit/2.0", "status": "CHECKED_AND_MEASURED",
            "generated_utc": "2026-01-01T00:00:00+00:00",
            "metadata": {"base_commit": "a" * 40, "git_commit": "b" * 40,
                "source_tree": "c" * 40, "source_sha256": "d" * 64, "engine_sha256": "e" * 64,
                "run_label": "SYNTHETIC_TEST_ONLY", "git_branch": "unit-test",
                "source_dirty_excluding_output": False, "hash_mb": 1, "threads": 1,
                "seed": 7, "budget": self.depth, "match_budget": self.nodes,
                "ocaml_version": "5.3.0", "dune_version": "3.17.2", "python_version": "3.12.16",
                "cpu_model": "test fixture", "os": {},
                "stockfish": {"status": "SKIPPED", "reason": "synthetic skipped fixture"}},
            "perft_ok": True, "invariant_status": "CHECKED: test fixture", "search_status": "CHECKED",
            "invariant_checks": {"perft_ok": True, "roundtrip_ok": True, "zobrist_ok": True, "formal_proof": False},
            "search_checks": {**{key: True for key in ("search_ok", "pvs_reference_ok", "terminals_ok", "budget_cancel_ok", "pv_legality_ok", "determinism_ok", "tt_bounds_context_ok")}, "formal_proof": False},
            "ablation_summary": {"status": "MEASURED", "positions": 1, "budget": self.depth,
                "total_nodes_base": 10, "total_nodes_cuts": 8, "mean_delta_nodes": -2, "median_delta_nodes": -2,
                "bestmove_comparison_pairs": 1, "bestmove_changes": 0, "cp_score_changes": 0,
                "mate_score_pairs": 0, "completed_depth_mismatches": 0, "incomplete_searches": 0,
                "pairs_with_incomplete_search": 0},
            "stockfish_wdl": {"status": "SKIPPED", "reason": "synthetic skipped fixture", "W": None, "D": None, "L": None, "N": None},
            "wilson_ci_95": None, "unverified_or_skipped": ["SYNTHETIC UNIT TEST: not a real run"], "raw_files": {}}
        row = dict.fromkeys(audit.AB_FIELDS, "")
        row.update(id="test", category="synthetic", fen=chess.STARTING_FEN, budget_kind="depth", budget_value=1,
                   depth=1, depth_base=1, depth_cuts=1, same_completed_depth=True, run_order="base,cuts",
                   nodes_base=10, nodes_cuts=8, delta_nodes=-2, bestmove_base="e2e4", bestmove_cuts="e2e4",
                   score_cp_base=0, score_cp_cuts=0, score_diff=0, completed_base=True, completed_cuts=True)
        self.csv("ablation_nodes.csv", audit.AB_FIELDS, [row])
        self.csv("stockfish_games.csv", audit.GAME_FIELDS, [])
        self.csv("stockfish_moves.csv", audit.MOVE_FIELDS, [])
        self.write("stockfish_games.pgn", "")
        self.write("stockfish_options.jsonl", "")
        for filename, field in (("invariants.json", "invariant_checks"), ("search_checks.json", "search_checks")):
            self.write(filename, json.dumps(self.summary[field]))
        self.save()

    def write(self, name, content):
        payload = content.encode("utf-8")
        (self.directory / name).write_bytes(payload)
        self.summary["raw_files"][name] = {"path": name, "sha256": hashlib.sha256(payload).hexdigest(), "size_bytes": len(payload)}

    def csv(self, name, fields, rows):
        output = io.StringIO(newline="")
        writer = csv.DictWriter(output, fields, lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)
        self.write(name, output.getvalue())

    def save(self):
        self.path.write_text(json.dumps(self.summary), encoding="utf-8")

    def rejected(self, pattern):
        self.save()
        with self.assertRaisesRegex(verify.VerificationError, pattern):
            verify.verify(self.path)

    def add_pair(self, censored=False, bound="EXACT"):
        self.summary["metadata"]["draw_rule_version"] = CURRENT
        fen = "7k/5Q2/6K1/8/8/8/8/8 w - - 0 1"
        rows, traces, pgns, options = [], [], [], []
        settings = {"Hash": 1, "Threads": 1}
        skua_settings = {**settings, **{name: True for name in audit.CUT_OPTIONS}}
        self.summary["metadata"]["stockfish"] = {
            "status": "FOUND", "sha256": "f" * 64,
            "advertised_uci_options": [{"name": key, "type": "spin", "default": value, "min": 1, "max": 1024, "var": []} for key, value in settings.items()],
            "advertised_defaults": settings, "applied_options": settings, "protocol_cached_options": settings}
        for color in ("white", "black"):
            ident = "001-" + ("W" if color == "white" else "B")
            board = chess.Board(fen)
            move = chess.Move.from_uci("f7e7" if censored else "f7f8")
            self.assertIn(move, board.legal_moves)
            board.push(move)
            self.assertEqual(board.is_checkmate(), not censored)
            status = "CENSORED" if censored else "COMPLETE"
            result = "*" if censored else "1-0"
            engine = "skua" if color == "white" else "stockfish"
            row = dict.fromkeys(audit.GAME_FIELDS, "")
            row.update(game_id=ident, pair_id=1, opening_id="test-mate", fen=fen, skua_color=color,
                       status=status, result=result, skua_result="" if censored else "W" if color == "white" else "L",
                       termination="test-censor" if censored else "CHECKMATE", played_plies=1,
                       skua_nodes=10 if engine == "skua" else 0, stockfish_nodes=10 if engine == "stockfish" else 0,
                       budget_kind="nodes", budget_value=100, hash_mb=1, threads=1)
            rows.append(row)
            trace = dict.fromkeys(audit.MOVE_FIELDS, "")
            trace.update(game_id=ident, played_ply=1, engine=engine, color="white", move=move.uci(), depth=1,
                         nodes=10, score_mate=1, score_bound=bound, completed_iteration=bound == "EXACT")
            traces.append(trace)
            game = chess.pgn.Game.from_board(board)
            game.headers.update(Round=ident, PairId="1", OpeningId="test-mate", Result=result,
                                Termination=row["termination"], SetUp="1", FEN=fen, DrawRule=CURRENT)
            pgns.append(str(game))
            requested = {"skua": skua_settings, "stockfish": settings}
            options.append({"game_id": ident, "opening_id": "test-mate", "status": status,
                            "requested_options": requested, "protocol_cached_options": requested,
                            "sent_setoption_commands": {"skua": [], "stockfish": []}})
        stats = audit.pair_statistics(rows, self.summary["metadata"]["seed"])
        self.summary["wilson_ci_95"] = stats.pop("wilson_ci_95")
        stats.update(status="PARTIAL" if censored else "MEASURED", planned_pairs=1, scheduled_games=2,
                     max_additional_plies=1, budget=self.nodes, skua_options=skua_settings)
        self.summary["stockfish_wdl"] = stats
        self.summary["status"] = "PARTIAL" if censored else "CHECKED_AND_MEASURED"
        self.csv("stockfish_games.csv", audit.GAME_FIELDS, rows)
        self.csv("stockfish_moves.csv", audit.MOVE_FIELDS, traces)
        self.write("stockfish_games.pgn", "\n\n".join(pgns) + "\n")
        self.write("stockfish_options.jsonl", "\n".join(json.dumps(row) for row in options) + "\n")
        self.save()

    def test_self_contained_skipped_artifact_is_valid(self):
        result = verify.verify(self.path)
        self.assertTrue(result["artifact_valid"])
        self.assertEqual(result["ablation_positions_checked"], 1)
        self.assertEqual(result["games"], 0)

    def test_raw_tamper_fails_before_semantics(self):
        path = self.directory / "ablation_nodes.csv"
        path.write_text(path.read_text().replace("e2e4", "d2d4"))
        self.rejected("checksum mismatch")

    def test_rehashed_wrong_delta_still_fails(self):
        self.write("ablation_nodes.csv", (self.directory / "ablation_nodes.csv").read_text().replace(",10,8,-2,", ",10,8,-3,"))
        self.rejected("delta_nodes")

    def test_skip_requires_reason_and_null_measurements(self):
        saved = copy.deepcopy(self.summary)
        del self.summary["stockfish_wdl"]["reason"]
        self.rejected("missing reason")
        self.summary = saved
        self.summary["stockfish_wdl"]["W"] = 0
        self.rejected("wrong constant")

    def test_metadata_hash_and_boolean_gate_are_strict(self):
        self.summary["metadata"]["source_tree"] = "not-a-commit"
        self.rejected("pattern mismatch")
        self.summary["metadata"]["source_tree"] = "c" * 40
        self.summary["invariant_checks"]["perft_ok"] = 1
        self.rejected("wrong constant")

    def test_paths_and_symlink_escape_are_rejected(self):
        self.summary["raw_files"]["ablation_nodes.csv"]["path"] = "../outside.csv"
        self.rejected("unsafe raw-file path")
        with tempfile.TemporaryDirectory() as external:
            outside = Path(external) / "outside.csv"
            outside.write_text("secret-like fixture, never read")
            link = self.directory / "escape.csv"
            link.symlink_to(outside)
            self.summary["raw_files"]["ablation_nodes.csv"]["path"] = link.name
            self.rejected("escapes report directory")

    def test_legal_pair_is_recomputed_and_wrong_counts_fail(self):
        self.add_pair()
        result = verify.verify(self.path)
        self.assertEqual((result["games"], result["plies"], result["complete_pairs"]), (2, 2, 1))
        self.summary["stockfish_wdl"]["W"] = 2
        self.rejected("stockfish_wdl.W")

    def test_untagged_match_needs_explicit_historical_replay(self):
        self.add_pair()
        self.summary["metadata"].pop("draw_rule_version", None)
        self.rejected("old draw rule")
        historical = verify.verify(self.path, allow_legacy_draw_rule=True)
        self.assertEqual(historical["draw_rule_version"], LEGACY)
        self.assertEqual(historical["draw_rule_label"], "old draw rule")

    def test_missing_pgn_game_fails_even_with_updated_digest(self):
        self.add_pair()
        self.write("stockfish_games.pgn", "")
        self.rejected("PGN/CSV games")

    def test_censoring_and_bounds_do_not_become_wdl_or_exact_scores(self):
        self.add_pair(censored=True, bound="LOWER")
        result = verify.verify(self.path)
        self.assertEqual(result["complete_pairs"], 0)
        self.assertEqual(result["run_status"], "PARTIAL")
        self.assertIsNone(self.summary["wilson_ci_95"]["win_rate"])
        self.write("stockfish_moves.csv", (self.directory / "stockfish_moves.csv").read_text().replace(",LOWER,False,", ",LOWER,True,"))
        self.rejected("per-ply completion")

    def test_false_option_settings_fail(self):
        self.add_pair()
        records = [json.loads(line) for line in (self.directory / "stockfish_options.jsonl").read_text().splitlines()]
        records[0]["protocol_cached_options"]["stockfish"]["Threads"] = 2
        self.write("stockfish_options.jsonl", "\n".join(json.dumps(row) for row in records))
        self.rejected("protocol cache Threads")

    def test_failed_export_is_explicit_and_never_a_successful_measurement(self):
        self.summary.update(status="FAILED", error="test failure", metadata={}, raw_files={},
                            perft_ok=None, invariant_status="FAILED", search_status="NOT_RUN",
                            ablation_summary={"status": "NOT_RUN"}, stockfish_wdl={"status": "NOT_RUN"})
        self.save()
        result = verify.verify(self.path)
        self.assertEqual(result["run_status"], "FAILED")
        self.assertIn("NOT_RUN", result["semantic_verification"])

    def test_nonfinite_duplicate_json_and_unsupported_schema_reject(self):
        for text in ('{"a":1,"a":2}', '{"a":NaN}'):
            with self.assertRaises(verify.VerificationError):
                verify.load_json(text)
        with self.assertRaisesRegex(verify.VerificationError, "unsupported schema"):
            verify.check_schema_document({"type": "string", "format": "unknown"})
        with self.assertRaisesRegex(verify.VerificationError, "only local"):
            verify.check_schema_document({"$ref": "https://example.invalid/schema"})

    def test_interval_changes_fail_independent_recalculation(self):
        self.add_pair()
        self.summary["wilson_ci_95"]["win_rate"]["low"] = .2
        self.rejected("Wilson win_rate.low")
        self.summary["wilson_ci_95"]["win_rate"] = audit.wilson(1, 2)
        self.summary["stockfish_wdl"]["pair_hoeffding_ci_95"]["half_width"] = .1
        self.rejected("Hoeffding half width")


if __name__ == "__main__":
    unittest.main()
