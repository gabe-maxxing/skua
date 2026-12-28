# Skua audit protocol

The audit gate and reported measurements belong to this exact branch and run.
They do not change the historical Phase 0 measurements. No result here is a
proof of search or selective pruning correctness.

## Replay

Use the OCaml and Python dependencies pinned in the repository README. Python
and python-chess are audit/oracle dependencies only; Skua's playing loop is OCaml.

```sh
make audit-export
# Or, after a fresh release build and invariant check:
python3 bench/run_audit.py --budget depth --depth 4 --hash-mb 16 --threads 1 --seed 20261225
python3 bench/test_audit.py
```

The helper defaults to `_build/default/engine/skua.exe`,
`_build/default/test/test_invariants.exe`, and
`_build/default/test/test_search.exe` (override with `--search-tests`). It reruns
both test executables with `--json`. The invariant gate requires boolean
`perft_ok`, `roundtrip_ok`, `zobrist_ok`; the search gate requires `search_ok`,
`pvs_reference_ok`, `terminals_ok`, `budget_cancel_ok`, `pv_legality_ok`,
`determinism_ok`, `tt_bounds_context_ok`, all true. A failed gate returns a
nonzero exit status and writes a failed report; no benchmark searches or match
results are substituted. Every emitted test counter, finite scope and allocation
measurement is retained in the summary and raw JSON. Compiler command lines come from
`_build/skua-audit-build.log` (preferred) or `_build/log`. A missing/stale native
link log is explicitly unverified. Whole compiler lines are retained in the raw
export, with local path prefixes redacted.

`--budget nodes --nodes 100000` and `--budget movetime --movetime 100` select
alternative per-search limits. Every variant/opponent gets the same declared
limit, one thread and requested TT size. Equal depth/node counts are not equal
CPU work across engines. Wall time and movetime outcomes depend on scheduling;
node/depth inputs, FENs, run ordering and seed are fixed. Unsupported threads,
invalid FENs, missing UCI fields and invalid best moves fail closed.

## Suite A: finite cut ablation

`ablation.epd` contains **32** unique legal nonterminal positions: 15 existing
rule fixtures from `oracle/corpus.fen`, 12 frozen opening prefixes and 5 original
sparse endgame fixtures. Every row has an ID, category and provenance. This is
coverage of selected situations, not a random sample of chess positions.

For every FEN, baseline has `EnableNMP`, `EnableLMR`, `EnableFutility` false;
the cut variant has all three true. Each variant starts a fresh process, so
the TT and search histories cannot leak from the previous variant. A seeded
AB/BA order reduces a systematic first-run bias; there is one observation per
variant, not a timing distribution. Depth mode requires the reported completed
depth to equal the requested depth; node mode rejects Skua budget overshoot.

`delta_nodes = nodes_cuts - nodes_base`. A negative value means fewer reported
search nodes for that one run. `score_diff` is cuts minus baseline centipawns,
from the side to move. It is empty if either score is mate; mate distances stay
in separate columns. Scores/moves/depths can change under selective pruning.
A lower node count is not evidence that the selected move is better. Tiny node
or movetime limits may produce a legal depth-0 fallback and static score, with
no completed iteration. Such rows set the respective `completed_*` flag false.
Their node counts remain measured work, but their pairs are excluded from score
differences and the best-move comparison count. Incomplete searches are counted
and explicitly flagged; they are not described as completed depth-0 searches.

## Suite B: paired local Stockfish opponent

`openings.epd` fixes **50** unique legal positions. They are original selections
of legal opening-line prefixes, with each SAN path from the starting position
recorded in `c0`. They are not Stockfish-derived labels or a tournament sample.
Starting from a FEN preserves its halfmove/fullmove clocks but provides no
pre-opening repetition history. Different prefixes may share an opening line.

Stockfish is used only if already installed (`PATH`, `/usr/games/stockfish`, or
an explicit `--stockfish` executable). Nothing is downloaded. The report stores
the binary SHA256, its UCI name and exact configured options. On replay, pass
`--stockfish-sha256 <recorded-digest>` to require the same binary. Strength
handicaps and tablebases are disabled when those options are advertised. Its
installed default evaluation remains inside the external opponent.

