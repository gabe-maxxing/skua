Hier is de complete, samengevoegde .md-bundel voor Claude (alles t/m Track D, inclusief de engine/chess.ml-proof, Red Team, CODEX-PLAN.md en een visuele/diagram-sectie zodat Claude alles direct kan visualiseren).

# SKUA-ARCHITECTURE-PACK.md
# Target: Claude (architecture review, visualization & handoff prep)
# Branch context: feat/skua-v1-bench (public baseline 632765e; rescued bundle commit b615779ba2f145704d37c8082393b41a79d1251a pending push)

## 0. Proof & Baseline Facts
- **Labels used:** `CODE`, `CALCULATED`, `RECALLED`, `OPEN` (no `SOURCED` or `MEASURED` in this pack).
- **Functions in `engine/chess.ml` (`CODE`):**
  - Top-level: `file`, `rank`, `square`, `name`, `opposite`, `forward`, `home`, `right`, `step`, `uci`.
  - Inside `Make`: `toggle`, `at`, `of_fen`, `fen`, `attacked`, `checked`, `make`, `unmake`, `iter`, `moves`, `perft`, `divide`.
- **What `Make.make` copies (`CODE`):** `Array.copy pos.boards` duplicates the 12-element bitboard array so the child position receives its own mutable piece masks. It allocates a new `position` record (`next`) with that copied array plus updated `side`, `castle`, `ep`, `half`, and `full`, returning `(next, pos)` so `unmake` restores the previous record without mutating the parent.
- **Rescued evidence (`RECALLED` / `OPEN` until verified on `origin`):** 50 color-swapped pairs (`0W / 2D / 98L`), `bench/out/ablation_nodes.csv`, commit `b615779ba2f145704d37c8082393b41a79d1251a` (120 files).

## 1. Visual Pipeline Map (Tracks 0 -> A -> B -> C -> D -> E)

