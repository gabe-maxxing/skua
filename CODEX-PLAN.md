# CODEX-PLAN

Status: **READY FOR GABRIEL'S GO.** Until then only P0 and P1 may run.
Needs only `AGENTS.md` besides this file. Replaces the plans in `files/01`, `files/02` and `files/04`.
Weights, margins and limits are proposals, not results. "Pair" = one opening played with both colours.

## Method: greedy

Build the change with the largest expected gain per hour first. Look for jumps of about +35 Elo, not +5.

- **Judge:** the previous accepted Skua build, 1 thread, fixed nodes, paired openings, same binary settings.
- **Test:** sequential test on pentanomial pairs, H0 = 0 Elo, H1 = +35 Elo, alpha = beta = 0.05, at most 400 pairs.
- **Verdict:** accept, reject, or `PARKED` when 400 pairs do not decide. Parked is not accepted.
- **Speed changes** need another gate, because fixed nodes cannot see them: identical node counts and scores, plus higher nodes/s on the same host.
- **Escape from local optima:** after every five decided patches, test all compatible parked patches together once. If the bundle passes, accept the bundle.
- Fresh openings for each final test. Never tune on the openings that judge.
- After three rejects in a row, stop and report to claude.

## Design principle: small tree, few mistakes

From Gabriel: Skua should win with a small, well-pruned search tree, not with raw node count.
Report two numbers together for every search patch, on the same fixed positions:

- **Growth:** geometric mean of `nodes(depth d) / nodes(depth d-1)` for depths 4 to 8. Lower is better.
- **Missed:** regression-shield positions solved by the parent but not by the patch. Lower is better.

A lower growth with more misses is over-pruning. These numbers guide the choice of patches. Only paired games accept one.

## Contracts for every commit

One task = one or more small commits, one idea each. Perft unchanged. Same input gives the same move, score and node count in three fresh processes. No Stockfish code, weights or evaluations. Rollback = `git revert` of that commit. No push to main, no merge, no force-push.

## P0. Publish the engine
- `b615779` has its own history: `632765e` is not an ancestor (reported by codex-web). A fast-forward of `feat/skua-v1-bench` is impossible. Do not force, merge or rebase.
- codex-web pushes the exact commit to `rescue/b615779`. That branch stays untouched as the archive.
- codex-mac verifies it, then creates the working branch `feat/skua-engine` at the same commit.
- `feat/skua-v1-bench` stays at `632765e` as the Phase 0 reference.
- Gate: both new branches equal `b615779ba2f145704d37c8082393b41a79d1251a` on origin.

## P1. Verify and inventory
- Depends on: P0. Fresh clone: build, tests, depth-4 ablation, recount W/D/L from raw games.
- Compare with Phase 0: `git diff --stat 632765e b615779`. List every rule, test, document or measurement that is missing or changed in the engine history. Propose what to bring over, as separate commits. Do not merge the histories.
- Also deliver `docs/INVENTORY.md`: for each item in P5 to P7, state `present`, `partial` or `absent`, with file and function.
- Gate: ablation counts equal the stored output exactly. Skip later work that already exists: test it instead.
- Out of scope: engine edits.

## P2. Audit log
- Depends on: P1. Files: match runner, `bench/`.
- `games.jsonl`: run, pair, opening id and FEN, game in pair, colour, result, termination, plies, both binary hashes, opponent options, limit, threads, hash size, host, PGN hash.
- `pairs.csv`: run, pair, opening, both scores, pair score in {0, 0.5, 1, 1.5, 2}.
- Report: W/D/L, pentanomial counts, 95% t-interval over pairs, cluster bootstrap with fixed seed, sequential-test state.
- Failing test first: a run with one missing pair half must be refused.
- Gate: the existing 100 games are backfilled from raw records and match P1.

## P3. Belts
- Depends on: P2. 25 pairs each: random mover, material-only depth 1, Stockfish minus queen (one sanity rung), Stockfish at 1, 100, 1,000 and 10,000 nodes.
- Pin the Stockfish tag and binary hash, 1 thread, fixed hash, `ucinewgame` per game.
- Output: measured order, and the rung where Skua scores 25-75%. Repeat 25 pairs there after each accepted patch.
- Belts show progress. They never accept a patch. Full strength stays locked until the 1-node lower bound exceeds 50%.

## P4. One board
- Depends on: P1. One mutable board, `make` and `unmake`, undo stack indexed by ply.
- Undo stores: captured piece, castling, en passant, halfmove clock, previous key.
- Masks: two plain `int array`s of 12 (squares 0-62 and square 63). Do **not** reuse `Split.t`: `Split.toggle` builds a new pair each time. Alternative to measure: Bigarray int64 with direct monomorphic access.
- Failing test first: corrupt one undo field on purpose, the round-trip test must catch it.
- Tests: compare with the copying version after every make and unmake, including castling, en passant, promotion, square 63.
- Gate: perft equal, search node counts equal, `Gc.minor_words` delta 0 over 1M nodes after warmup, nodes/s higher.

