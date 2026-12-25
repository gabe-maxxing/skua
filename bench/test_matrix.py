#!/usr/bin/env python3
"""Finite matrix/configuration checks. Synthetic rows stay inside these tests."""

import argparse
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import run_matrix as matrix


def sample(variant="baseline", *, nodes=100, depth=4, move="e2e4", cp=10, mate=None,
           status="COMPLETE", fixture_id="A01"):
    args = argparse.Namespace(hash_mb=16, threads=1, seed=7)
    job = {"fixture": {"id": fixture_id, "category": "unit test", "fen": "same"},
           "budget": {"id": "depth4", "kind": "depth", "value": 4},
           "variant": variant, "order": 1, "search_id": f"depth4:{fixture_id}:{variant}"}
    row = matrix.empty_row(job, args)
    row.update(status=status, completed_iteration=depth > 0 if depth is not None else None, depth=depth, nodes=nodes,
               bestmove=move, score_cp=cp, score_mate=mate, nps_reported=1000,
               nps_play_wall=900, qnodes=50, nmp_cuts=0)
    return row


class MatrixConfigurationTests(unittest.TestCase):
    def test_exact_default_budget_and_variant_matrix(self):
        limits = matrix.budgets([4, 5], 20000)
        self.assertEqual([x["id"] for x in limits], ["depth4", "depth5", "nodes20000"])
        enabled = {name: [key for key, value in matrix.options(name, 16, 1).items()
                          if key.startswith("Enable") and value] for name in matrix.VARIANTS}
        self.assertEqual(enabled, {"baseline": [], "nmp_only": ["EnableNMP"],
            "lmr_only": ["EnableLMR"], "futility_only": ["EnableFutility"],
            "all_cuts": ["EnableNMP", "EnableLMR", "EnableFutility"]})
        for depths, nodes in [([], 1), ([4, 4], 1), ([0], 1), ([125], 1), ([4], 0)]:
            with self.assertRaises(ValueError):
                matrix.budgets(depths, nodes)
        with self.assertRaises(ValueError):
            matrix.options("baseline", 16, 2)

    def test_full_corpus_schedule_is_unique_complete_and_seeded(self):
        fixtures = matrix.audit.read_epd(matrix.ROOT / "bench/ablation.epd", 20, 50)
        self.assertEqual(len(fixtures), 32)
        limits = matrix.budgets([4, 5], 20000)
        first = matrix.plan(fixtures, limits, 20261225)
        self.assertEqual(first, matrix.plan(fixtures, limits, 20261225))
        self.assertNotEqual(first, matrix.plan(fixtures, limits, 20261226))
        self.assertEqual(len(first), 480)
        self.assertEqual(len({j["search_id"] for j in first}), 480)
        for limit in limits:
            for fixture in fixtures:
                chosen = [j["variant"] for j in first
                          if j["budget"] == limit and j["fixture"] == fixture]
                self.assertEqual(set(chosen), set(matrix.VARIANTS))
                self.assertEqual(len(chosen), 5)

    def test_absent_counters_are_null_and_known_values_are_parsed(self):
        self.assertTrue(all(v is None for v in matrix.parsed_counters("").values()))
        parsed = matrix.parsed_counters("qnodes=14 nmp_cuts=0 lmr_searches=7 aborted=true")
        self.assertEqual(parsed["qnodes"], 14)
        self.assertEqual(parsed["nmp_cuts"], 0)
        self.assertEqual(parsed["lmr_searches"], 7)
        self.assertTrue(parsed["aborted_reported"])
        self.assertIsNone(parsed["futility_skips"])
        self.assertIsNone(matrix.parsed_counters("fake_qnodes=999")["qnodes"])


