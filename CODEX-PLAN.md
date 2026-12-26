# CODEX-PLAN

Status: **APPROVED by Gabriel, 2026-12-26 ("lets go").** Order: P1, P2, P3, P5 items 1 and 2, then P6. Claude reviews after P1, after P2 with P3, and after every accepted strength patch. Codex continues with the next item while waiting only if it does not depend on the review.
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
- No gate starts before the opening generator in `files/12-selfplay-check.md` exists. A repeated opening is the same game, not new evidence.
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
- Add Stockfish 3 at fixed depth 1 to 6 as rungs, see `files/13-stockfish3-check.md`. Never use its node limit.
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

8. **Weight tuning** happens through the generations in P6.

Parked: multi-cut and singular extensions, until move ordering is accepted.

- Reorder only on evidence from P6 or the parked list. Tell claude why.

## P6. Generations: lessons, breeding, selection
From Gabriel: every 100 games must teach at least 100 lessons, strengths are reinforced, and better versions have children.
- Depends on: P2, P5 items 1 and 2 decided. Breeding before those would only tune around known holes.
- One generation = play, learn, breed, select. Nothing changes during a match.

### Play
100 games in 50 colour-swapped pairs: 40 games against the previous champion, 40 on the working belt, 20 against older champions. New openings each generation. Skua needs wins to learn from: the first 100 games had none.

### Learn: `lessons/gen-NNN.jsonl`, append-only
Replay with Skua itself at 20x nodes. Take up to two lessons per game, so up to 200:
- **Weakness:** the first move that deeper search rates at least 100 centipawns worse.
- **Strength:** the most valuable good move. Deeper search confirms it, and the second-best move is at least 100 centipawns worse.

Fields: `lesson_id, generation, game_id, kind, fen, played, preferred, gap, phase, motif, gene_group, champion_sha, split`. Label `SELF-JUDGED`.
- Target: 100 **distinct** lessons. Same motif and nearly the same position count once. Below 100: play more games. Never fill up with weak or repeated lessons.
- Split by game: 80% visible, 20% hidden. Breeding never sees the hidden part.
- Each generation gets one page, `lessons/gen-NNN.md`: counts per motif and gene group, top three weaknesses, top three strengths.
- A lesson is evidence, not a rule. Never store "in this position play this move" in the engine.
- The 98 Stockfish-scored positions in `files/09` are diagnosis only. Build generation 0 again from the same games with Skua's own judgement.

### Regression shield, two halves
- **Never again:** up to 200 confirmed weaknesses that are now solved.
- **Never lose:** up to 200 confirmed strengths.
- Fixed node limit, before every match. A child that loses clearly more than its parent is not played. The shield rejects, it never accepts.

### Genome
A versioned text file of integers, read once at start into fixed arrays. No allocation in search. Every gene has a minimum, maximum and step.

| Gene group | Content |
|---|---|
| Material | Piece values, phase |
| Placement | A few parameters per piece table, not 64 loose squares |
| Pawns | Passed, doubled, isolated, advance |
| King | Shield, open files, centre penalty, attack units |
| Activity | Mobility per piece |
| Search | Null-move, reduction and margin values |

Keep it below about 60 genes. First test: the genome holding today's values gives identical node counts.

### Breed
Parents: the champion and the three best different survivors. 12 children, fixed seed, all logged:
- 4 by **crossover:** each gene group comes whole from one parent, so genes that work together stay together.
- 4 by crossover plus mutation.
- 3 by mutation of the champion. Pick the gene groups named most by the visible weaknesses. Groups named by strengths mutate with half the step size.
- 1 random explorer with large steps, against getting stuck.

Mutation changes 1 to 3 gene groups, step from a normal distribution, clipped to the bounds.

### Select
1. Shield: discard bad children.
2. 20 pairs each at 2,000 nodes per move. Keep the best 4. This ranks roughly and proves nothing.
3. 60 pairs each at 5,000 nodes on new openings. Keep the best 1 as challenger, the next 2 as parents.
4. **Final:** challenger against champion at 20,000 nodes, the standard sequential test, at most 400 pairs, new openings, hidden lessons reported.
5. Win = new champion. No win = champion stays, survivors remain parents. A generation without progress is a normal result.

- After three generations without a new champion, stop breeding and return to P5: the engine lacks a feature that numbers cannot replace.
- Every fifth generation the champion plays generation 0 and climbs the belts, to detect going round in circles.
- Rough cost at 182,000 nodes/s and 80 plies per game: about 2.5 hours on one core per generation, plus replay. Measure it.
- Failing tests first: a changed seed, a missing parent or an edited old lesson file must be detected.

Basis: genetic algorithms tuned both the evaluation and the search of a chess program with strong results ([David et al.](https://arxiv.org/abs/1711.08337)). Their evaluation learned from human grandmaster games, not from self-play, so transfer to this setup is `OPEN`.

### P6b. Cooking: unattended runs
- One command, `bench/cook --generations N --hours H --jobs J --seed S --out DIR`, on macOS and Linux. Games run in parallel, each engine stays on one thread.
- Save after every finished pair. A stopped run resumes without repeating or losing pairs. Test it by killing the process.
- Fixed node limits only, so results do not depend on the speed of the machine. Speed measurements stay on one quiet machine.
- Record host, core count, OCaml version and all binary hashes. Refuse to mix runs with different engine hashes.
- First run the ablation on the host. Node counts must equal the stored ones, otherwise stop.
- Hosts in order: the Mac with the guard from `files/11-night-shift-mac.md`, the Linux laptop Corvus Nightfall once found, then a Kaggle CPU notebook as extra capacity. No GPU: this engine cannot use one.
- On Kaggle: no GitHub token in the notebook. Read the public repository, write to the notebook output, publish from the Mac after checking hashes.

## P7. The dragon: specialists, not a parliament
- Depends on: P5 items 1 to 5 decided. Three search profiles with one shared evaluation: `attack`, `guard`, `deep`.
- Later they can evolve as three species: crossover of search genes inside a species only.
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
