# Component boundaries

[Start here](START-HERE.md) · [Evidence](CLAIMS.md) · [Rules trace](RULES.md)

The table and copy-on-move trace below describe the retained Phase 0 control.
For the new playing path, see [Skua components, state and search invariants](SKUA-V1.md).
`skua.exe` uses `Position` → `Search` → `Evaluation`/`Transposition`; `Chess`
remains its FEN initialization/reference boundary and is not the search loop.

| Component | Job | When |
|---|---|---|
| [engine/](../engine/chess.ml) OCaml | Bitboards, move generation, later search and UCI | Runtime |
| [lang/](../lang/DESIGN.md) Kaoly 2 | English strategies, contracts and budgets compiled to OCaml. Design only | Build |
| [proofs/](../proofs/README.md) Rattle | Compare fast move generation with a slow spec. Plan only | Research |
| [oracle/](../oracle/README.md) | Independent legal moves via python-chess, later Gabriel’s Prolog bot | Test |
| [bench/](../bench/README.md) | Throughput, allocation, GC and memory. Later Elo vs Stockfish | Measurement |
| Kaoly 1 bridge (external, [pinned](https://github.com/gabe-maxxing/kaoly/tree/7bfd9c83070eb46a82b192a8b9a52b21aa0de6c5)) | Registry, typed pipelines and agent handoff | Build |

## Three paths through the same rules

**CHECKED** · [CLI](../engine/cli.ml) · [chess functions](../engine/chess.ml) · [fixtures](../test/perft.ml)

```text
of_fen → position → iter → generate → emit → make → checked
                                                   │ safe child
                             ┌─────────────────────┴───────────────┐
                         moves                                  perft
                     sort by UCI                       visit each child
                       ├─ legal                          depth 0 → 1
                       └─ divide → make again → perft by root move
```

The [bitboard signature](../engine/bitboard.ml) is the comparison boundary.
Both layouts use the same rules functor. Agreement between them cannot detect
a shared rules bug. That is why the [independent oracle](../oracle/compare)
and the published perft fixtures have separate roles.

Keep the reference copy-on-move behaviour available when comparing faster
state updates. Charge any new caches and tables to the same memory budget.
Keep the [external client smoke test](kaoly-smoke.md) separate from the engine.
