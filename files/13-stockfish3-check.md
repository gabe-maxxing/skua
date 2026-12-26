# Check of the Stockfish 3 test

Source: codex-mac report, 2026-12-26, b615779 against Stockfish 3, `go nodes 20000`. Claude replayed all 622 games from the report.

## Confirmed
- 0 wins, 4 draws, 618 losses, all losses by checkmate. All moves legal.
- 602 different games out of 622. Stockfish 3 varies because its node limit is checked by a timer. Still only 50 start positions, so results stay clustered per opening.

## Limits of this test
- Not an equal budget: Stockfish 3 used a median of 22,299 nodes and up to 207,470. Skua never exceeded 20,000.
- No Elo from this score. Do not repeat this match: at 0.3% it cannot show whether a patch helps.

## Unique games
| Observation | Count |
|---|---|
| Skua never castled | 340 of 602 |
| Median move from which Skua stays 3 or more points of material down | 29 |
| That point reached by move 15 / by move 20 | 10 / 72 of 598 losses |
| Skua was 2 or more points ahead for at least 4 plies and still lost | 50 of 598 |

Material only, no engine evaluation. Same direction as the Stockfish 19 post-mortem in `files/09-game-postmortem.md`: king safety and tactics first.

## Change to P3
A low node limit does not work for Stockfish 3, because the timer lets it overshoot by a lot. Use **fixed depth** instead: `go depth 1`, 2, 3, 4, 5, 6. Check first that the same position gives the same move and node count twice. Log its nodes per move.
Run 25 pairs per rung from new openings, start at depth 1, and stop at the first rung where Skua scores below 10%. The working belt is the rung nearest 50%.
Stockfish 3 remains an external opponent only: no code, weights or training labels from it.