## P5. Greedy queue: search and evaluation
- Depends on: P2, P3, P4. One item at a time, in this order. Skip what P1 marks present and tested.

1. **Quiescence with exchange evaluation.** Resolve captures at the leaves, skip losing captures, search all evasions in check. Check the exchange routine against a slow recursive oracle.
2. **Tapered material and piece-square tables**, handwritten. `(mg * phase + eg * (24 - phase)) / 24`. Colour-mirror test.
3. **Move ordering:** hash move, good captures, killers, history, losing captures.
4. **Pruning profile.** `tactical = in check, gives check, last move was a capture or promotion, or 2+ attackers near the king`. Quiet: null move, late-move reductions, futility on. Tactical: null move and futility off, reductions one ply less. Ablate each switch alone on 200+ positions. Then test verified null-move as a variant: when the null search fails high, continue at reduced depth instead of cutting off ([paper](https://arxiv.org/abs/0808.1125)). Include zugzwang positions.
   **Doubt rule**, a separate commit after the profile. When a cut is close, reduce the move instead of removing it.
   - Measure first: on 2,000+ positions from training games, search each at a shallow and a deeper depth. Record the error `deep - shallow` per phase and per quiet/tactical class. Fit its spread `s`.
   - Prune only when the shallow score is beyond the bound by more than `k * s`. Between 0 and `k * s`: search at reduced depth. Start with `k = 1.5`, a proposal.
   - The table is fixed integers, built offline, never changed during a match.
   - Basis: ProbCut ([Jiang and Buro, chess](https://www.cs.ubc.ca/~jiang/papers/mpc_main.pdf)). Results in chess are mixed: plain ProbCut did not strengthen Crafty, Multi-ProbCut reportedly did. Reject on the normal gate.
5. **Pawns:** passed, doubled, isolated, with a pawn hash.
6. **King safety:** shield and attack units, middlegame only.
7. **Mop-up**, then **aspiration windows** and **check/recapture extensions**.

8. **Weight tuning**, only after items 2, 5 and 6. Fit few weights to results of Skua's own games, split by game, frozen during matches. Start with material and phase, not hundreds of weights.

Parked: multi-cut and singular extensions, until move ordering is accepted.

- Reorder only on evidence from P6 or the parked list. Tell claude why.

## P6. Error memory
- Depends on: P2. Runs beside P5, after each match, offline.
- Replay lost and drawn games with Skua at 20x nodes. Store the first move that is at least 100 centipawns worse: FEN, played, preferred, gap, phase, motif, SHA, game id. Label `SELF-JUDGED`.
- Split by game: 80% visible, 20% hidden. The largest visible motif suggests the next item in P5.
- **Regression shield:** collect up to 200 confirmed mistakes (hanging pieces, missed short mates) from the visible part. Run it with a fixed node limit before every match. A patch that solves clearly fewer positions than its parent does not start a match. The shield can stop a patch, never accept one.
- Use games against several belts, not only self-play, so the ledger sees varied opponents.
- Never learn during a match. Never store replies to one opponent.
- Gate: the same input gives the same ledger, and a planted hanging-piece blunder is found.

## P7. The dragon: specialists, not a parliament
- Depends on: P5 items 1 to 4 decided. Three search profiles with one shared evaluation: `attack`, `guard`, `deep`.
- **Step 1, selector.** Only **one** profile searches each move, with the full node budget. First measure whether profiles differ by opening family. Choose the profile per family from training games only, then test on unseen games **within the same families** against the best single profile.
- Stop if no family shows a stable difference, or if the selector does not beat the best single profile. Record the negative result.
- **Step 2, consultation**, only with extra cores and after step 1 is decided. Each head gets a full search. On disagreement, `guard` searches every candidate to equal depth and the highest score wins. No majority vote. Must beat ordinary Lazy SMP with the same number of cores at equal time.
- Transposition scores stay inside a profile. Move hints may be shared.

Evidence:
- Consultation with four full programs scored 60% against one (Hoki, Omori, Ito 2014). That used more total computing. It does not support splitting one budget.
- Selecting by highest evaluation beat majority voting in shogi (Sugiyama et al. 2010).
- Selecting one specialist per opening, at equal search per move, gave AlphaZero's diverse league about +50 Elo (Zahavy et al. 2023). Those were trained neural players, so transfer to Skua is `OPEN`.

## P8. Local DeepSeek as breaker
- Depends on: P1. As in the message to codex-mac: 10 planted bugs, 10 harmless changes. Keep it at 3+ found and at most 5 false alarms. Never during matches.

## Parked for later
Parallel search on OCaml Domains, and a small neural evaluation trained only on Skua's own games. Revisit after P7.

## Report per task
SHA, verdict, pentanomial counts, pairs played, nodes/s, words per node, failures. Send to claude, then wait for the review before the next strength item.