Each opening is played twice with opposite Skua colors. Opening order and the
first color are seeded; both engines start fresh per game. Python-chess checks
move legality and determines game outcomes. The versioned policy
`skua.actual-draw.v1` ends on mate, stalemate, insufficient material, an
**actual third occurrence**, or a halfmove clock already at 100. A prospective
claim does not end a game. `bench/draw_rules.py` is shared by the runners and
verifiers. New PGNs and metadata record the version. A maximum of 400 additional plies
is a censoring limit, **not an automatic draw**. A timeout, protocol error, or
engine error has its own status and no W/D/L result; later scheduled games
continue. Raw per-ply counts and timings retain any opponent node-budget
overshoot. Bound-tagged opponent scores remain explicitly tagged and do not
invalidate an otherwise legal move or completed game.

Only pairs in which both games completed with opposite colors and the same FEN
enter W/D/L rates. Raw CSV/PGN retains censored/unpaired games. Exclusions and
censoring can bias the completed subset and are reported. Missing Stockfish
produces `SKIPPED: stockfish not found`, null W/D/L/intervals, header-only CSVs
and an empty PGN. No synthetic game is added to the measured artifacts.

Historical exports without a policy version use the **old draw rule**
(`legacy.claimable-draw.v0`). They are retained byte-for-byte, not comparable to
new-rule scores, and can be verified only with `--allow-legacy-draw-rule`.
That option replays historical accounting; it cannot certify a new match.
New-policy paired runs count every complete reserved pair, including games
which share a final position. Duplicate starting positions are refused.

## Statistics and limits

The reported rates are `W / N` and `(W + D) / N`. The two-sided 95% Wilson score
interval uses `z = 1.959963984540054`. Draws are binary successes only for
non-loss rate; half-draw chess scores are never passed to a binomial interval.
For `N = 0`, intervals are null.

Wilson is a **marginal binomial reference**, since games within an opening pair
are dependent. It is not a valid assertion of independent-game coverage or a
population-wide win probability. With at least two completed pairs, the report
also resamples whole opening pairs 5,000 times and records exploratory 2.5/97.5
percentiles. These are conditional on this completed fixed corpus. Related
opening lines can still be dependent, and boundary samples can give degenerate
bootstrap intervals. There is no significance, Elo or dominance conclusion.
The pair-level Hoeffding interval is also reported as a bounded-mean reference
under an explicit independent-pairs assumption. The fixed, related opening
prefixes do not establish that assumption. In particular, an all-loss bootstrap
interval collapsing to zero is not evidence that the underlying rate is zero.

Primary references:

- [NIST Wilson score interval formula](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm)
- [python-chess UCI interface documentation](https://python-chess.readthedocs.io/en/v1.11.2/engine.html)
- [python-chess game outcomes and draw claims](https://python-chess.readthedocs.io/en/v1.11.2/core.html#chess.Board.outcome)

## Export and provenance

`bench/out/summary.json` is capped at 20,000 UTF-8 bytes and contains the code
commit, source digest, source dirtiness (generated output excluded), executable
digest, actual versions, CPU/OS/affinity/cgroup information, full replay argv,
corpus digests, invariant gate, summaries and explicit unverified/skipped items.
Binary/source SHA256 values identify the run; they are not performance evidence.
The standalone HTML embeds the complete summary and all ablation rows; its raw
file links remain relative and it needs no CDN. No absolute personal path,
credential or token belongs in the report.

Raw files: `ablation_nodes.csv`, `stockfish_games.csv`, `stockfish_games.pgn`,
`stockfish_moves.csv`, `stockfish_options.jsonl`, `invariants.json`, `search_checks.json`, both test
executables' stdout/stderr and
`build_commands.txt`. The summary SHA identifies the code used, not a later
commit that only adds generated reports. Keep code and report commits distinct
to avoid a self-referential commit identifier.

The harness does not publish or upload files. Share the generated files directly;
publishing from this private repository needs a separate explicit decision.

## Round-2 matrix and artifact checks

`make audit-matrix` uses the same fixed 32-position corpus and compares five
configurations (baseline, NMP only, LMR only, futility only, all cuts) at depth 4,
depth 5, and 20,000 nodes. Its 480 searches and 384 comparisons are exported to
`bench/matrix`. One fresh process per search prevents TT carry-over. Reported
engine NPS and play wall-time NPS have separate columns. A fixed node budget
compares reached depth and move stability; equal node totals at that cap are not
an efficiency improvement. Timings are single observations on a shared host.

`make audit-verify` independently checks schema v2, raw byte hashes, CSV sums,
complete color-pair accounting, Wilson intervals, pair intervals, legal PGN
replay, and CSV/PGN agreement. This verifies consistency of the delivered
evidence; it is not an attestation of execution or a formal engine proof.
Stockfish options include advertised defaults and actual per-game transmitted
`setoption` commands. Null, missing, skipped, timeout, and censored results keep
their distinct meanings.
