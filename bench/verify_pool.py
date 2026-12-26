"""Independently replay and check all generated opening positions."""

from pathlib import Path
import csv, hashlib, sys
import chess


def verify(path):
    seen = set()
    counts = {}
    with path.open() as f:
        for row in csv.DictReader(f, delimiter="\t"):
            b = chess.Board()
            for m in row["prefix"].split():
                b.push_uci(m)
            if (
                b.fen(en_passant="fen") != row["fen"]
                or b.is_check()
                or b.is_game_over(claim_draw=True)
                or abs(int(row["cp"])) > 100
            ):
                raise ValueError(row)
            for move in b.legal_moves:
                if b.gives_check(move):
                    b.push(move)
                    if b.is_checkmate():
                        raise ValueError(row)
                    b.pop()
            key = " ".join(b.fen().split()[:4])
            if key in seen:
                raise ValueError("duplicate")
            seen.add(key)
            group = (row["split"], b.turn)
            counts[group] = counts.get(group, 0) + 1
    if len(seen) < 2000 or len(counts) != 4:
        raise ValueError(counts)
    print(counts, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
