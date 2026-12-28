"""Synthetic unit inputs only; no rows here are benchmark evidence."""

import argparse
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import public_checks as public


def sample(index=0, **changes):
    row = dict(status="COMPLETE", fixture_id="O01", fen="fen", bestmove="e2e4",
               score_cp=17, score_mate=None, nodes=20000, nps_reported=100000,
               nps_play_wall=90000, depth=4, search_id=f"repeat:{index}")
    row.update(changes)
    return row


class PublicChecks(unittest.TestCase):
    def test_exact_frozen_corpus_and_jobs(self):
        fixtures = public.fixtures()
        self.assertEqual(len(fixtures), 50)
        self.assertEqual(fixtures[0]["id"], "O01")
        repeats, speeds = public.plan(fixtures)
        self.assertEqual((len(repeats), len(speeds)), (100, 50))
        self.assertEqual(len({j["search_id"] for j in repeats + speeds}), 150)
        self.assertEqual({j["fixture"]["id"] for j in repeats}, {"O01"})
        for job in repeats + speeds:
            self.assertEqual(job["variant"], "all_cuts")
            self.assertEqual(job["budget"], {"id": "nodes20000", "kind": "nodes", "value": 20000})

    def test_determinism_ignores_timing_but_detects_moves_scores_and_nodes(self):
        rows = [sample(i, nps_reported=10000+i, nps_play_wall=5000+i) for i in range(100)]
        value = public.repeat_summary(rows)
        self.assertEqual((value["unique_results"], value["runs_differing_from_first"]), (1, 0))
        for field, altered in [("bestmove", "d2d4"), ("score_cp", 18), ("nodes", 19999),
                               ("score_mate", 3)]:
            changed = [dict(r) for r in rows]
            changed[-1][field] = altered
            with self.subTest(field=field):
                result = public.repeat_summary(changed)
                self.assertEqual((result["unique_results"], result["runs_differing_from_first"]), (2, 1))
                self.assertEqual(result["status"], "DIFFERENT_RESULTS")

    def test_failed_or_missing_search_is_not_a_zero_difference_success(self):
        for rows in ([sample(i) for i in range(99)],
                     [sample(i) for i in range(99)] + [sample(99, status="TIMEOUT", nodes=None)]):
            result = public.repeat_summary(rows)
            self.assertNotEqual(result["status"], "PASS")
            self.assertEqual(result["expected_processes"], 100)

    def test_nps_keeps_reported_and_wall_measurements_separate(self):
        rows = [sample(i, nps_reported=100+i, nps_play_wall=50+i) for i in range(50)]
        result = public.speed_summary(rows)
        self.assertEqual(result["status"], "COMPLETE")
        self.assertEqual(result["reported"]["median"], 124.5)
        self.assertEqual(result["reported"]["slowest"], 100)
        self.assertEqual(result["play_wall"]["median"], 74.5)
        self.assertEqual(result["play_wall"]["slowest"], 50)
        rows[-1]["status"] = "ERROR"
        self.assertEqual(public.speed_summary(rows)["status"], "FAILED")

    def test_changed_binary_is_refused_before_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "engine"
            binary.write_bytes(b"first")
            fingerprint = public.audit.sha256_file(binary)
            binary.write_bytes(b"changed")
            with mock.patch.object(public.matrix, "search_once") as search:
                with self.assertRaisesRegex(ValueError, "binary changed"):
                    public.checked_search({}, argparse.Namespace(engine=binary), fingerprint)
                search.assert_not_called()

    def test_heap_requires_every_predeclared_position_and_preserves_nonzero(self):
        fixtures = [{"id": f"P{i}", "fen": f"fen{i}"} for i in range(50)]
        rows = [dict(id=f["id"], fen=f["fen"], nodes="20000", allocated_words="0",
                     words_per_node="0") for f in fixtures]
        rows[-1].update(allocated_words="8", words_per_node="0.0004")
        result = public.heap_summary(rows, fixtures)
        self.assertEqual(result["allocated_words"], 8)
        self.assertEqual(result["positions_with_allocation"], 1)
        self.assertEqual(result["words_per_node"], 8/1000000)
        with self.assertRaisesRegex(ValueError, "positions"):
            public.heap_summary(rows[:-1], fixtures)
        changed = [dict(r) for r in rows]
        changed[-1]["fen"] = "another"
        with self.assertRaisesRegex(ValueError, "position"):
            public.heap_summary(changed, fixtures)

    def test_output_is_never_overwritten_and_corrupt_evidence_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            public.new_output(out)
            raw = out / "raw.csv"
            raw.write_text("original\n")
            summary = {"schema": public.SCHEMA, "status": "COMPLETE",
                       "raw_sha256": {raw.name: public.audit.sha256_file(raw)}}
            (out / "summary.json").write_text(json.dumps(summary))
            with self.assertRaises(FileExistsError):
                public.new_output(out)
            self.assertEqual(public.check_saved(out)["status"], "COMPLETE")
            raw.write_text("altered\n")
            with self.assertRaisesRegex(ValueError, "checksum"):
                public.check_saved(out)


if __name__ == "__main__":
    unittest.main()
