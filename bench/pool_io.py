"""Read checksum-pinned judging pools; reject reused IDs and positions."""

import csv
import io
import chess
from backfill import digest, key
from draw_rules import adjudicate
import run_audit as audit


def load_pools(paths):
    rows, pins, ids, positions = [], [], set(), set()
    for path in paths:
        data = path.read_bytes()
        expected = path.with_suffix(".sha256").read_text().split()[0]
        if digest(data) != expected:
            raise ValueError("opening pool checksum mismatch: " + path.name)
        pins.append(dict(file=audit.relative_name(path), sha256=expected))
        for row in csv.DictReader(io.StringIO(data.decode()), delimiter="\t"):
            if row["split"] != "judge":
                continue
            board = chess.Board(row["fen"])
            canonical = key(board)
            if not board.is_valid() or adjudicate(board) is not None:
                raise ValueError("invalid or terminal judging opening")
            if row["id"] in ids or canonical in positions:
                raise ValueError("duplicate judging opening across pools")
            ids.add(row["id"]); positions.add(canonical)
            rows.append(row)
    return rows, pins

