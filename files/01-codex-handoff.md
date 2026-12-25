# Skua: Codex handoff, next iteration on `feat/skua-v1-bench`

Repo `gabe-maxxing/algorab`. Follow AGENTS.md. One change per commit, author `gabe-codex-maxxer`.
No push to main, no merge. Repo text stays English and technical.
All weights and margins below are untuned starting proposals, not results.

## 0. Blocker: publish the engine first

Checked 2026-12-25: `origin/feat/skua-v1-bench` = `632765e` = Phase 0 only (rules, perft, workload pilot).
It contains no search, evaluation, UCI play loop, match runner or game records.
README and START-HERE still list these as future work.
The 0W/2D/98L match and the -33.52% ablation therefore cannot be reproduced from this SHA.

1. Locate the local Skua code. Report `git status`, `git log --oneline -20`, `git stash list`, worktrees.
2. Commit it on `feat/skua-v1-bench` with raw games, ablation output and exact commands. No squash, no force-push.
3. Run `git bundle create skua-<sha>.bundle --all`, `git bundle verify`, record its SHA-256, then push.
4. Verify that `git ls-remote origin feat/skua-v1-bench` equals local HEAD.
5. From a fresh clone: build, run tests, reproduce the ablation node counts exactly.

Stop and report if the code cannot be found or step 5 differs. Everything below assumes step 5 passes.
If local code already implements an item, keep it, test it against the spec and report the difference.

## 1. Contracts that hold for every commit

- **Audit mode:** 1 thread, fixed nodes or depth, no clock reads in search decisions, TT and history cleared per game.
  Same binary + position + limits gives identical bestmove, score, PV and node count across 3 fresh processes.
- **Zero allocation:** after init and one warmup, the `Gc.minor_words` delta over a 1M-node search is 0,
  minus a calibrated empty measurement. Phase 0 is not there: Experiment 001 records 294.473 words/leaf,
  and `make` does `Array.copy`. Keep that path as the slow oracle.
- **Hot path:** packed int moves, preallocated move and undo stacks per ply, no closures, lists, tuples or exceptions.
  `int64 array` boxes its elements. Use split native ints or Bigarray, and confirm in the generated assembly.
- **Correctness:** perft unchanged, legal-move oracle unchanged, make/unmake restores all state and the Zobrist key.
- **Stockfish:** opponent only. No SF code, weights, evals or labels, including for tuning.

## 2. Work order

### A. Audit schema (gap 5)

`games.jsonl`, one row per game:
`run_id, pair_id, opening_id, opening_fen, game_in_pair, skua_color, result, termination, plies, skua_sha, skua_bin_sha256, opp_name, opp_tag, opp_bin_sha256, opp_options, limit_type, limit_value, threads, hash_mb, host, started_at, pgn_sha256`

`pairs.csv`, one row per opening: `run_id, pair_id, opening_id, score_white, score_black, pair_score`,
with `pair_score` in {0, 0.5, 1, 1.5, 2}.

Report W/D/L, the pentanomial counts [0, 0.5, 1, 1.5, 2], and:
- **Primary:** 95% t-interval on the mean of `pair_score / 2`, n = number of pairs. If an opening recurs, cluster by opening.
- **Sensitivity:** cluster bootstrap, 10,000 resamples, recorded seed.
- **Descriptive only:** Wilson 95%. It treats games as independent and binary, so draws and pairing break its assumptions.
- If fewer than 5 pairs differ from the modal score, print `SATURATED` and make no Elo claim.

Backfill the existing N = 100 run from raw games. Do not infer pairs from the W/D/L total.
Fail the run on a missing pair half, duplicate `pair_id`, or a hash mismatch.

### B. Sparring ladder (gap 3)

Pin tag `sf_19` plus binary SHA-256. `Threads=1`, fixed `Hash`, `ucinewgame` per game. Log every UCI option.

| Tier | Opponent | Use |
|---|---|---|
| S0 | Previous accepted Skua SHA | Accept or reject each patch |
| S1 | Skua material-only, depth 1 | Floor anchor |
| N1-N4 | SF19 at 1 / 100 / 1,000 / 10,000 nodes | Main external signal |
| E1-E4 | SF19 `UCI_LimitStrength`, `UCI_Elo` 1320 / 1600 / 1900 / 2200 | Secondary, randomised |
| F | SF19 full strength at the original limits | Milestone only |

- `UCI_Elo` overrides `Skill Level`: never set both. Its scale is calibrated at 60s+0.6s,
  so at other limits call it a setting, not an Elo rating.
