# Personalities: playing styles that learn from lost games

Approved goal by Gabriel, 2026-12-30. Builds on the GenomeFile option and `bench/cook`. Status: PROPOSED design, nothing built yet.

## What a personality is
One genome file: the same engine, other weights. No separate code, no language model in play. The name is a label for a style, never a claim that it plays like that person.

| File | Style | Weights that move |
|---|---|---|
| `tal` | Attack | More for activity and open lines at the enemy king, less for material |
| `petrosian` | Guard | More for king shelter and solid pawns |
| `capablanca` | Endgame | More for king activity and passed pawns when few pieces remain |
| `sunzi` | Patience | More for mobility, small steps, no early pawn pushes |
| `napoleon` | Tempo | More for development and quick central control |

Weights are set by hand as proposals, then tuned by games. No values from other engines.

## Learning from mistakes
1. After each match store one lesson per lost game: position before the turning point, move played, type of mistake.
2. Split lessons by opening into training and hidden sets.
3. Breed: a child inherits weight groups from two parents, with small mutations. A lesson type that costs one style most points decides which group mutates.
4. A child is kept only if it does not repeat hidden mistakes more often than its parent **and** wins its paired gate.

## Proof that it is real
- Style test: on 500 fixed positions each pair of personalities must choose a different move clearly more often than two copies of the same one, which is 0.
- Strength: round robin, 100 pairs per pairing, unseen openings. Publish the table.
- Choosing a personality per opponent comes last, after both tests pass, with its own gate against the single best one.

## Order
1. codex-web: finish the match queue and publish it.
2. codex-mac: add missing weight groups to the genome (passed pawns, king shelter, development). Built-in values keep node counts identical.
3. codex-web: `bench/cook`, style test, round robin.
