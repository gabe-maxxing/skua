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

## P0. Publish the engine: DONE
`rescue/b615779` (archive, never move) and `feat/skua-engine` (work here) both equal `b615779ba2f145704d37c8082393b41a79d1251a`. The transport PR 4 can be closed without merging.

## P1. Verify on the Mac
- Claude already checked, on Linux x86-64 with OCaml 4.14.1: invariant and search tests pass, 0/2/98 recounted from the PGN, all 64 ablation searches give the stored node counts and moves (486,601 and 323,499 nodes).
- Do on the Mac with the pinned OCaml 5.3.0: `make test` and the ablation. Same counts required. List what Phase 0 has that this history lacks.
- Out of scope: engine edits.

### Inventory at b615779
| Part | State |
|---|---|
| One mutable board, make/unmake, no allocation in the kernel | Present, tested |
| Quiescence with evasions, captures, two plies of quiet checks | Present, no exchange evaluation |
| Hash move, victim/attacker order, killers, history | Present, losing captures not separated |
| Null move, late-move reductions, futility | Present, off by default, on in the 100 games |
| Material, piece-square, mobility, endgame king | Present, one switch at a material threshold, not tapered |
| Pawn structure, king safety, mop-up | Absent |
| Hash score cutoffs | Only when the halfmove clock is 0 |
| Aspiration, extensions, selector, error memory | Absent |

### Measured weakness
50 match openings from the audit file, all cuts on, 20,000 nodes per move:
- **91.9% of nodes are quiescence.** Median completed depth is 4, also in the match log.
- Hash score cutoffs happen at 0.4% of nodes.
- At 500,000 nodes: 90.6% quiescence, depth 7, about 182,000 nodes/s on this machine.
- Removing quiet checks from quiescence only lowers the share to 89.4%, with depth still 4. They are not the main cause. Losing captures are the next suspect: a hypothesis.

### What the 100 games show
See `files/09-game-postmortem.md`. 31 losses by tactics, 27 by a big mistake with the king still in the centre, 23 by a slow squeeze. Skua never castled in 57 of 98 losses. In 82 of 98 decisive positions it still sees no problem with 25 times the nodes: the evaluation is blind there. So king safety moves up.

## P2. Audit log
- First check: the runner sends the full move history to both engines. Two draws came from Stockfish repeating while winning.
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

## P4. One board: DONE in b615779
Keep its tests. Speed work comes later, after profiling: `evaluate` scans 64 squares with full mobility at every node, and each quiescence node generates all legal moves.

## P5. Greedy queue: search and evaluation
- Depends on: P2, P3. One item at a time, in this order. Skip what P1 marks present and tested.

1. **Quiescence diet**, separate commits:
   a. Exchange evaluation (SEE), checked against a slow recursive oracle. Skip losing captures when not in check.
   b. Skip captures that cannot raise alpha even with a safe margin.
   c. Quiet checks: test 0 and 1 ply against 2.
   d. Generate only captures and promotions when not in check. Keep stalemate correct. Same scores required, only faster.
   Target to report, not a gate: quiescence share, completed depth at 20,000 nodes.
2. **King safety and tapering**, separate commits:
   a. Smooth middlegame/endgame phase instead of the material threshold switch. Colour-mirror test.
   b. King shield, open files at the king, a penalty for a king in the centre while queens are on, a small value for castling rights.
   c. Pawn table: the present 8 points per rank reward any advance. Test a lower middlegame value for flank pawns.
   Diagnostic to report: games castled, and the score Skua gives in the 98 decisive positions.
3. **Hash scores.** Allow cutoffs when the halfmove clock is low and no repetition is possible in the subtree, instead of only at 0. Keep the draw and context tests. Add new tests where a wrong reuse would change the result.
4. **Move ordering:** move losing captures (SEE < 0) behind quiet moves.
5. **Pruning profile.** `tactical = in check, gives check, last move was a capture or promotion, or 2+ attackers near the king`. Quiet: null move, late-move reductions, futility on. Tactical: null move and futility off, reductions one ply less. Ablate each switch alone on 200+ positions. Then test verified null-move as a variant: when the null search fails high, continue at reduced depth instead of cutting off ([paper](https://arxiv.org/abs/0808.1125)). Include zugzwang positions.
   **Doubt rule**, a separate commit after the profile. When a cut is close, reduce the move instead of removing it.
   - Measure first: on 2,000+ positions from training games, search each at a shallow and a deeper depth. Record the error `deep - shallow` per phase and per quiet/tactical class. Fit its spread `s`.
   - Prune only when the shallow score is beyond the bound by more than `k * s`. Between 0 and `k * s`: search at reduced depth. Start with `k = 1.5`, a proposal.
   - The table is fixed integers, built offline, never changed during a match.
   - Basis: ProbCut ([Jiang and Buro, chess](https://www.cs.ubc.ca/~jiang/papers/mpc_main.pdf)). Results in chess are mixed: plain ProbCut did not strengthen Crafty, Multi-ProbCut reportedly did. Reject on the normal gate.
6. **Pawns:** passed, doubled, isolated, with a pawn hash.
7. **Mop-up**, then **aspiration windows** and **check/recapture extensions**.

8. **Weight tuning**, only after items 2 and 6. Fit few weights to results of Skua's own games, split by game, frozen during matches. Start with material and phase, not hundreds of weights.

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
- Depends on: P5 items 1 to 5 decided. Three search profiles with one shared evaluation: `attack`, `guard`, `deep`.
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
