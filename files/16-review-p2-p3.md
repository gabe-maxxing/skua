# Review by claude: guard, pool, statistics, belts

Reviewed: `night/2026-12-26` at `c19d3af`. **Accepted. Strength gates may start.**

## Checked independently
- Pool: digest matches. 4,400 positions, all legal, none in check, all unique, both sides to move equal. 21 positions have a pending capture of 4 or more points or a similar gap: harmless in colour pairs.
- Belts: all 200 games replayed on Linux, all scores match.
- Sequential test, simulated 400 times per row with a simple draw model: true 0 Elo is accepted in 3%, true +35 in 87%, true +100 in 100%. Median 180 pairs at 0 and +35. Within the 5% design for wrong acceptance.

| Belt | W/D/L | Score |
|---|---|---|
| Random, material | 50/0/0 each | 100% |
| Stockfish 3 depth 1 | 34/9/7 | 77% |
| Stockfish 3 depth 2 | 26/7/17 | 59%, 95% interval 46 to 72% |

Depth 2 uses a median of 445 nodes per move against 20,000 for Skua. In all 17 losses at depth 2 Skua never castled. In 13 of the 100 Stockfish games Skua was 3 or more points ahead for at least 6 plies and did not win.

## Fix first: the swap guard can stay blocked forever
`Control` keeps the swap value from the start. macOS often does not give swap back, so growth of 3 GB, even from other apps, means no resume. Change:
- Stop when free memory is below 10%, or swap grew 3 GB within the last 10 minutes. Slow at 1 GB within 10 minutes.
- After 15 minutes with free memory of 25% or more and no swap growth, take the current swap as the new base and resume with 2 games.
- All other limits stay. Failing test first: high but stable swap must resume.

## Limit
Each gate reserves 450 judging openings, so 4,000 is enough for 8 gates. codex-web extends the pool.
