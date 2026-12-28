import unittest, threading, tempfile, json
from pathlib import Path
from unittest.mock import patch
from day import ledger, commit_pair, run
from day_game import choose
from draw_rule import POLICY
from mac_guard import Control
from backfill import digest
import chess, random


class DayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.rows = [
            dict(id=str(i), fen=chess.STARTING_FEN.replace(" w ", " w ") + str(i))
            for i in range(35)
        ]
        self.options = dict(
            run="test", engine_sha256="a", opponent_sha256="b", mode="random"
        )

    def fake(self, i, row, settings, cancel):
        return [
            dict(
                run="test",
                engine_sha256="a",
                opponent_sha256="b",
                opening=row["id"],
                draw_policy=POLICY,
                pair=i,
                fen=row["fen"],
                half=k + 1,
                colour=c,
                score=0.5,
                final=str(i),
                pgn="abc",
                pgn_sha256=digest(b"abc"),
            )
            for k, c in enumerate(("white", "black"))
        ]

    def test_legacy_pair_without_manifest_is_refused(self):
        pair = self.fake(1, self.rows[0], None, None)
        for g in pair:
            del g["draw_policy"]
        commit_pair(self.out / "00001.json.gz", pair)
        with self.assertRaisesRegex(ValueError, "draw policy"):
            ledger(self.out, self.rows, self.options)

    def test_resume_and_identity(self):
        for i, r in enumerate(self.rows):
            r["fen"] = f"fen{i} w - - 0 1"
        for i in (2, 1, 4):
            commit_pair(
                self.out / f"{i:05}.json.gz", self.fake(i, self.rows[i - 1], None, None)
            )
        self.assertEqual(len(ledger(self.out, self.rows, self.options)[1]), 2)
        with self.assertRaisesRegex(ValueError, "changed engine"):
            ledger(self.out, self.rows, dict(self.options, engine_sha256="changed"))
        x = dict(heat="nominal", temp=27, ac=True, charge=100, mem=50, disk=30, swap=0)
        with patch("day.read", return_value=x), patch("day.status"), patch(
            "day.subprocess.Popen"
        ), patch("day.play_pair", side_effect=self.fake) as play:
            result = run(self.out, self.rows, self.options, Control(), 5)
            self.assertEqual(result["pairs"], 25)
            self.assertFalse({1, 2, 4} & {a.args[0] for a in play.call_args_list})
            with self.assertRaisesRegex(ValueError, "incompatible"):
                run(
                    self.out,
                    self.rows,
                    dict(self.options, opponent_sha256="changed"),
                    Control(),
                    5,
                )

    def test_toy_opponents(self):
        b = chess.Board()
        for m in ["e2e4", "d7d5"]:
            b.push_uci(m)
        self.assertEqual(choose(b, "material", None).uci(), "e4d5")
        self.assertEqual(
            choose(b, "random", random.Random(1)), choose(b, "random", random.Random(1))
        )

    def test_judging_sets(self):
        from judge import reserve, retire

        file = self.out / "reserved"
        trial = dict(run="patch", engine_sha256="a")
        first = reserve(file, self.rows, trial, 10)
        self.assertEqual(reserve(file, self.rows, trial, 10), first)
        with self.assertRaises(ValueError):
            reserve(file, self.rows, dict(trial, engine_sha256="b"), 10)
        second = reserve(file, self.rows, dict(run="second"), 10)
        self.assertFalse({x["id"] for x in first} & {x["id"] for x in second})
        retire(self.out / "train", first, "patch")
        self.assertEqual(len(json.loads((self.out / "train").read_text())["patch"]), 10)
