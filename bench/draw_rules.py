"""Versioned benchmark adjudication, independent of engine evaluations.

CURRENT ends only on a terminal position already on the board. A move which
could make a draw is still the engine's choice. Legacy adjudication is available
only for explicitly labelled historical replay, never for a new match.
"""

import io
import chess
import chess.pgn

CURRENT = "skua.actual-draw.v1"
LEGACY = "legacy.claimable-draw.v0"
DESCRIPTION = "Actual third occurrence or 100 halfmoves reached; mate, stalemate and insufficient material take precedence. No prospective claims."


def resolve(recorded, *, allow_legacy=False):
    value = LEGACY if recorded is None else recorded
    if value == CURRENT or (allow_legacy and value == LEGACY):
        return value
    if value == LEGACY:
        raise ValueError("old draw rule: historical replay needs explicit allow_legacy")
    raise ValueError("unknown draw rule")


def adjudicate(board, policy=CURRENT):
    if policy == LEGACY:
        return board.outcome(claim_draw=True)
    resolve(policy)
    if board.is_checkmate():
        return chess.Outcome(chess.Termination.CHECKMATE, not board.turn)
    if board.is_stalemate():
        return chess.Outcome(chess.Termination.STALEMATE, None)
    if board.is_insufficient_material():
        return chess.Outcome(chess.Termination.INSUFFICIENT_MATERIAL, None)
    if board.is_repetition(3):
        return chess.Outcome(chess.Termination.THREEFOLD_REPETITION, None)
    if board.is_fifty_moves():
        return chess.Outcome(chess.Termination.FIFTY_MOVES, None)
    return None


def opening_board(row):
    """Use a verified supplied prefix, otherwise explicitly start at the FEN."""
    if "prefix" not in row:
        return chess.Board(row["fen"]), "opening-fen", []
    prefix = row["prefix"].split() if isinstance(row["prefix"], str) else row["prefix"]
    if not isinstance(prefix, list):
        raise ValueError("invalid opening prefix")
    board = chess.Board()
    for move in prefix:
        if adjudicate(board) is not None:
            raise ValueError("terminal position in opening prefix")
        board.push_uci(move)
    expected = chess.Board(row["fen"])
    if board.fen(en_passant="fen") != expected.fen(en_passant="fen"):
        raise ValueError("opening prefix/FEN mismatch")
    return board, "startpos", prefix


def validate_game(record, row):
    """Replay a current-policy checkpoint before it can count on resume."""
    resolve(record.get("draw_rule"))
    board, origin, prefix = opening_board(row)
    if record.get("history_origin") != origin or record.get("opening_prefix") != prefix:
        raise ValueError("changed checkpoint history")
    for move in record["moves"]:
        if adjudicate(board) is not None:
            raise ValueError("checkpoint continued after terminal position")
        board.push_uci(move)
    outcome = adjudicate(board)
    if outcome is None:
        raise ValueError("checkpoint is not terminal under actual draw rule")
    score = 0.5 if outcome.winner is None else int(outcome.winner == (record["colour"] == "white"))
    final = " ".join(board.fen(en_passant="legal").split()[:4])
    if (outcome.result(), outcome.termination.name, score, len(record["moves"]), final) != (
            record["result"], record["termination"], record["score"], record["plies"], record["final"]):
        raise ValueError("checkpoint result disagrees with replay")
    stream = io.StringIO(record["pgn"])
    game = chess.pgn.read_game(stream)
    expected_root = chess.Board() if origin == "startpos" else chess.Board(row["fen"])
    if (game is None or game.errors or game.headers.get("DrawRule") != CURRENT
            or game.headers.get("Result") != outcome.result()
            or game.headers.get("Termination") != outcome.termination.name
            or game.board().fen() != expected_root.fen()
            or [m.uci() for m in game.mainline_moves()] != prefix + record["moves"]
            or chess.pgn.read_game(stream) is not None):
        raise ValueError("checkpoint PGN disagrees with replay")
