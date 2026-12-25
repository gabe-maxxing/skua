# Skua v1.0 implementation and review boundary

Base: `632765e29492f369711d1329c5af9153d4270dbe`.
Branch: `feat/skua-v1-bench`. Source and generated-report commits are separate;
`metadata.git_commit` in the report identifies the measured source revision.

## Components

| File / entrypoint | Implemented role | Boundary |
|---|---|---|
| `engine/chess.ml`: `Chess.Default`, `Chess.Pair` | Original copy-on-move legal moves, perft and divide | Preserved exhaustive control, excluded from playing search |
| `engine/position.ml`: `make`, `unmake`, `generate` | Mutable mailbox, twelve 32+32 piece masks, fixed undo/history | Legal positions; 64-bit OCaml required |
| `Position.recompute_lo`, `recompute_hi`, `hash_ok` | Deterministic 64-bit Zobrist consistency checks | Finite checks; no collision-freedom claim |
| `engine/transposition.ml`: `create`, `store`, `matches` | Fixed-memory TT: full key, depth, bound, move, mate normalization | Hash caps the table, not total process RSS |
| `engine/evaluation.ml`: `evaluate` | Material, generated PSTs, basic pseudo-mobility, ending king term | Fixed hand-written weights, no trained model or opponent labels |
| `engine/search.ml`: `run`, `negamax`, `quiescence` | Iterative deepening, PVS, TT/capture/killer/history ordering | One search worker; nodes include main and quiescence visits |
| `engine/skua.ml`: `protocol`, `go` | UCI, moves, cooperative stop, time limits, diagnostics | OCaml system threads handle input/timer; no subprocess in play |
| `bench/run_audit.py` | Gates, paired cut ablation, local opponent matches, export | Python/python-chess are test/harness tools only |

## State and memory invariants

The mailbox, piece masks and cached king squares describe the same placement.
Zobrist covers pieces, side, castling rights and the EP target; the fixed seed
is `0x534b55415f563130`. Both key halves are native integers, so key updates
avoid boxed `Int64` allocation. The table initializer uses `Int64` only before play.

Moves encode source in bits 0–5, destination 6–11 and promotion 12–14.
Promotion 0 means none; 1/2/3/4 means knight/bishop/rook/queen. Undo restores
pieces, captures, EP, castling rook changes, clocks, hashes and king squares.
It also clears inactive undo/history slots, permitting full-state snapshots.
The position stack has 4,096 entries; search reserves 128 plies and 512 moves
per ply. Exhaustion is an error, never silent overwrite.

Repetition uses canonical legal EP availability, including pinned captures.
Null moves clear EP and change side without inventing a legal fifty-move tick.
`null_floor` suppresses repetition/fifty-move claims in all null descendants.
Checkmate/stalemate is determined before draw handling. History before a FEN
cannot be reconstructed; pass `position ... moves` for actual played history.

TT entries check both key halves. Scores can only cut a non-PV node when stored
and queried contexts have `half = 0` and no null ancestor. Elsewhere a legal TT
move can order moves, but its score cannot cut the tree. This conservative guard
avoids reusing bounds across reversible histories or fifty-move counters, at the
cost of reduced TT coverage. Hash collisions remain a residual risk. UCI cut
changes clear the table; direct module callers must do the same.

## Search and heuristic limits

With cuts off, PVS performs full-depth re-search when a null-window result
improves alpha within beta. Bounds and mate distances have dedicated tests.
This remains finite depth search with a hand-written evaluator.

Quiescence includes all legal evasions when checked, every capture/promotion,
and quiet checking moves for the first two quiescence plies. A 126-ply search
horizon returns static evaluation and increments `horizon_limits`. That guard
is heuristic; it does not prove tactical completion.

| Opt-in feature | Guard / behavior | Remaining risk |
|---|---|---|
| NMP | Non-PV, not checked, depth ≥3, non-pawn material, below draw boundary; no consecutive null at reduced root | Zugzwang and tactical errors can remain |
| LMR | Later quiet nonchecking moves outside check/PV; reduced fail-high is re-searched at full depth | A reduced fail-low can hide a better move |
| Futility | Later quiet nonchecking moves at depth 1–2 outside check/PV, with static margin below alpha | Static margins do not prove a move irrelevant |

All cuts default off. Tests exercise enabled/disabled combinations and legal
restoration; they do not prove selective pruning preserves minimax. Fewer nodes
on one corpus do not establish equal scores elsewhere or stronger play.

Measured native rule/search kernels operate on preallocated immediate integers.
Allocation measurements exclude setup, UCI strings, iteration reports, threads
and timer floats. They do not assert zero allocation for the whole process.
Movetime has cooperative timer/scheduling overhead. Fixed node budgets cap
counted search visits exactly, not every move-generation operation.

## Checks and replay

```sh
make test
_build/default/test/test_invariants.exe --json
_build/default/test/test_search.exe --json
make audit-export
```

- `test/test_invariants.ml`: seven original perft fixtures through depth 4,
  divide maps, incremental hashes, masks/kings, full-state restoration,
  seeded reference move lists and special moves.
- `test/test_search.ml`: PVS versus exhaustive control on five finite cases;
  terminal/draw ordering, strict budgets/cancellation, legal PVs, determinism,
  TT bounds/context and all seven nonempty cut configurations.
- `test/test_uci.py`: actual protocol, 145 independent python-chess legal move
  sets, special transitions, EP divide, stop/timer/option regressions.
- `bench/test_audit.py`: statistics, corpora, failed gates, absent-opponent
  output and HTML escaping.

Reference depths and allocation scopes are explicit in raw JSON. The original
full-width start-position depth-2 control expanded a large unpruned quiescence
tree; its test fixture was bounded to depth 1, with deeper sparse controls
retained. Production search depth and quiescence were unchanged.

No Lean proof covers this engine. The older proof notes are plans, not a formal
bridge to these modules. No Elo or complexity result is inferred.

Protocol: [UCI, Huber/Meyer-Kahlen, April 2006](https://backscattering.de/chess/uci/).
Harness: [python-chess 1.11.2](https://python-chess.readthedocs.io/en/v1.11.2/engine.html).
