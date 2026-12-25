# Tracing a legal move

This page traces the retained Phase 0 copy-on-move control. The mutable playing
kernel and its undo/hash invariants are documented in [Skua v1.0](SKUA-V1.md).

[Start here](START-HERE.md) · [Oracle walkthrough](../oracle/README.md) · [Proof targets](../proofs/CONTRACTS.md)

## Read the position

**CHECKED** · [FEN and coordinates](../engine/chess.ml#L1-L149) · [Round trips and transitions](../test/perft.ml)

Use six space-separated FEN fields in one quoted argument. Give piece placement
from rank 8 to rank 1, side to move, castling rights, en passant target,
halfmove clock and fullmove number. Supply a reachable position. The parser
checks selected invariants, including one king per side, without replaying history.
After `e2e4` from the start, the serialized target is `e3` even with no capturer.

**CHECKED** · [Bitboard layouts](../engine/bitboard.ml) · [Both test instances](../test/perft.ml)

Square index = `8 * rank + file`, both zero-based. The twelve masks follow
`PNBRQKpnbrqk`. White starts at index 0 and Black at 6. Square a1 is bit 0.
For h8, inspect bit 63 in `Boxed` or the second integer in `Split`.

## Follow one candidate

**CHECKED** · [Move generation](../engine/chess.ml#L151-L295) · [Fixtures](../oracle/corpus.fen) · [Checks](CLAIMS.md)

1. `iter` scans the board. `generate` follows piece geometry. `step` checks both coordinates before flattening them.
2. `castle` checks rights, rook, empty path and attacks on the starting and transit squares. The final square goes through `emit`.
3. `emit` calls `make` on a candidate. The child gets a copied board array, updated rights, target, clocks and the opposite side to move. `unmake` returns the saved parent.
4. `checked child c` tests the **moving** side's king after all changes. Only surviving children reach the visitor.

## A pinned piece still attacks

[FIDE articles 3.1.3 and 3.9](https://handbook.fide.com/chapter/E012023) define the distinction.
In this example the white rook on e1 pins the black knight on e7 against the king on e8.
The knight still attacks g6. Defining attacks via legal moves would let the white king walk into check.

```sh
fen='4k3/4n3/8/6K1/8/8/8/4R3 w - - 0 1'
oracle/legal "$fen"
oracle/python-chess "$fen"
```

**CHECKED** · Both commands above omit `g5g6`. Trace [`attacked`](../engine/chess.ml#L154-L179) from g6 back to e7.