- Limited-strength play is random. Report E tiers as samples, never as replayable games.
- Pilot 25 pairs per tier. Work at the tier where Skua scores 25-75%. Move up when the pair-level lower bound exceeds 50%.
- Ask Gabriel before adding a match runner such as fastchess. Reuse the current runner if it writes schema A.

### C. Evaluation (gap 1), one commit per term

`score = (mg * phase + eg * (24 - phase)) / 24`, integers, phase N1 B1 R2 Q4, clamped to 24.

| Term | Starting proposal (mg / eg, centipawns) |
|---|---|
| Material | P 100/120, N 320/300, B 330/320, R 500/530, Q 950/980 |
| Piece-square | Own handwritten tables, separate mg and eg |
| Passed pawn, relative ranks 2-7 | mg 5 10 20 35 60 100, eg 10 20 40 70 120 200 |
| Doubled / isolated | -10/-20 per extra pawn, -12/-15 per pawn |
| King shield | -12/0 per missing pawn on the king's 3 files |
| King zone attack | units N2 B2 R3 Q5, only with 2+ attackers, penalty `min(300, units * units * 2)`, mg only |
| Mop-up | Lead of a rook or more, no pawns: `10 * losing king centre distance + 4 * (14 - king distance)`, eg only |

- Pawn terms go in a preallocated pawn hash, keyed on pawns only. King shield stays outside it.
- Tests: colour-mirror symmetry on the whole corpus, incremental equals from-scratch after every make/unmake,
  one hand-counted FEN per term, KQK and KRK won from a fixed suite under the 50-move rule.
- Mop-up excludes KBNK (wrong-corner risk) and insufficient material.
- Tune later, on Skua self-play results only, with held-out data split by game.

### D. Ordering and adaptive search (gap 2), one commit per item

1. **SEE** with x-rays, promotions and en passant. Test against a slow recursive exchange oracle.
   Order: TT move, captures with SEE >= 0 (MVV-LVA), killers, history, captures with SEE < 0.
2. **Quiescence:** skip SEE < 0 captures when not in check. Search all evasions when in check.
3. **Aspiration** from depth 4: half-window 25, double the failing side, full window beyond 400 or near mate scores.
4. **Extensions**, max +1 per ply, none once ply reaches 2x root depth: checking move with SEE >= 0;
   PV recapture on the same square with SEE >= 0.
5. **Profile switch.** `tactical = in_check || gives_check || last move was capture/promotion || king zone has 2+ attackers`

| | Quiet | Tactical |
|---|---|---|
| NMP (depth >= 3, non-PV, static eval >= beta, stm has a piece, no double null) | R = 2 + depth/4 | off |
| LMR (depth >= 3, from move 4, quiet moves) | integer table built at init | one ply less, minimum 0 |
| Futility (depth 1 / 2) | margin 150 / 300 | off |

- Never apply NMP, LMR or futility in check or near mate scores. A reduced move that beats alpha is re-searched at full depth.
- Never return a mate score from a null search. Include zugzwang FENs in the suite.
- Rerun the ablation with each switch alone, not only the bundle, on at least 200 positions at depths 4, 6 and 8.
- Node reduction and bestmove drift are diagnostics. 0/32 drift still allows a true rate up to 10.7% (Wilson 95%),
  and depth 4 barely exercises NMP and LMR. Only S0 games decide.

### E. Parallelism (gap 4), design note only this iteration

- OCaml 5 Domains, Lazy SMP: each worker owns its board, stacks, killers and history. Only the TT and an `Atomic` stop flag are shared.
- TT in Bigarray, two words per entry, stored as `key xor data` and `data`, so a mixed read fails the key check. Validate the TT move before use.
- A minor GC stops all domains, so the zero-allocation contract is a prerequisite.
- `Threads=1` bypasses worker code and must match the pre-SMP node counts exactly. Threads > 1 is never labelled deterministic.
- Do not implement until A-D are accepted. Later gates: time-to-depth at 1/2/4 threads, then paired games at equal wall time.

## 3. Acceptance per strength patch

1. Section 1 contracts and term-specific tests pass.
2. S0 match: sequential test on pentanomial pairs, H0 = 0 Elo, H1 = +10 Elo, alpha = beta = 0.05, max 2,000 pairs.
   Cap reached without a decision = inconclusive, not accepted.
3. Record negative results in `experiments/` using TEMPLATE.md.

The full-strength SF19 N = 200 run stays **locked** until: section 0 done, schema A backfilled,
C and D decided, and Skua beats N1 with a pair-level lower bound above 50%.

## 4. Report back

Pushed SHA and bundle hash. Per commit: accept/reject, pentanomial counts, pair-level CI, nodes/s, words/node, peak RSS.
Failures and inconclusive runs included. End with the smallest next test.
