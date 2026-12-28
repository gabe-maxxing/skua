# Old draw rule · 2026-12-28

All records under baseline, belts, ladder and judging through commit 579ef25, plus P5-3-tt, use the old draw rule. Keep these records separate from actual-position-v1. The original reports and verdicts are historical.

Of 2,790 archived games, 648 were recorded as draws. Replaying all drawn endpoints found 612 games stopped before an actual third occurrence and 7 before the fifty-move threshold. The other 29 were terminal. A claimable draw is not evidence that the side to move would have claimed it.

The interrupted hash test is retired without a verdict. The first 57 pairs contained 38 premature draws. All 450 reserved openings remain excluded. No missing moves were inferred.

## Counts by archive

The last two fields where present count premature draws.

```text
night/baseline {'games': 100, 'draws': 2, 'THREEFOLD_REPETITION': 2}
night/belts/material {'games': 50}
night/belts/random {'games': 50}
night/belts/sf3-depth-1 {'games': 50, 'draws': 9, 'THREEFOLD_REPETITION': 9}
night/belts/sf3-depth-2 {'games': 50, 'draws': 7, 'THREEFOLD_REPETITION': 7}
night/belts/sf3-depth-3 {'games': 50, 'draws': 9, 'THREEFOLD_REPETITION': 8, 'FIFTY_MOVES': 1}
night/belts/sf3-depth-4 {'games': 50, 'draws': 13, 'THREEFOLD_REPETITION': 13}
night/belts/sf3-depth-5 {'games': 50, 'draws': 3, 'THREEFOLD_REPETITION': 3}
night/judging/Champion-vs-original {'games': 126, 'draws': 38, 'THREEFOLD_REPETITION': 36}
night/judging/P5-1a {'games': 148, 'draws': 43, 'THREEFOLD_REPETITION': 42}
night/judging/P5-1b {'games': 464, 'draws': 144, 'THREEFOLD_REPETITION': 135}
night/judging/P5-1c-0 {'games': 166, 'draws': 46, 'THREEFOLD_REPETITION': 40, 'FIFTY_MOVES': 1}
night/judging/P5-1c-1 {'games': 224, 'draws': 51, 'THREEFOLD_REPETITION': 47, 'FIFTY_MOVES': 1}
night/judging/P5-2a {'games': 462, 'draws': 121, 'THREEFOLD_REPETITION': 115, 'FIFTY_MOVES': 1}
night/judging/P5-2b {'games': 250, 'draws': 69, 'THREEFOLD_REPETITION': 68}
night/ladder/615bea3/sf3-depth-2 {'games': 50, 'draws': 6, 'THREEFOLD_REPETITION': 6}
night/ladder/615bea3/sf3-depth-3 {'games': 50, 'draws': 10, 'THREEFOLD_REPETITION': 9}
example night/ladder/615bea3/sf3-depth-4 8/5K2/2q5/4b3/4k3/8/8/8 b - - 9 92 True True
night/ladder/615bea3/sf3-depth-4 {'games': 50, 'draws': 18, 'THREEFOLD_REPETITION': 16}
night/ladder/615bea3/sf3-depth-5 {'games': 50, 'draws': 8, 'THREEFOLD_REPETITION': 7, 'FIFTY_MOVES': 1}
night/ladder/615bea3/sf3-depth-6 {'games': 50, 'draws': 7, 'THREEFOLD_REPETITION': 6, 'FIFTY_MOVES': 1}
night/ladder/e32cc65/sf3-depth-2 {'games': 50, 'draws': 11, 'THREEFOLD_REPETITION': 11}
night/ladder/e32cc65/sf3-depth-3 {'games': 50, 'draws': 11, 'THREEFOLD_REPETITION': 10, 'FIFTY_MOVES': 1}
night/ladder/e32cc65/sf3-depth-4 {'games': 50, 'draws': 12, 'THREEFOLD_REPETITION': 12}
night/ladder/e32cc65/sf3-depth-5 {'games': 50, 'draws': 7, 'THREEFOLD_REPETITION': 7}
night/ladder/e32cc65/sf3-depth-6 {'games': 50, 'draws': 3, 'THREEFOLD_REPETITION': 3}
archived Counter({'games': 2790, 'draws': 648, 'THREEFOLD_REPETITION': 612, 'FIFTY_MOVES': 7})
paused {'games': 114, 'draws': 38, 'THREEFOLD_REPETITION': 38}

```