class MatrixAggregationTests(unittest.TestCase):
    def test_paired_differences_stability_and_group_statistics(self):
        rows = [sample(nodes=100), sample("nmp_only", nodes=80),
                sample(nodes=200, fixture_id="A02"),
                sample("nmp_only", nodes=230, depth=5, move="d2d4", cp=25, fixture_id="A02")]
        pairs = matrix.comparisons(rows)
        self.assertEqual([p["delta_nodes"] for p in pairs], [-20, 30])
        self.assertEqual([p["score_diff_cp"] for p in pairs], [0, 15])
        self.assertEqual([p["bestmove_stable"] for p in pairs], [True, False])
        self.assertEqual([p["same_completed_depth"] for p in pairs], [True, False])
        groups = matrix.aggregate(rows, pairs, [{"id": "depth4"}])
        nmp = next(g for g in groups if g["variant"] == "nmp_only")
        self.assertEqual(nmp["total_nodes"], 310)
        self.assertEqual(nmp["delta_nodes"], {"n": 2, "mean": 5, "median": 5.0})
        self.assertEqual(nmp["bestmove_changes"], 1)
        self.assertEqual(nmp["same_depth_bestmove_changes"], 0)
        self.assertEqual(nmp["completed_depth_mismatches"], 1)
        self.assertEqual(nmp["cut_counter_totals"]["nmp_cuts"], {"observations": 2, "total": 0})
        self.assertEqual(nmp["cut_counter_totals"]["futility_skips"], {"observations": 0, "total": None})

    def test_fallbacks_and_timeouts_do_not_become_score_comparisons(self):
        fallback = sample("nmp_only", nodes=1, depth=0, status="INCOMPLETE")
        failure = sample("lmr_only", nodes=None, depth=None, status="TIMEOUT")
        pairs = matrix.comparisons([sample(), fallback, failure])
        self.assertEqual(pairs[0]["status"], "INCOMPLETE")
        self.assertEqual(pairs[0]["delta_nodes"], -99)
        self.assertIsNone(pairs[0]["bestmove_stable"])
        self.assertIsNone(pairs[0]["score_diff_cp"])
        self.assertEqual(pairs[1]["status"], "UNAVAILABLE")
        self.assertIsNone(pairs[1]["delta_nodes"])
        groups = matrix.aggregate([sample(), fallback, failure], pairs, [{"id": "depth4"}])
        timed_out = next(g for g in groups if g["variant"] == "lmr_only")
        self.assertIsNone(timed_out["total_nodes"])
        self.assertEqual(timed_out["nodes"]["n"], 0)
        self.assertEqual(timed_out["search_status_counts"]["TIMEOUT"], 1)

    def test_mate_scores_keep_their_own_type(self):
        pairs = matrix.comparisons([sample(cp=None, mate=3),
                                    sample("nmp_only", cp=None, mate=3),
                                    sample("lmr_only", cp=29995, mate=None)])
        self.assertTrue(pairs[0]["score_stable"])
        self.assertIsNone(pairs[0]["score_diff_cp"])
        self.assertFalse(pairs[1]["score_stable"])
        self.assertIsNone(pairs[1]["score_diff_cp"])

    def test_duplicate_identity_or_mismatched_configuration_fails(self):
        with self.assertRaises(matrix.audit.AuditError):
            matrix.comparisons([sample(), sample()])
        altered = sample("nmp_only")
        altered["hash_mb"] = 32
        with self.assertRaises(matrix.audit.AuditError):
            matrix.comparisons([sample(), altered])


