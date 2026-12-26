"""Engine-side UCI parameter file contract."""

import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

import chess.engine

ENGINE = Path(__file__).resolve().parents[1] / "_build/default/engine/skua.exe"


class GenomeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "weights file.txt"
        self.data = subprocess.check_output([ENGINE, "--genome-default"])
        self.file.write_bytes(self.data)

    def send(self, data):
        self.file.write_bytes(data)
        return subprocess.run(
            [ENGINE],
            input=f"uci\nsetoption name GenomeFile value {self.file}\nisready\nquit\n",
            text=True,
            capture_output=True,
            timeout=10,
        )

    def test_good_and_identity(self):
        result = self.send(self.data)
        self.assertEqual(result.returncode, 0)
        self.assertIn(
            "option name GenomeFile type string default <empty>", result.stdout
        )
        self.assertIn(
            f"info string genome {len(self.data.splitlines())-1} {hashlib.md5(self.data).hexdigest()}",
            result.stdout,
        )

    def test_strict(self):
        lines = self.data.splitlines(keepends=True)
        for data in [
            b"",
            b"bad\n" + b"".join(lines[1:]),
            self.data + b"\n",
            self.data + b"#comment\n",
            self.data.replace(b"pawn\t", b"unknown\t", 1),
            b"".join(lines[:-1]),
            b"".join([lines[0], lines[1], lines[1], *lines[3:]]),
            b"".join([lines[0], lines[2], lines[1], *lines[3:]]),
            *[
                self.data.replace(b"\t100\n", b"\t" + v + b"\n", 1)
                for v in [b"2.0", b"1_0", b"0x64", b"1 ", b"999999999999999999999999"]
            ],
        ]:
            r = self.send(data)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("info string genome error", r.stdout)
            self.assertNotIn("readyok", r.stdout)

    def test_change_and_reset(self):
        b = chess.Board("7k/8/8/8/8/8/P7/K7 w - - 0 1")
        with chess.engine.SimpleEngine.popen_uci(str(ENGINE), timeout=10) as e:

            def score():
                return (
                    e.analyse(b, chess.engine.Limit(depth=1))["score"].white().score()
                )

            before = score()
            self.file.write_bytes(self.data.replace(b"pawn\t100\n", b"pawn\t125\n"))
            e.configure({"GenomeFile": str(self.file)})
            self.assertEqual(score() - before, 25)
            e.configure({"GenomeFile": "<empty>"})
            self.assertEqual(score(), before)

    def test_refuse_while_busy(self):
        r = subprocess.run(
            [ENGINE],
            input=f"go infinite\nsetoption name GenomeFile value {self.file}\nquit\n",
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("info string genome error busy", r.stdout)
