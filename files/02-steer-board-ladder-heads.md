# Skua steer 02: single board, belt ladder, error memory, three heads

Extends `SKUA-CODEX-HANDOFF.md`. Its section 0 (push and reproduce the engine) still comes first.
Its contracts and acceptance rules still apply. One change per commit. Numbers below are untuned proposals.
Signatures are sketches and have not been compiled.

## Order

1. Single board (speed)
2. Belt ladder (signal)
3. Error memory (learning between matches)
4. Three heads, simulated on one thread
5. Three heads on three Domains, only if step 4 passes

## 1. Single board: make, search, unmake

One mutable board per search. Nothing is copied per move.

```ocaml
type board = {
  piece_at : Bytes.t;            (* 64 squares, 0 = empty *)
  bb_lo : int array;             (* 12 masks, squares 0..62 *)
  bb_hi : int array;             (* 12 masks, square 63 *)
  king_sq : int array;           (* 2 *)
  mutable side : int;
  mutable castle : int;
  mutable ep : int;
  mutable half : int;
  mutable key_lo : int;          (* Zobrist key, split to stay unboxed *)
  mutable key_hi : int;
  mutable ply : int;
}

(* Preallocated, indexed by ply: only what a move cannot recompute *)
type undo = {
  captured : int array; castle : int array; ep : int array;
  half : int array; key_lo : int array; key_hi : int array;
}

val make   : board -> undo -> int -> unit   (* int = packed move *)
val unmake : board -> undo -> int -> unit
```

Node loop: generate into a preallocated ply slice -> pick next move -> `make` -> legal? -> search child -> `unmake` -> update alpha/beta/TT.

- `unmake` runs on every path: illegal move, beta cutoff, stop flag. No exceptions through the search.
- Oracle: the Phase 0 copy-on-move code. On random games, compare the full board and key after each `make`, and byte equality after each `unmake`.
- Gate: perft identical, zero minor words after warmup, nodes/s reported before and after on the same host.

## 2. Belt ladder

| Belt | Opponent |
|---|---|
| White | Random legal mover, then Skua material-only at depth 1 |
| Blue | SF19 at full strength options with odds: queen, then rook, then knight removed |
| Purple | SF19 at 1 and 100 nodes, no odds |
| Brown | SF19 at 1,000 and 10,000 nodes |
| Black | SF19 at the original full-strength limits |

- Odds games use fixed start FENs, colour-paired. Keep them out of any Elo estimate.
- Work on the lowest rung not yet beaten. Promotion: pair-level 95% lower bound above 50%.
- Demotion check: rerun the previous rung after each accepted patch, 25 pairs. A lower bound no longer above 50% opens an investigation.
- The belt order is a hypothesis. If the pilot shows a different difficulty order, reorder by measured score.
- The previous Skua build remains the only judge for accepting patches.

## 3. Error memory

| Layer | Lives | Content |
|---|---|---|
| Working | One game | TT, killers, history |
| Error ledger | Permanent, append-only | Positions where Skua went wrong |
| Weights | Versioned per build | Evaluation parameters |

After each match, offline:

1. Replay each lost or drawn game with Skua itself at 20x the match nodes.
2. Mark the first move where the deeper search prefers another move by at least 100 centipawns.
3. Store `fen, played, preferred, gap, phase, motif, skua_sha, game_id`. Motif in {hanging, tactic, king, pawn, endgame, horizon, unknown}.
4. Split by game: 80% training, 20% hidden. Never move a game between splits.
5. Report counts per motif. The largest motif proposes the next patch.
6. The patch must improve hidden positions **and** pass the self-play gate.

- Weights are frozen during a match. Learning mid-match changes the program being measured.
- Skua is a fallible teacher: label these rows `SELF-JUDGED`. No Stockfish evaluations or analysis.
- No per-opponent move memory or book learning in measured games. That memorises one opponent.

## 4. Three heads

Neutral names in code. All heads use the **same evaluation**, so scores are comparable.

| Head | Job | Search profile |
|---|---|---|
| `attack` | Find forcing wins | LMR one ply less on checks, captures and king-zone moves; extensions on; no futility |
| `guard` | Refute our own plan | No null move, no futility, LMR one ply less everywhere |
| `deep` | See furthest | NMP R + 1, full LMR and futility |

**Shared memory:** one TT. Each entry stores the head id with depth, bound, score and move.
- Any head may use any entry's **move** for ordering.
- Score cutoffs only from its own entries or `guard` entries. Pruned scores from `attack` and `deep` must not spread.
- Ablate against free score sharing. Killers and history stay private.

**Decision:** not a majority vote, since two heads can share one mistake.
1. All agree: play it.
2. Otherwise collect the distinct candidate moves, at most three.
3. Search each one with the `guard` profile, full window, same depth and node cap.
4. Play the highest score. Tie order: `guard`, `deep`, `attack`.

Reserve 20% of the node budget for step 3. Unused budget is not carried over in audit mode.
Log agreement rate, who proposed the played move, and results split by agreement. Disagreement is also a candidate signal for spending more time.

**Stage A, one thread:** run heads round-robin in fixed node slices. Fully repeatable, no Domains needed.
Compare at equal **total** nodes, paired games:
- trio vs one normal head
- trio vs three identical normal heads with the same decision rule

Accept only if the trio beats both under the self-play gate. If it only beats the second, the split costs more than diversity returns: keep one head.

**Stage B, three Domains:** only after Stage A. Same rules, TT with `key xor data`, atomic stop flag. Compare at equal wall time against three identical workers.

## Report back

Per step: SHA, accept/reject, pentanomial counts, pair-level CI, nodes/s, words/node.
For step 4 add agreement rate and wins per head. Include negative results.
