# Plan A · Verify move generation

[Start here](../docs/START-HERE.md) · [Contracts](CONTRACTS.md) · [Toolchains](TOOLCHAINS.md)

**CHECKED** — [perft tests](../test/perft.ml) exercise both representations on
selected positions. The [toggle check](TOGGLE-CHECK.md) examines a finite sample.
The following theorem remains a research target.

## The rules theorem

For every reachable orthodox chess position and related engine state, require
the decoded engine list to contain each legal move of the reference interpreter
exactly once. Applying any such move must produce related successors.

1. Write a slow interpreter over an array of squares. Review its predicates
   against [FIDE Article 3](https://handbook.fide.com/chapter/E012023).
   Keep attack detection, castling paths and en passant independent of
   [the engine](../engine/chess.ml). Shared mistakes would survive comparison.
2. Relate the initial states by piece placement, turn, rights, target and clocks.
   State the counter bounds. Establish the [bitboard contract](CONTRACTS.md)
   for each representation before relying on it in attack generation.
3. Prove agreement on attacks and transitions. Use induction on legal move
   sequences to carry the state relation forward. Check the promotion piece
   when comparing moves. Equal perft totals can hide a missing and an extra move.

## Review boundary

Exclude arbitrary FEN reachability, draw adjudication, timing and playing strength.
Review the written rules independently even after a successful proof replay.
Record the exact object covered in the [claims ledger](../docs/CLAIMS.md).
A theorem about a reference model leaves the OCaml implementation open.

The [Rattle research preview](TOOLCHAINS.md) is limited to x86-64 Linux.
It trusts the frontend and its proofs end at a model of x86/Linux. Review the
separate OCaml correspondence problem before attributing any result to Algorab.
