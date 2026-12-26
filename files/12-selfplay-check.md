# Check of the 10-minute self-play test

Source: codex-mac report, 2026-12-26, b615779 against itself, 20,000 nodes, on battery. Claude replayed the 50 listed move sequences.

## Confirmed
- 50 of 50 sequences legal, final positions and lengths match, all 40 decisive games end in checkmate. The report lists 184 games, 91 complete pairs, each 1-1.
- About 1,023 games per active hour at 3 parallel, 1,404 at 5. No crash, swap growth or thermal slowdown.

## Must be fixed before any gate
**The opening file is too small.** Both engines are deterministic at fixed nodes, so replaying an opening gives the same game. The 50 openings gave 50 sequences, and two pairs of openings transpose into the same final position: O12 with O37, O17 with O42. That leaves about 48 independent pairs, while a gate may need 400. Repeats look like extra evidence and are none.

Required, as part of P2:
1. Seeded opening generator in handwritten OCaml: random legal plies from the start position, no check, no immediate mate, both sides to move represented.
2. Keep positions where a Skua search at 20,000 nodes scores within 100 centipawns. No Stockfish scores.
3. Remove duplicates by position key. At least 2,000 openings, split by seed into separate training and judging sets. Commit the seed and SHA-256.
4. In each match, drop pairs whose games transpose into an already counted game, and report how many. An opening is never used twice in one match.
5. Judging openings are used once per final test and then moved to the training set.
The limits 100 and 2,000 are proposals.

## Lessons, unique games only
| Observation | Count | Use |
|---|---|---|
| Decisive | 40 of 50 | Self-play gives wins and losses to learn from |
| Draws by repetition | 10 | One is a missed win: O47, queen against bishop, checked in a circle |
| Slow conversion | O31 needed 86 plies from a lasting lead of 5 points to mate | Mop-up evaluation, P5 item 7 |
| King never castled | 37 of 100 sides | P5 item 2 |
| Only the winner castled / only the loser castled | 11 / 5 | Points the same way, too few games to prove it |

Store O47 and O31 as regression positions.

## Open risk
The test ran on battery: 94% to 83% in 10 minutes. Battery temperature rose from 28.2 to 32.9 °C and had not levelled off. Stable for hours is `OPEN`. The guard decides, on mains power.
