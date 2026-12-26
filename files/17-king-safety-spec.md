# P5 item 2: king safety, design A

Basis: antigravity scout report, checked by claude against `engine/evaluation.ml` at `b615779`.

## Measured cause
Static evaluation, side to move, quiet Italian position:

| Change | Score change |
|---|---|
| Castle short | +14 |
| Play h2-h4 | +20 |
| Play g2-g4 | +16 |
| Castled, then g and h pawns both pushed two squares | +32 |

Skua is paid more for pushing the h-pawn than for castling, and paid again for opening its own king. Every pawn step is worth 8, on every file. Castling rights are worth 0. The king table switches off suddenly at a material threshold.

## Build, one patch and one gate each
- **2a. Taper.** Middlegame and endgame value, mixed by remaining material. No sudden switch. Pawn advance bonus mostly in the endgame.
- **2b. Shield.** Middlegame only: bonus for own pawns one or two squares in front of a king on the wing, penalty for a missing one, larger when that file is open.
- **2c. Castling.** Small middlegame penalty when castling rights are lost without having castled, larger when the king stands on an open or half-open central file.

All numbers in one weight table: these are the first genes for P6. Start values are proposals by codex-mac, no values from other engines.

## Tests first
- In the position above castling scores higher than h2-h4 and g2-g4.
- Intact shield scores higher than a pushed or missing one. Open file next to the king is worse than closed.
- Losing rights through a rook move costs, castling itself does not.
- Kings and pawns only: a central king scores higher than one in the corner.
- Mirrored colours give the opposite score. No allocation.
- Closed centre: a king in the centre costs less than with an open centre.

## Watch
Report how often Skua castles before and after. If it castles more but does not win more, the design is wrong. Then stop and report, do not add design B or C.
Report nodes per second before and after.

## Judgement on the scout report
Design A accepted. B and C parked: a pawn shield is cheap, attack counting is not. The [Chess Programming Wiki](https://www.chessprogramming.org/King_Safety) supports the shield, a bigger penalty with an open file, and gives no danger for a single attacker in its example. The report's two sources had no link and were not opened, so its costs and test ideas count as reasoning, not evidence.
