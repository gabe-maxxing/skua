"""Reconcile raw UCI moves, PGN and historical metadata without engine play."""

from draw_rule import actual_outcome
import csv, hashlib, json, io
from pathlib import Path
from collections import defaultdict
import chess.pgn
from pairs import save


def key(board):
    return " ".join(board.fen(en_passant="legal").split()[:4])


def digest(data):
    return hashlib.sha256(data).hexdigest()


def backfill(root):
    meta = json.loads((root / "summary.json").read_text())["metadata"]
    sf = meta["stockfish"]

    def records(name):
        with (root / name).open() as f:
            return list(csv.DictReader(f))

    rows = records("stockfish_games.csv")
    meta_rows = {r["game_id"]: r for r in rows}
    moves = defaultdict(list)
    for r in records("stockfish_moves.csv"):
        seq = moves[r["game_id"]]
        if int(r["played_ply"]) != len(seq) + 1:
            raise ValueError("move order")
        seq.append(r["move"])
    games = []
    raw = (root / "stockfish_games.pgn").read_bytes()
    for block in raw.split(b"[Event ")[1:]:
        data = b"[Event " + block
        game = chess.pgn.read_game(io.StringIO(data.decode()))
        h = game.headers
        gid = h["Round"]
        r = meta_rows.pop(gid)
        board = game.board()
        colour = "white" if h["White"] == meta["skua_uci"]["uci_name"] else "black"
        if (
            game.errors
            or board.fen(en_passant="fen") != r["fen"]
            or colour != r["skua_color"]
            or h["OpeningId"] != r["opening_id"]
            or h["PairId"] != r["pair_id"]
        ):
            raise ValueError(gid)
        seq = [m.uci() for m in game.mainline_moves()]
        if seq != moves.pop(gid) or len(seq) != int(r["played_plies"]):
            raise ValueError(gid)
        for m in seq:
            if actual_outcome(board) is not None:
                raise ValueError(f"{gid} continued after terminal position")
            board.push_uci(m)
        result = actual_outcome(board)
        if (
            not result
            or result.result() != h["Result"]
            or result.result() != r["result"]
            or result.termination.name != r["termination"]
        ):
            raise ValueError(gid)
        score = (
            0.5 if result.winner is None else int(result.winner == (colour == "white"))
        )
        if {1: "W", 0.5: "D", 0: "L"}[score] != r["skua_result"]:
            raise ValueError(gid)
        games.append(
            dict(
                run=h["RunLabel"],
                pair=int(h["PairId"]),
                opening=h["OpeningId"],
                fen=r["fen"],
                half=1 if colour == "white" else 2,
                colour=colour,
                result=result.result(),
                score=score,
                termination=result.termination.name,
                plies=len(seq),
                moves=seq,
                final=key(board),
                engine_sha256=meta["engine_sha256"],
                opponent_sha256=sf["sha256"],
                opponent_options=sf["options"],
                engine_options=meta["skua_uci"]["options_cuts"],
                limit=meta["match_budget"],
                threads=int(h["Threads"]),
                hash_mb=int(h["HashMB"]),
                host=meta["os"],
                pgn_sha256=digest(data),
            )
        )
    if moves or meta_rows or len(rows) != len(games):
        raise ValueError("unmatched evidence")
    return games


if __name__ == "__main__":
    root = Path(__file__).parent
    games = backfill(root / "out")
    r = save(root.parent / "night" / "baseline-actual", games)
    print(r)
    if r["raw_wdl"] != [0, 2, 98]:
        raise SystemExit("P2 mismatch")