```mermaid
flowchart LR
  T1["T1: Publish b615779\n& verify clone"] --> T2["T2: Audit schema\ngames.jsonl + pairs.csv"]
  T1 --> T3["T3: Track A\nMutable board + undo\n(Oracle: Make)"]
  T2 & T3 --> T4["T4: Track B\nSparring ladder\n(1/100/1k/10k nodes)"]
  T3 & T4 --> T5["T5: Track D.1\nTapered mat + PST"]
  T5 --> T6["T6: Track D.2-D.4\nPawns, King safety, Mop-up"]
  T3 & T5 --> T7["T7: Track C\nTT scoping & head test"]
  T6 & T7 --> T8["Track E\nLazy SMP design note\n(gated)"]


2. Track A — Board and Undo Architecture

⚬ Layout comparison (no boxed int64 on hot path):
  ⚬ Split (int * int, CODE: engine/bitboard.ml): avoids int64 boxing; pair allocation/escape depends on compiler flags (RECALLED, OPEN).
  ⚬ Bigarray.Array1: unboxed element layout; bounds/FFI trade-offs (RECALLED, OPEN).
  ⚬ Bytes: compact buffer; bit-masking and alignment trade-offs (RECALLED, OPEN).
  ⚬ Boxed (int64, CODE: engine/bitboard.ml) + copying Make: retained strictly as perft/legal-move oracle.
⚬ Interface & invariants: create, of_fen, make_move, unmake_move, attacked, in_check, gen_moves, zobrist_key (OPEN for final .mli). Preallocated undo stack stores irreversible state (move, captured_piece, castle_rights, ep_square, halfmove_clock, prev_hash). Zero minor-GC allocations after warmup in audit mode (OPEN on b615779 hooks).
⚬ Smallest deciding experiment: Fixed-depth perft/search harness (1 thread, post-warmup Gc.minor_words delta, wall time) comparing top two unboxed layouts on identical FENs with oracle parity.
⚬ Decision: Mutable board + preallocated undo stack + copying oracle.
⚬ Evidence: CODE: engine/bitboard.ml, CODE: engine/chess.ml; layout/GC claims RECALLED / OPEN.
⚬ Reversal trigger: Oracle mismatch or unboxed layout failing zero-alloc/speed targets.
⚬ Open questions: OCaml 5.3 layout winner (BLOCKED on b615779); position.ml / transposition.ml keys (BLOCKED).

3. Track B — Sparring Ladder and Self-Mistake Memory

⚬ Rungs:
  ⚬ Random mover: smoke test only.
  ⚬ Material-only Skua: first deterministic baseline.
  ⚬ Queen / rook / knight odds: partially redundant with node caps; keep at most one sanity check (RECALLED, OPEN).
  ⚬ Stockfish at 1 / 100 / 1k / 10k nodes: primary deterministic ladder (OPEN calibration until b615779).
  ⚬ Full-strength Stockfish: locked until lower rungs are cleared.
⚬ Sample size (CALCULATED):
  
  $$n \approx \left(\frac{z_{\alpha/2} + z_{\beta}}{\delta}\right)^2 \sigma_p^2$$
  
  With z_{\alpha/2} = 1.96, z_{\beta} = 0.84, \sigma_p = 0.35 (conservative assumption; actual OPEN):
  ⚬ \delta = 0.10: 28^2 \times 0.1225 \approx 96 pairs (192 games).
  ⚬ \delta = 0.05: 56^2 \times 0.1225 \approx 384 pairs (768 games).
⚬ Self-mistake replay & bias: Flag first ply where eval(deeper_best_move) - eval(played_move) exceeds threshold (e.g. 150 cp). Biased toward tactical oversights; blind to systemic eval errors. Mitigate with diverse openings and gating against the previous accepted Skua build.
⚬ Decision: Node-limited ladder + sequential pentanomial gating vs. previous accepted Skua build + tactical-only mistake tag.
⚬ Evidence: CALCULATED sample sizes; OPEN on \sigma_p and runner schema (BLOCKED).
⚬ Reversal trigger: Measured \sigma_p diverging sharply from 0.35 or poor rung separation.
⚬ Open questions: b615779 match-runner schema (BLOCKED); final SPRT bounds.

4. Track C — Three Heads (attack, guard, deep)

⚬ Cross-head TT soundness hazard (INFERRED): deep (aggressive pruning/reductions) storing a BETA lower bound (e.g. +250 cp) can cause guard (no null move, no futility) to skip searching a tactical refutation or fortress draw. Share move hints only; never let deep/attack score cutoffs overwrite guard.
⚬ 1-head 3x-node counter-case (RECALLED, OPEN): Splitting budget to B/3 per head dilutes depth (\sim \log_b 3), duplicates tree traversal/eviction overhead, and triples tuning drag.
⚬ Cheapest 1-thread test: Equal total node budget B on fixed opening pairs: 1-head control vs. 3-head move-hint-only treatment; measure pentanomial pair score and root-move disagreement rate.
⚬ Decision: Single-head default; scoped TT sharing only; require 1-thread equal-node win to justify 3 heads.
⚬ Evidence: Soundness counterexample (INFERRED); budget/diversity trade-off (RECALLED, OPEN).
⚬ Reversal trigger: Clear equal-node pair-score win with beneficial disagreement.
⚬ Open questions: b615779 TT layout (BLOCKED); root-move voting/tiebreak rule.

5. Track D — Evaluation Ordering and Neural Eval

⚬ Commit order (one term per commit):
  1. Tapered material + PST
  2. Pawns (structure / pawn hash)
  3. King safety
  4. Mop-up
⚬ When Skua-only NN eval is worthwhile (RECALLED, OPEN): Tracks A-D stable and fast; de-duplicated, opening-diverse game set; persistent non-linear blind spots after ablations; inference fits node/time budget and beats classical eval in paired pentanomial testing vs. previous accepted Skua build.
⚬ Decision: Sequential PST -> pawns -> king safety -> mop-up commits; defer Skua-only NN eval.
⚬ Evidence: RECALLED / OPEN; b615779 evaluation.ml hooks BLOCKED.
⚬ Reversal trigger: Ablation showing early safety/mop-up prevents fatal losses, or fast NN winning at equal nodes.
⚬ Open questions: Current b615779 taper formula (BLOCKED); target dataset size/diversity filter.

6. Red Team — Five Weakest Claims

1. Odds-rung redundancy (RECALLED, OPEN): material handicaps distort balance differently than node caps.
2. Assumed \sigma_p = 0.35 (CALCULATED / OPEN): draw/decisive rates shift required pair counts.
3. 1-head 3x-node superiority (RECALLED, OPEN): unverified under OCaml 5.3 cache/branching behavior.
4. Cross-head TT bug frequency (INFERRED / OPEN): soundness flaw is proven in principle, not measured in rate.
5. Unboxed layout choice (OPEN): no OCaml 5.3 flambda/GC numbers yet.

7. CODEX-PLAN.md

⚬ T1-PUBLISH-VERIFY (depends_on: none): Publish b615779ba2f145704d37c8082393b41a79d1251a to feat/skua-v1-bench; gate: remote SHA matches + fresh-clone build/tests/ablation exit 0; rollback: reset local branch ref (never main); out of scope: search/eval edits, PR merge.
⚬ T2-AUDIT-SCHEMA (depends_on: T1): Backfill 50 pairs (0W/2D/98L) into games.jsonl and pairs.csv; gate: verify_audit.py exit 0; rollback: git revert; out of scope: move-gen/eval changes.
⚬ T3-BOARD-UNDO (depends_on: T1): Mutable board + undo stack + copying oracle; gate: perft parity + minor_words_delta == 0 post-warmup; rollback: git revert; out of scope: Lazy SMP, multi-head, eval tuning.
⚬ T4-LADDER-RUNNER (depends_on: T2, T3): Deterministic ladder runner with full-strength gate; gate: smoke suite + verify_audit.py exit 0; rollback: git revert; out of scope: Stockfish options/weights.
⚬ T5-EVAL-PST (depends_on: T3, T4): Tapered material + PST; gate: symmetry tests + paired pentanomial log; rollback: git revert; out of scope: pawns, king safety, mop-up, NN.
⚬ T6-EVAL-TERMS (depends_on: T5): Three commits (pawns, king-safety, mop-up); gate: per-commit tests + audit gate; rollback: git revert <term-commit>; out of scope: multi-head, NN.
⚬ T7-SEARCH-ABLATIONS (depends_on: T3, T5): Scoped TT + 1-thread equal-node head test; gate: TT-isolation test + paired audit exit 0; rollback: git revert; out of scope: Track E concurrency.


<FollowUp label="Want Claude to turn this pack into a Mermaid architecture diagram deck?" query="Generate a Mermaid diagram deck from SKUA-ARCHITECTURE-PACK.md showing board dataflow, TT head isolation, and the Track A-D gating pipeline."/>