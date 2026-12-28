"""One independently replayable pair. Only UCI move and budget data leave the opponent."""

from contextlib import ExitStack
from pathlib import Path
import chess.engine, chess.pgn
import random, platform
from backfill import digest, key
from draw_rules import CURRENT, adjudicate, opening_board, resolve

SKUA = dict(Threads=1, Hash=16, EnableNMP=True, EnableLMR=True, EnableFutility=True)
SF3 = {"Threads": 1, "Hash": 16, "Skill Level": 20, "OwnBook": False}
SF3_SHA = "e4e938499ca8bcb538e1ab93bb6e4f73a418f5ad1bd776b9716609d5e9d0f6fe"


def launch(stack, path, options, expected_sha=None):
    if expected_sha is not None and digest(Path(path).read_bytes()) != expected_sha:
        raise ValueError("engine binary SHA changed before launch")
    e = stack.enter_context(
        chess.engine.SimpleEngine.popen_uci(str(Path(path).resolve()), timeout=15)
    )
    e.configure(options)
    return e


def check_depth(path, d):
    if digest(Path(path).read_bytes()) != SF3_SHA:
        raise ValueError("unexpected Stockfish 3 build")
    values = []
    for _ in range(2):
        with ExitStack() as stack:
            e = launch(stack, path, SF3, expected_sha=SF3_SHA)
            if e.id.get("name") != "Stockfish 3 64bit":
                raise ValueError(e.id)
            r = e.play(
                chess.Board(), chess.engine.Limit(depth=d), info=chess.engine.INFO_BASIC
            )
            values.append([r.move.uci(), r.info["nodes"], r.info["depth"]])
    if values[0] != values[1] or values[0][-1] != d:
        raise ValueError(values)
    return values


def choose(board, mode, rng):
    moves = sorted(board.legal_moves, key=lambda m: m.uci())
    if mode == "random":
        return rng.choice(moves)
    if mode != "material":
        raise ValueError(mode)

    def gain(m):
        victim = 1 if board.is_en_passant(m) else board.piece_type_at(m.to_square) or 0
        return (0, 100, 320, 330, 500, 900)[victim] + (
            0 if not m.promotion else (0, 0, 220, 230, 400, 800)[m.promotion]
        )

    return max(moves, key=gain)


def one_game(index, black, row, settings, cancel):
    mode = settings["mode"]
    depth = settings["depth"]
    resolve(settings.get("draw_rule", CURRENT))
    board, history_origin, opening_prefix = opening_board(row)
    rng = random.Random(20261226 + index)
    moves = []
    nodes = []
    with ExitStack() as stack:
        engines = [launch(stack, settings["engine"], SKUA, expected_sha=settings["engine_sha256"])]
        if mode in ("sf3", "judge"):
            engines.append(
                launch(stack, settings["opponent"], SF3 if mode == "sf3" else SKUA,
                       expected_sha=settings["opponent_sha256"])
            )
        while not (outcome := adjudicate(board)):
            if cancel.is_set():
                return None
            side = int(board.turn == chess.BLACK) ^ black
            if side == 1 and len(engines) == 1:
                m = choose(board, mode, rng)
                nodes.append(None)
            else:
                # Preserve the board's complete UCI history from the supplied opening.
                fixed = side == 1 and mode == "sf3"
                limit = (
                    chess.engine.Limit(depth=depth)
                    if fixed
                    else chess.engine.Limit(nodes=20000)
                )
                result = engines[side].play(
                    board, limit, game=index, info=chess.engine.INFO_BASIC
                )
                m = result.move
                if not fixed and result.info["nodes"] > 20000:
                    raise ValueError("node limit exceeded")
                if fixed and result.info["depth"] > depth:
                    raise ValueError("depth exceeded")
                nodes.append(result.info["nodes"])
            if m not in board.legal_moves:
                raise ValueError("illegal move")
            moves.append(m.uci())
            board.push(m)
    colour = "black" if black else "white"
    score = 0.5 if outcome.winner is None else int(outcome.winner == bool(1 - black))
    game = chess.pgn.Game.from_board(board)
    names = ["Skua", mode]
    game.headers.update(
        Event=settings["run"],
        Round=f"{index}.{black+1}",
        White=names[black],
        Black=names[1 - black],
        Result=outcome.result(),
        Termination=outcome.termination.name,
        OpeningId=row["id"],
        DrawRule=CURRENT,
        OpeningPly=str(len(opening_prefix)),
    )
    pgn = str(game) + "\n\n"
    return dict(
        run=settings["run"],
        draw_rule=CURRENT,
        history_origin=history_origin,
        opening_prefix=opening_prefix,
        pair=index,
        half=black + 1,
        colour=colour,
        opening=row["id"],
        fen=row["fen"],
        result=outcome.result(),
        score=score,
        termination=outcome.termination.name,
        plies=len(moves),
        moves=moves,
        nodes=nodes,
        final=key(board),
        engine_sha256=settings["engine_sha256"],
        opponent_sha256=settings["opponent_sha256"],
        engine_options=SKUA,
        opponent_options=(
            SF3
            if mode == "sf3"
            else SKUA if mode == "judge" else {"mode": mode, "seed": 20261226 + index}
        ),
        limit={"nodes": 20000, "opponent_depth": depth},
        threads=1,
        hash_mb=16,
        host=platform.system() + "-" + platform.machine(),
        pgn_sha256=digest(pgn.encode()),
        pgn=pgn,
    )


def play_pair(i, row, settings, cancel):
    games = []
    for black in (0, 1):
        if cancel.is_set():
            return None
        game = one_game(i, black, row, settings, cancel)
        if game is None:
            return None
        games.append(game)
    return games
