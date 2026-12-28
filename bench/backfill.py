"""Reconcile raw UCI moves, PGN and historical metadata without engine play."""

import csv, hashlib, json, io
from pathlib import Path
from collections import defaultdict
import chess.pgn
from pairs import save
from draw_rules import CURRENT, LEGACY, adjudicate, resolve


def key(board):
    return " ".join(board.fen(en_passant="legal").split()[:4])


def digest(data):
    return hashlib.sha256(data).hexdigest()


def backfill(root, *, allow_legacy=False):
    meta = json.loads((root / "summary.json").read_text())["metadata"]
    policy = resolve(meta.get("draw_rule_version"), allow_legacy=allow_legacy)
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
            if adjudicate(board, policy) is not None:
                raise ValueError("move after terminal position")
            board.push_uci(m)
        result = adjudicate(board, policy)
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
                draw_rule=policy,
                history_origin="opening-fen",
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
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path(__file__).parent / "out")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--allow-legacy-draw-rule", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("refusing to overwrite historical evidence")
    games = backfill(args.input, allow_legacy=args.allow_legacy_draw_rule)
    r = save(args.output, games)
    print(r)
