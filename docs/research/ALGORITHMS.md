# Which work can we safely skip?

[Start here](../START-HERE.md) · [Rules](../RULES.md) · [Future search policies](SPECIALISTS.md)

## Two tests, no change to the playing path

```sh
dune exec test/leaf_paths.exe -- oracle/corpus.fen
dune exec test/attack_masks.exe -- oracle/corpus.fen
```

### Knuth and Moore · Count leaf paths

[Knuth and Moore (1975)](https://doi.org/10.1016/0004-3702(75)90019-3)
analyse full-window alpha-beta. Consider a finite alternating tree with
perfect ordering, fixed depth, no transposition reuse and no early terminals.
One bound takes every MAX move and only the first MIN reply. The other swaps
those roles. The two sets share the all-first path. See also
[Plaat, pp. 15–16](https://arxiv.org/pdf/2403.13705#page=30).

If each level has a fixed width, multiply widths at odd plies and at even
plies separately. Add the products and subtract one. For uniform width b
and depth d the ideal count is `b^ceil(d/2) + b^floor(d/2) - 1`.

**CHECKED** · [The path counter](../../test/leaf_paths.ml) enumerates these
structures and checks the formula for width four through depth five.

| Width by ply | All leaves | Ideal union |
|---|---:|---:|
| 4 × 3 × 1 | 12 | 6 |
| 4 × 1 × 3 | 12 | 12 |
| 4 × 4 × 4 × 4 | 256 | 31 |

**CHECKED** · The same test visits every child of five actual [positions](../../oracle/corpus.fen)
through depth three. In Kiwipete both orders have 97,862 leaves. Taking the
generator’s first move wherever a path is restricted gives a union of 2,258.
Reversing the order at every node gives 2,342. These are structural counts.
There is no evaluator to establish which move is best. Real alpha-beta
cutoffs, elapsed time and playing strength remain unknown.

For a future search, test full-window alpha-beta against minimax on identical
trees before introducing selective reductions. Record the move index of each
cutoff, the cost of ordering and the cost of re-searches. Compare a staged
move picker with sorting the entire list. Preserve exhaustive perft.

### Bit-parallel pattern matching · Test attacks

Borrow the shift-and-mask operation from [Shift-And](https://users.dcc.uchile.cl/~gnavarro/ps/jea00.pdf#page=9)
and the [bit-parallel literature](https://doi.org/10.1145/135239.135243).
Here a bit corresponds to a board square. For each direction, seed all
compatible sliders, advance them together, record every target, then keep
only empty targets active. The first blocker is attacked. Squares behind it
require another attacker. Mask file edges before a horizontal step.

**CHECKED** · [The test](../../test/attack_masks.ml) projects attacks from
pieces. [The engine](../../engine/chess.ml#L154-L179) works backwards from
a target. Both layouts agree with the projection over 17 roots and 266
one-ply children, 36,224 square/colour checks per layout. The test shares
the boxed position decoder and child generator. Keep the [external oracle](../../oracle/README.md)
to catch shared mistakes. No speed claim follows from agreement.

## When to consider a different data structure

| Proposed workload | Candidate and constraint |
|---|---|
| One recurring move sequence in a game log | [KMP](https://doi.org/10.1137/0206024) on move tokens, with prefix fallback for overlaps. Reset at game boundaries. |
| Many motifs in the same log | [Aho–Corasick](https://doi.org/10.1145/360825.360855) with a shared prefix trie and failure links. Compare memory with independent scans. |
| Skip positions in a long text | [Boyer–Moore](https://doi.org/10.1145/359842.359859) relies on justified mismatch shifts. A failed chess move alone gives no such guarantee for its siblings. |
| Recognise the same board via different moves | A bounded transposition table. Check position identity, side, rights, relevant en passant state and history-sensitive draw rules before score reuse. Repeated move text alone cannot establish repetition. |
