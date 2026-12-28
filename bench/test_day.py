import unittest, threading, tempfile, json
from pathlib import Path
from unittest.mock import patch
from day import ledger, commit_pair, run, load_pool
from day_game import choose
from mac_guard import Control
from backfill import digest
import chess, random
from draw_rules import CURRENT


class DayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.rows = load_pool("judge")[:35]
        self.options = dict(
            run="test", engine_sha256="a", opponent_sha256="b", mode="random", draw_rule=CURRENT
        )

    def fake(self, i, row, settings, cancel):
        return [
            dict(
                run="test",
                draw_rule=CURRENT,
                engine_sha256="a",
                opponent_sha256="b",
                opening=row["id"],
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
        games = self.fake(1, self.rows[0], None, None)
        for game in games:
            del game["draw_rule"]
        commit_pair(self.out / "00001.json.gz", games)
        settings_without_manifest = {k: v for k, v in self.options.items() if k != "draw_rule"}
        with self.assertRaisesRegex(ValueError, "old draw rule"):
            ledger(self.out, self.rows, settings_without_manifest)

    def test_resume_and_identity(self):
        # These deliberately synthetic records test scheduler ordering only.
        # Real-game terminal replay has independent counterexamples below.
        replay = patch("day.validate_game")
        replay.start()
        self.addCleanup(replay.stop)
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

    def test_current_ledger_rejects_old_rule_checkpoint(self):
        games = self.fake(1, self.rows[0], None, None)
        for game in games:
            del game["draw_rule"]
        commit_pair(self.out / "00001.json.gz", games)
        with self.assertRaisesRegex(ValueError, "old draw rule"):
            ledger(self.out, self.rows, dict(self.options, draw_rule=CURRENT))

    def test_fixed_public_size_does_not_stop_at_a_sequential_win(self):
        rows = [dict(id=str(i), fen=f"synthetic-{i}") for i in range(100)]
        settings = dict(self.options, mode="judge", fixed_pairs=100)
        for i, row in enumerate(rows, 1):
            games = self.fake(i, row, settings, None)
            for game in games:
                game["score"] = 1
            commit_pair(self.out / f"{i:05}.json.gz", games)
        with patch("day.validate_game"):
            games, scores, done = ledger(self.out, rows, settings)
        self.assertTrue(done)
        self.assertEqual((len(games), len(scores)), (200, 100))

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

    def test_reservation_rejects_relabelled_seen_positions(self):
        from judge import reserve
        file = self.out / "reserved"
        first = [dict(id="original", fen=chess.STARTING_FEN)]
        reserve(file, first, dict(run="first"), 1)
        alias = [dict(id="renamed", fen=chess.STARTING_FEN)]
        with self.assertRaisesRegex(ValueError, "insufficient unseen"):
            reserve(file, alias, dict(run="second"), 1)
