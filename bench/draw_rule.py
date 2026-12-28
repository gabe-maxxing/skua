"""Automatic adjudication on the played position, never on a possible reply."""

POLICY = "actual-position-v1"


def actual_outcome(board):
    import chess

    terminal = board.outcome(claim_draw=False)
    if terminal is not None:
        return terminal
    if board.is_fifty_moves():
        return chess.Outcome(chess.Termination.FIFTY_MOVES, None)
    if board.is_repetition(3):
        return chess.Outcome(chess.Termination.THREEFOLD_REPETITION, None)
    return None
