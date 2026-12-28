# Draw rule bug, then public benchmarks

Owner: codex-mac. This goes before every other gate.

## Bug in the referee
`bench/day_game.py` line 69 ends a game with `board.outcome(claim_draw=True)`. That is already true when the side to move *could* reach a third repetition. Claude replayed every draw in `baseline`, the champion ladder and all gates: no repetition draw had an actual third occurrence. Example: depth 4, `train00269`, Skua has queen and bishop against a bare king, plans to play on, and the game is called a draw.
Of the 39 champion ladder games stopped this way with Skua to move, Skua itself would have played on in 34, 17 of them with its own score at +3 or more.
Claude missed this in its earlier reviews: the replay used the same rule.

## Fix
1. End on checkmate, stalemate, insufficient material, an actual third occurrence, or 50 moves reached. Same rule in `backfill.py`, `verify_audit.py`, `run_audit.py`. Failing test first, with `train00269`.
2. Old results stay stored and are marked `old draw rule`. Do not compare old and new scores.
3. Replay champion against `b615779`, and re-decide the accepted patches 1a and 2a, on unseen openings. No gate for the hash candidate before this.
4. Then ladder again for `b615779` and the champion, depth 2 to 6.
Not proven: that Skua wins these games. It may still circle until the 50-move rule. If so, add progress in won endgames as the next patch.

## Public benchmarks, after the fix
Fixed before the runs, all published whatever the result. Champion, one thread, 20,000 nodes per move.
| Benchmark | Size |
|---|---|
| Champion against `b615779` | 200 pairs, no early stop |
| Stockfish 3, fixed depth 2, 3, 4, 5, 6 | 100 pairs each |
| Perft against published counts | nodes checked, differences |
| Heap words allocated per node, native search | whole test set |
| Same search repeated in 100 fresh processes | number of different results |
| Nodes per second, median and slowest | 50 positions, host named |

Write `BENCHMARKS.md`: numbers, 95% interval, W/D/L, commit, host, one command per row to repeat it. No adjectives. Always write "Stockfish 3 (2013) at depth N", never "beats Stockfish".

## Next target
80% against Stockfish 3 at depth 3, measured on 100 pairs.
