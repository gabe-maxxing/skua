# Post-mortem of the 100 games

Source: `bench/out/stockfish_moves.csv`, `stockfish_games.csv` and PGN at `b615779`. Written by claude, 2026-12-26.
Both sides had 20,000 nodes per move. Skua used all three cuts.

**Method.** The scores Stockfish logged during its own moves serve as the reference. "Lost" = Stockfish at +300 or more and never again below +200. The decisive move is the Skua move with the largest drop before that point. Rule-based labels, not a human review. Scores at 20,000 nodes are noisy.
**Use.** Diagnosis only. Do not tune weights on these scores or put them in the error ledger.

| Category | Games | Rule |
|---|---:|---|
| Tactics | 31 | Drop of 150+ and 2+ points of material gone within 4 moves |
| Big mistake, king in centre | 27 | Drop of 150+, no quick material loss, king on the d, e or f file of the back rank |
| Big mistake, other | 12 | As above, king elsewhere |
| King attack | 5 | Drop of 150+, no quick material loss, mate announced within 8 moves |
| Slow squeeze | 23 | No single drop of 150 |
| Draw | 2 | Threefold repetition while Stockfish scored itself +869 or more |

**Patterns in the 98 losses**
- All ended in checkmate. Median game: 56 plies. Median move at which the game was lost: 12.
- Skua castled during 27 games, had already castled in 14 and never castled in 57. Stockfish: 62, 15 and 21.
- In 69 games Skua scored itself 0 or better at the decisive move. Median delay before it saw -300: 9.5 moves.
- With 500,000 nodes Skua picks another move in 69 of the 98 decisive positions, but in 82 it still scores itself -50 or better. More depth alone does not fix its judgement.
- 43 decisive moves were pawn moves, 27 of them on the a, b, g or h file. Pawn moves were 36% of all Skua moves before the loss.

**Open.** Why did Stockfish repeat in winning positions in 008-W and 043-B? Check that the runner sends the full move history.

