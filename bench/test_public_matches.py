"""Synthetic unit inputs only; no match is executed by these tests."""

import argparse
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import chess
import public_matches as public
from draw_rules import CURRENT, LEGACY


class PublicMatchTests(unittest.TestCase):
    def test_sizes_are_fixed_before_play(self):
        self.assertEqual(public.suite_spec("champion"), ("judge", None, 200))
        for depth in range(2, 7):
            self.assertEqual(public.suite_spec(f"sf3-depth-{depth}"), ("sf3", depth, 100))
        for name in ("sf3-depth-1", "sf3-depth-7", "custom"):
            with self.assertRaises(ValueError):
                public.suite_spec(name)

    def test_unknown_power_blocks_before_engines_or_reservations(self):
        args = public.parser().parse_args(["--suite", "champion", "--engine", "missing-a",
            "--opponent", "missing-b", "--engine-source", "a"*40, "--output", "unused", "--run"])
        with (patch("public_matches.read", return_value={"ac": None}),
              patch("public_matches.prepare") as prepare, patch("public_matches.run") as run,
              patch("public_matches.reserve") as reserve):
            value, _, _ = public.preflight(args)
            self.assertEqual(value["status"], "BLOCKED")
            self.assertIn("mains power not verified", value["errors"])
            self.assertGreaterEqual(len(value["errors"]), 3)
            prepare.assert_not_called(); run.assert_not_called(); reserve.assert_not_called()

    def test_gate_requires_current_rule_and_accept(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "report.json"
            for record in ({"state": "ACCEPT", "draw_rule": LEGACY},
                           {"state": "PARKED", "draw_rule": CURRENT},
                           {"state": "ACCEPT"}):
                p.write_text(json.dumps(record))
                with self.assertRaises(ValueError):
                    public.gate(p)
            p.write_text(json.dumps({"state": "ACCEPT", "draw_rule": CURRENT, "pairs": 80}))
            self.assertEqual(public.gate(p)["sha256"], public.digest(p.read_bytes()))

    def test_pool_checksum_is_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "pool.tsv"
            p.write_text("split\tid\tfen\njudge\tA\t" + chess.STARTING_FEN + "\n")
            with self.assertRaises(OSError):
                public.load_pools([p])
            p.with_suffix(".sha256").write_text("0"*64)
            with self.assertRaisesRegex(ValueError, "checksum"):
                public.load_pools([p])
            p.with_suffix(".sha256").write_text(public.digest(p.read_bytes()))
            rows, pins = public.load_pools([p])
            self.assertEqual((len(rows), len(pins)), (1, 1))

    def test_preview_does_not_consume_or_relabel_seen_positions(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "reserved.json"
            row = dict(id="original", fen=chess.STARTING_FEN)
            before = json.dumps({"old": dict(identity={}, rows=[row])})
            p.write_text(before)
            with self.assertRaisesRegex(ValueError, "insufficient unseen"):
                public.preview(p, [dict(row, id="alias")], dict(run="new"), 1)
            self.assertEqual(p.read_text(), before)

    def test_resume_rejects_changed_identity_and_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "reserved.json"
            identity = dict(run="new", draw_rule=CURRENT, engine_sha256="a")
            rows = [dict(id="a", fen=chess.STARTING_FEN)]
            p.write_text(json.dumps({"new": dict(identity=identity, rows=rows)}))
            self.assertEqual(public.preview(p, rows, identity, 1), rows)
            with self.assertRaisesRegex(ValueError, "changed reservation"):
                public.preview(p, rows, dict(identity, engine_sha256="b"), 1)
            with self.assertRaisesRegex(ValueError, "changed reservation"):
                public.preview(p, rows, identity, 2)

    def test_cli_is_preflight_by_default_and_has_no_pair_override(self):
        argv = ["--suite", "champion", "--engine", "a", "--opponent", "b",
                "--engine-source", "a"*40, "--output", "out"]
        self.assertFalse(public.parser().parse_args(argv).run)
        with patch("sys.stderr", new=io.StringIO()), self.assertRaises(SystemExit):
            public.parser().parse_args(argv + ["--pairs", "2"])

    def test_run_flag_cannot_bypass_blocked_preflight(self):
        argv = ["--suite", "champion", "--engine", "a", "--opponent", "b",
                "--engine-source", "a"*40, "--output", "out", "--run"]
        with (patch("public_matches.preflight", return_value=({"status": "BLOCKED"}, {}, [])),
              patch("public_matches.prepare") as prepare, patch("public_matches.reserve") as reserve,
              patch("public_matches.run") as run, patch("sys.stdout", new=io.StringIO())):
            self.assertEqual(public.main(argv), 2)
            prepare.assert_not_called(); reserve.assert_not_called(); run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