class MatrixProtocolTests(unittest.TestCase):
    def test_reported_and_wall_nps_are_separate_and_pv_is_checked(self):
        chess = matrix.audit.require_oracle()
        board = chess.Board()
        move = chess.Move.from_uci("e2e4")
        info = {"depth": 4, "nodes": 100, "nps": 9000, "time": .011,
                "score": chess.engine.PovScore(chess.engine.Cp(20), chess.WHITE),
                "pv": [move, chess.Move.from_uci("e7e5")], "string": "nmp_cuts=3"}
        value = matrix.measured_result(info, board, move, .1, {"kind": "depth", "value": 4})
        self.assertEqual(value["nps_reported"], 9000)
        self.assertEqual(value["nps_play_wall"], 1000)
        self.assertEqual(value["play_elapsed_ms"], 100)
        self.assertEqual(value["engine_time_ms"], 11)
        self.assertEqual(value["pv"], "e2e4 e7e5")
        self.assertEqual(value["nmp_cuts"], 3)
        with self.assertRaises(matrix.audit.AuditError):
            matrix.measured_result({**info, "pv": [move, move]}, board, move, .1, {"kind": "depth", "value": 4})
        with self.assertRaises(matrix.audit.AuditError):
            matrix.measured_result(info, board, move, .1, {"kind": "nodes", "value": 99})

    def test_timeout_remains_explicit_with_no_invented_nodes(self):
        fixture = matrix.audit.read_epd(matrix.ROOT / "bench/ablation.epd", 20, 50)[0]
        job = matrix.plan([fixture], [{"id": "depth4", "kind": "depth", "value": 4}], 7)[0]
        args = argparse.Namespace(engine=Path("unit-test-only"), timeout=.01, hash_mb=16, threads=1, seed=7)
        chess = matrix.audit.require_oracle()
        with mock.patch.object(chess.engine.SimpleEngine, "popen_uci", side_effect=TimeoutError("unit timeout")):
            result = matrix.search_once(job, args)
        self.assertEqual(result["status"], "TIMEOUT")
        self.assertIsNone(result["nodes"])
        self.assertIsNone(result["score_cp"])
        self.assertIsNone(result["nps_reported"])
        self.assertGreaterEqual(result["process_elapsed_ms"], 0)

    def test_gate_failure_prevents_search_and_keeps_unrun_rows(self):
        with tempfile.TemporaryDirectory(dir=matrix.ROOT / "_build") as directory:
            output = Path(directory)
            with mock.patch.object(matrix.audit, "run_invariants", side_effect=matrix.audit.AuditError("unit gate failure")), \
                 mock.patch.object(matrix, "search_once") as search, contextlib.redirect_stdout(io.StringIO()), \
                 contextlib.redirect_stderr(io.StringIO()):
                code = matrix.main(["--output", str(output), "--fixture-ids", "A01"])
            self.assertEqual(code, 1)
            search.assert_not_called()
            result = json.loads((output / "matrix_summary.json").read_text())
            self.assertEqual(result["status"], "FAILED")
            self.assertEqual(result["planned_searches"], 15)
            self.assertEqual(result["search_status_counts"]["NOT_RUN"], 15)
            self.assertEqual(result["comparison_rows"], 12)
            self.assertIn("sha256", result["raw_files"]["matrix_searches.csv"])

    def test_existing_evidence_is_preserved_byte_for_byte_before_preflight(self):
        with tempfile.TemporaryDirectory(dir=matrix.ROOT / "_build") as directory:
            output = Path(directory)
            originals = {"matrix_summary.json": b'{"previous_measurement":123}\n',
                         "matrix_searches.csv": b"search_id,nodes\nprevious,123\n",
                         "invariants.json": b'{"previous_gate":true}\n',
                         "keep.txt": b"unowned file\x00\xff\n"}
            for name, data in originals.items():
                (output / name).write_bytes(data)
            dangling = output / "paired_comparisons.csv"
            dangling.symlink_to("missing-previous-comparisons.csv")
            names_before = {path.name for path in output.iterdir()}
            with mock.patch.object(matrix.audit, "require_oracle",
                                   side_effect=AssertionError("preflight must not start")) as preflight, \
                 contextlib.redirect_stderr(io.StringIO()) as errors:
                code = matrix.main(["--output", str(output)])
            self.assertEqual(code, 2)
            preflight.assert_not_called()
            self.assertIn("--replace-output", errors.getvalue())
            self.assertEqual({path.name for path in output.iterdir()}, names_before)
            for name, data in originals.items():
                self.assertEqual((output / name).read_bytes(), data)
            self.assertTrue(dangling.is_symlink())
            self.assertEqual(dangling.readlink(), Path("missing-previous-comparisons.csv"))


if __name__ == "__main__":
    unittest.main()