| Game | Colour | Result | Category | Move | Skua played | Reply | Drop (cp) | Skua thought (cp) | King in centre | Castled | Plies |
|---|---|---|---|---:|---|---|---:|---:|---|---|---:|
| 001-B | black | L | Tactics | 13 | Qc1+ | Ke2 | 484 | 72 | no | no | 33 |
| 001-W | white | L | Big mistake, king in centre | 12 | bxa6 | Rxa6 | 249 | 2 | yes | yes | 100 |
| 002-B | black | L | Tactics | 9 | Bf5 | Re1+ | 514 | 216 | yes | no | 35 |
| 002-W | white | L | Big mistake, king in centre | 15 | Ra4 | a5 | 179 | -22 | yes | no | 58 |
| 003-B | black | L | Big mistake, king in centre | 21 | b5 | Red4 | 280 | -4 | yes | no | 125 |
| 003-W | white | L | Slow squeeze | 16 | a3 | f5 | 132 | 20 | no | yes | 92 |
| 004-B | black | L | Big mistake, king in centre | 6 | a5 | c3 | 384 | -2 | yes | yes | 43 |
| 004-W | white | L | Big mistake, king in centre | 9 | h4 | Ng3 | 507 | 18 | yes | no | 72 |
| 005-B | black | L | Big mistake, king in centre | 13 | Bb4 | Bg5 | 211 | -6 | yes | no | 75 |
| 005-W | white | L | Slow squeeze | 11 | h4 | Re8+ | 125 | 46 | yes | no | 90 |
| 006-B | black | L | Big mistake, other | 10 | Nf6 | O-O | 214 | 86 | no | no | 43 |
| 006-W | white | L | Tactics | 9 | Nc3 | Nh5 | 236 | 22 | yes | no | 44 |
| 007-B | black | L | King attack | 13 | O-O | g4 | 212 | 2 | yes | yes | 37 |
| 007-W | white | L | Big mistake, king in centre | 18 | Rxb6 | Bxc2 | 313 | 28 | yes | no | 58 |
| 008-B | black | L | Big mistake, king in centre | 15 | a5 | Nb5 | 223 | 50 | yes | yes | 73 |
| 008-W | white | D | Repetition by Stockfish | | | | | | | | 65 |
| 009-B | black | L | Slow squeeze | 9 | g5 | Nxf5 | 137 | 2 | yes | no | 43 |
| 009-W | white | L | Tactics | 13 | f4 | Bb4 | 381 | 24 | yes | no | 106 |
| 010-B | black | L | Big mistake, king in centre | 6 | Qxd4 | Qxd4 | 192 | 40 | yes | yes | 51 |
| 010-W | white | L | Slow squeeze | 10 | c4 | Bxf4 | 109 | -72 | yes | yes | 80 |
| 011-B | black | L | Slow squeeze | 17 | Qe3 | Qf5 | 88 | 174 | yes | no | 57 |
| 011-W | white | L | Slow squeeze | 13 | Qd3 | dxe5 | 90 | -40 | no | yes | 56 |
| 012-B | black | L | Tactics | 14 | Rb8 | Rd1+ | 506 | 168 | yes | no | 49 |
| 012-W | white | L | Tactics | 9 | dxc5 | Qxb2 | 373 | 40 | yes | yes | 108 |
| 013-B | black | L | Big mistake, king in centre | 12 | f5 | Bxc6+ | 181 | 38 | yes | no | 51 |
| 013-W | white | L | King attack | 19 | a4 | Rd4 | 154 | 94 | no | yes | 52 |
| 014-B | black | L | Slow squeeze | 11 | b5 | axb6 | 84 | 74 | yes | no | 63 |
| 014-W | white | L | Big mistake, king in centre | 10 | cxb5 | Qxd4 | 356 | 40 | yes | no | 44 |
| 015-B | black | L | Big mistake, king in centre | 8 | Bh6 | Bxh6 | 187 | -42 | yes | no | 51 |
| 015-W | white | L | Tactics | 15 | b4 | Ne6 | 190 | 66 | yes | yes | 52 |
| 016-B | black | L | Slow squeeze | 7 | f5 | e5 | 122 | -36 | yes | no | 65 |
| 016-W | white | L | Big mistake, king in centre | 12 | O-O-O | O-O | 330 | 34 | yes | yes | 50 |
| 017-B | black | L | Big mistake, other | 16 | b5 | Qa2 | 156 | 26 | no | before start | 97 |
| 017-W | white | L | Tactics | 10 | cxd5 | e4 | 183 | 148 | yes | no | 48 |
| 018-B | black | L | Slow squeeze | 8 | Qxd4 | Bxc6+ | 133 | -10 | yes | no | 29 |
| 018-W | white | L | Big mistake, king in centre | 8 | Qa4+ | Bd7 | 366 | -10 | yes | no | 48 |
| 019-B | black | L | Slow squeeze | 9 | Bf5 | Ne5 | 112 | -24 | yes | no | 75 |
| 019-W | white | L | Tactics | 10 | Qxb7 | Na5 | 609 | 72 | yes | yes | 94 |
| 020-B | black | L | Tactics | 10 | b5 | dxc4 | 313 | 24 | yes | yes | 87 |
| 020-W | white | L | Tactics | 11 | Qa4 | Bd7 | 597 | 74 | yes | no | 44 |
| 021-B | black | L | Slow squeeze | 11 | g5 | Be3 | 96 | 24 | yes | yes | 53 |
| 021-W | white | L | Tactics | 12 | Qe3 | e5 | 401 | 32 | no | yes | 142 |
| 022-B | black | L | Tactics | 12 | Bf5 | c5 | 558 | -26 | yes | no | 43 |
| 022-W | white | L | Tactics | 15 | Qe2 | Nxe5 | 336 | 20 | no | no | 46 |
| 023-B | black | L | Slow squeeze | 10 | b4 | Na4 | 141 | -24 | yes | no | 45 |
| 023-W | white | L | Big mistake, other | 16 | h4 | Nxe3 | 328 | 78 | no | yes | 88 |
| 024-B | black | L | Big mistake, king in centre | 8 | Qa4 | c4 | 283 | 126 | yes | no | 57 |
| 024-W | white | L | Big mistake, other | 15 | h4 | e5 | 248 | -8 | no | no | 100 |
| 025-B | black | L | Big mistake, king in centre | 6 | d5 | exd5 | 277 | 48 | yes | yes | 93 |
| 025-W | white | L | Big mistake, king in centre | 11 | dxc4 | Re8 | 329 | 270 | yes | no | 174 |
| 026-B | black | L | Big mistake, king in centre | 8 | h5 | d4 | 171 | 46 | yes | yes | 71 |
| 026-W | white | L | Tactics | 17 | Qh5 | f6 | 333 | 14 | no | before start | 94 |
| 027-B | black | L | Tactics | 10 | Ke8 | Re1 | 436 | 58 | yes | no | 37 |
| 027-W | white | L | Big mistake, king in centre | 8 | Nb5 | Qxg5 | 311 | 12 | yes | no | 44 |
| 028-B | black | L | Big mistake, other | 7 | a5 | c3 | 171 | 20 | no | before start | 41 |
| 028-W | white | L | King attack | 26 | c4 | Rg6+ | 334 | 78 | no | before start | 56 |
| 029-B | black | L | Big mistake, king in centre | 8 | Be6 | c5 | 233 | 48 | yes | no | 39 |
| 029-W | white | L | Big mistake, other | 17 | Qxd5 | Qxd5 | 361 | -22 | no | yes | 92 |
| 030-B | black | L | Tactics | 13 | c6 | hxg6 | 359 | -68 | yes | no | 41 |
| 030-W | white | L | Big mistake, king in centre | 9 | Nxg4 | Ng3 | 336 | 136 | yes | no | 34 |
| 031-B | black | L | Big mistake, king in centre | 11 | Nxe5 | Qf4 | 468 | 112 | yes | no | 59 |
| 031-W | white | L | Tactics | 17 | Ne2 | Bxf3 | 311 | 138 | yes | no | 52 |
| 032-B | black | L | Slow squeeze | 7 | cxd4 | cxd4 | 95 | 76 | yes | no | 45 |
| 032-W | white | L | Slow squeeze | 11 | gxh5 | Nf5 | 124 | 38 | yes | yes | 80 |
| 033-B | black | L | Tactics | 10 | cxd4 | Nfxd4 | 428 | -170 | yes | no | 39 |
| 033-W | white | L | Big mistake, other | 15 | Kh1 | Nec6 | 210 | -18 | no | yes | 114 |
| 034-B | black | L | Big mistake, king in centre | 10 | Be4 | Nxe4 | 212 | -30 | yes | no | 127 |
| 034-W | white | L | Tactics | 14 | f3 | Ne3 | 583 | 18 | yes | no | 52 |
| 035-B | black | L | Slow squeeze | 6 | e5 | Nf5 | 108 | -38 | yes | no | 47 |
| 035-W | white | L | Slow squeeze | 11 | a4 | b4 | 135 | 96 | yes | no | 48 |
| 036-B | black | L | Slow squeeze | 11 | h4 | f4 | 90 | 24 | yes | no | 65 |
| 036-W | white | L | Tactics | 8 | Qd2 | exf4 | 467 | -128 | yes | yes | 40 |
| 037-B | black | L | Slow squeeze | 13 | Qb6 | f5 | 92 | 16 | yes | no | 63 |
| 037-W | white | L | Big mistake, king in centre | 13 | Qd3 | Ba6 | 308 | -16 | yes | no | 52 |
| 038-B | black | L | Tactics | 16 | h5 | c5 | 504 | 32 | no | before start | 65 |
| 038-W | white | L | King attack | 16 | Qxc6 | Rxb2 | 335 | 166 | yes | no | 40 |
| 039-B | black | L | Tactics | 8 | Nxc3 | Qxf5 | 484 | 44 | yes | no | 41 |
| 039-W | white | L | Big mistake, other | 17 | Rf3 | Qxd4+ | 377 | -60 | no | yes | 66 |
| 040-B | black | L | Tactics | 8 | Be6 | d5 | 571 | -34 | no | before start | 83 |
| 040-W | white | L | Tactics | 10 | Qd4 | Bf5 | 371 | 118 | yes | no | 36 |
| 041-B | black | L | Tactics | 9 | Bf5 | Rxh7 | 435 | -2 | yes | no | 39 |
| 041-W | white | L | King attack | 18 | h6 | Bf8 | 182 | 156 | yes | no | 44 |
| 042-B | black | L | Slow squeeze | 13 | Nb6 | Bd3 | 96 | -38 | no | before start | 57 |
| 042-W | white | L | Big mistake, king in centre | 15 | g4 | Bb7 | 168 | 26 | yes | no | 96 |
| 043-B | black | D | Repetition by Stockfish | | | | | | | | 30 |
| 043-W | white | L | Big mistake, king in centre | 9 | a3 | cxd4 | 337 | 6 | yes | no | 56 |
| 044-B | black | L | Slow squeeze | 11 | Qa6 | Nxc5 | 116 | -38 | yes | no | 35 |
| 044-W | white | L | Tactics | 12 | Be4 | exf4 | 420 | 56 | no | no | 44 |
| 045-B | black | L | Tactics | 10 | Bd7 | Ne5 | 210 | 168 | no | before start | 75 |
| 045-W | white | L | Big mistake, other | 9 | Qa4 | Nbd7 | 448 | -12 | no | before start | 48 |
| 046-B | black | L | Slow squeeze | 12 | Qd5 | Qc3 | 92 | 18 | no | before start | 109 |
| 046-W | white | L | Slow squeeze | 19 | b3 | Kh8 | 80 | 6 | no | before start | 92 |
| 047-B | black | L | Big mistake, other | 10 | Qd6 | g5 | 186 | -64 | no | before start | 65 |
| 047-W | white | L | Tactics | 14 | Nxe6 | fxe6 | 342 | 140 | yes | no | 40 |
| 048-B | black | L | Big mistake, king in centre | 8 | Be6 | d5 | 521 | 10 | yes | yes | 57 |
| 048-W | white | L | Tactics | 11 | Bb5+ | c6 | 178 | 116 | yes | yes | 184 |
| 049-B | black | L | Tactics | 11 | Nb4 | Rad1 | 162 | 84 | yes | no | 55 |
| 049-W | white | L | Slow squeeze | 16 | f4 | h5 | 68 | 60 | yes | yes | 60 |
| 050-B | black | L | Big mistake, other | 9 | Qd6 | b4 | 239 | 24 | no | before start | 61 |
| 050-W | white | L | Big mistake, other | 16 | Bxd4 | Nxd4 | 159 | 32 | no | before start | 86 |
