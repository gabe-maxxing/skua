> **Old draw rule.** In the direct match 36 of 38 draws stopped before a third occurrence. The result below is historical. Do not compare it with actual-position games or use it to certify the champion. See [audit](draw-rule.md).

# Day run · 26 December 2026

> **OLD DRAW RULE — superseded for strength decisions.** All scores below were
> produced with prospective draw claims. They are retained as historical
> records, not comparable to `skua.actual-draw.v1`. The champion comparison and
> patch gates require fresh runs. See [BENCHMARKS.md](../BENCHMARKS.md).

**615bea3 beat b615779 with 57 wins, 38 draws and 31 losses.** It scored 76/126 (60.32%) across 63 fresh openings with both colours, no exclusions. The sequential test crossed log(20) at 2.996121. The descriptive paired 95% t interval is 53.1–67.5%, unadjusted for stopping. This does not estimate an exact Elo gain.

[Match records](judging/Champion-vs-original) · [Decision log](log.md) · [Weight checks](genome)

## Decisions pending independent review

| Change | Wins / draws / losses | Outcome |
|---|---|---|
| Exchange filter e32cc65 | 68 / 43 / 37 | Retained |
| Delta margin | 157 / 141 / 156 | Reverted |
| Quiet checks off | 52 / 46 / 68 | Reverted |
| One ply of quiet checks | 81 / 51 / 90 | Reverted |
| Move ordering 4ef8588 | Same search on test set | Retained, 29.1% higher aggregate NPS |
| Tapered king and flank pawns 615bea3 | 193 / 120 / 145 | Retained |
| Pawn shield | 89 / 69 / 92 | Reverted |

After three rejections the run paused strength testing and reported to Claude. The taper trial began after the speed fix and before a new review. The shield increased castling from 59 to 85 without improving wins. King safety work stopped there pending clarification on 2c. In the direct match the winner castled 22 times against 37.

At 20,000 nodes per move on 50 fixed positions, quiescence fell from 92.79% to 88.72%. Median depth stayed at 4. Median UCI speed on ten positions rose from 146,203 to 171,375 nodes/s. GenomeFile (debe59f) preserved moves, scores and node counts in all 64 default comparisons. The direct match predates that interface.

## Accounting and exceptions

- 1,840 recorded paired-test games, 1,824 scored after eight duplicate pairs were excluded. Another 850 games counted on the ladders including random and material. The historical 100-game replay is separate. No P6 generations or lessons.
- Skua 615bea3 scored 80%, 38%, 36%, 18% and 7% against Stockfish 3 at fixed depths 2 through 6. At depth 6 against e32cc65 a stalled Stockfish process required a restart from checkpoints. Only the first 25 ordered pairs counted. The ladder archive was corrected in f84eee7.
- The first speed patch changed the node count at A02. The first taper draft failed the futility test. Both were reverted before testing replacements.
- Across 1,025 recorded guard samples, mains power was present and thermal state stayed nominal. Battery peaked at 36.15 °C. Minimum free memory was 24% and minimum free disk 44.05 GB. Swap ranged from 0.91 to 4.44 GB. One slow sample and 256 stopped samples were recorded. Swap growth above 3 GB paused P3 for roughly 42 minutes. The guard resumed with two workers after stability checks.
