# Plan A

Write a slow interpreter using a square array and explicit rule predicates.
Keep attack detection, castling paths and en passant independent of engine code.
Relate both states by piece placement, turn, rights, target and clocks.

Target theorem for each reachable position p and related bitboard state b
— decoding the legal moves of b gives exactly the spec moves of p, with
no duplicates. Prove separately that each transition preserves the relation.
Check promotions, discovered checks and attacked transit squares first.

Investigate isolated native routines before attempting the complete generator.
Account for compiler output, allocation and the OCaml runtime in the model.
A proof of one routine would cover only its stated assumptions.

[Snapshot and scope](https://github.com/gabe-maxxing/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56) — assume x86-64
Linux only. Rattle is a research preview. Trust its frontend. Proofs end at
a model of x86/Linux. Hardware and the running kernel remain outside that boundary.
No proof is claimed.
