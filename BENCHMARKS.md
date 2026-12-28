# Benchmarks

Status: **PARTIAL**. Draw rule: `skua.actual-draw.v1`.
No current-rule strength match was played in this run. Historical scores,
including the 60.32% champion comparison, use the **old draw rule** and require
fresh matches. See [the archive catalogue](bench/evidence/draw-rule-v1/old-results.json).

## Non-match measurements

Measured source: `2619659ab9b17fff626bf1755501068bc7e975c5` (engine tree unchanged from `579ef25`).
Engine SHA-256: `63c8c8ab30615c5def35a53d74035fc37a41e79fb73134a43e70655cbc350f4e`.
Host: Linux x86_64, Intel Xeon Platinum 8573C, affinity CPUs 0–8.
OCaml 5.3.0; Dune 3.17.2; Python 3.12.16; python-chess 1.999 / chess 1.11.2.
One search thread, Hash 16 MB, all three cuts on, 20,000 nodes per search.

| Check | Result | 95% interval | Command |
|---|---:|---|---|
| Perft through depth 4 | 28 oracle counts; 0 differences | Not a population estimate | C1 |
| Same search in 100 fresh processes | 100 completed; 1 unique result; 0 differing runs | Finite repeat check | C1 |
| Native allocated words | 0 / 1,000,000 nodes; 50 positions | Finite measured workload | C1 |
| Reported nodes/s, 50 positions | Median 147,813; slowest 85,219 | Descriptive fixed corpus | C1 |
| Play-wall nodes/s, 50 positions | Median 143,802.793; slowest 83,964.987 | Descriptive fixed corpus | C1 |

Repeated search: O01, `b2b4`, 0 cp, 20,000 nodes. Timing is excluded from the
determinism comparison. Native and UCI move/score/node results match on all
50 positions. Native allocation includes `Search.run`, reset and iteration
bookkeeping, after one warmup, cleared TT and full major GC per position.
Parsing, buffer creation, warmup, GC, UCI, clocks and reporting are excluded.
Zero allocation is a measurement on this workload, not a proof for all inputs
or a statement about total process memory. Host timing is not a Mac result.

[Summary](bench/evidence/public-checks-v1/summary.json) ·
[Determinism CSV](bench/evidence/public-checks-v1/determinism.csv) ·
[NPS CSV](bench/evidence/public-checks-v1/speed.csv) ·
[Allocation CSV](bench/evidence/public-checks-v1/heap.csv)

**C1 — run once to produce all five rows. Use a fresh output directory:**

```sh
make public-checks PYTHON=.venv/bin/python PUBLIC_OUT=bench/evidence/public-checks-replay
```

Saved evidence checksums:

```sh
.venv/bin/python bench/public_checks.py --output bench/evidence/public-checks-v1 --check
```

## Fixed public matches

| Opponent | Planned pairs / games | New W/D/L | Score / 95% interval | Status | Command |
|---|---:|---|---|---|---|
| Original Skua `b615779` | 200 / 400 | — | — | BLOCKED | M champion |
| Stockfish 3 (2013) at depth 2 | 100 / 200 | — | — | BLOCKED | M sf3-depth-2 |
| Stockfish 3 (2013) at depth 3 | 100 / 200 | — | — | BLOCKED | M sf3-depth-3 |
| Stockfish 3 (2013) at depth 4 | 100 / 200 | — | — | BLOCKED | M sf3-depth-4 |
| Stockfish 3 (2013) at depth 5 | 100 / 200 | — | — | BLOCKED | M sf3-depth-5 |
| Stockfish 3 (2013) at depth 6 | 100 / 200 | — | — | BLOCKED | M sf3-depth-6 |

The current Linux session cannot verify Mac mains power or run the Mac resource
guard. The original opponent executable and the pinned Stockfish 3 executable
are absent here. New-rule 1a/2a gate reports are absent. Actual read-only
preflights selected 200 and 100 unused openings without consuming them:
[champion](bench/evidence/draw-rule-v1/preflight/champion.json) ·
[depth 3](bench/evidence/draw-rule-v1/preflight/sf3-depth-3.json).

The runner has no size override or early statistical stop. Every complete
reserved pair counts, even when final positions coincide. An incomplete run
has `ERROR`/`ABORTED` status and no completed-match measurements. Only
`run-status.json: COMPLETE` qualifies. The completed report contains W/D/L,
pentanomial counts, paired t interval and fixed-seed cluster bootstrap.
The t interval is descriptive; no exact Elo or general win probability is inferred.

**M — after the engine owner supplies the binaries and source pins:**

```sh
M() {
  skua_suite="$1"
  if [ "$skua_suite" = champion ]; then
    skua_opponent="$SKUA_ORIGINAL_BINARY"
  else
    skua_opponent="$SKUA_STOCKFISH3_BINARY"
  fi
  .venv/bin/python bench/public_matches.py --suite "$skua_suite" \
    --engine "$SKUA_CHAMPION_BINARY" --engine-source "$SKUA_CHAMPION_SOURCE" \
    --opponent "$skua_opponent" \
    --pool bench/pool/positions.tsv --pool bench/pool/judging-round2.tsv \
    --gate1a night/judging/redraw-v1-P5-1a/report.json \
    --gate2a night/judging/redraw-v1-P5-2a/report.json \
    --output "night/public-draw-v1/$skua_suite" --run
}
```

`SKUA_CHAMPION_SOURCE` must be a full source SHA. Source declarations are not
build attestation; measured binary digests and tool hashes are stored separately.
Stockfish 3 must match the existing pinned binary digest in `day_game.py`.
No downloaded opponent code, binary or weights are included in this repository.

Before the ladder, re-decide 1a and 2a using new names and both pools:

```sh
.venv/bin/python bench/judge.py "$SKUA_1A_BINARY" "$SKUA_ORIGINAL_BINARY" redraw-v1-P5-1a --pool bench/pool/positions.tsv --pool bench/pool/judging-round2.tsv
.venv/bin/python bench/judge.py "$SKUA_CHAMPION_BINARY" "$SKUA_PRE_TAPER_BINARY" redraw-v1-P5-2a --pool bench/pool/positions.tsv --pool bench/pool/judging-round2.tsv
```

A rejection changes the candidate choice; do not treat an old-rule acceptance
as a new-rule gate. The hash candidate and six-hour strength loop remain gated.
The original-engine ladder rerun is also outstanding; this file has no new
baseline-ladder measurements.

## Rule and data checks

- Real `train00269` counterexample: failing test before the fix; search continues
  at the premature historical draw. An actual third repetition and a halfmove
  clock of 100 end the game; 99 does not. Mate takes precedence.
- Runners, backfill and verifier share the same named policy. Old archives need
  explicit legacy replay. Relabelling an old draw as new fails checkpoint replay.
- New checkpoints retain verified opening prefixes, result/PGN consistency,
  binary identity, draw-policy identity and fresh-opening reservations.
- The archive audit replayed 2,790 recorded games. 619 historical draws are not
  terminal under the actual rule. No continuations were played; new W/D/L is null.
- Restored extra pool: 20,000 unique positions, 10,000 per side to move; zero
  position/ID overlap with the original 4,400. [Provenance](bench/pool/ROUND2-RECOVERY.md).
- Tests after concurrent-Mac integration: 95 Python tool tests, 20 UCI tests, native perft/search/exchange/phase/
  tactical tests. [Logs](bench/evidence/draw-rule-v1/).

Not covered: powered-host full match execution; a full interruption/resume trial
through the new public CLI; verification that arbitrary caller-supplied source
SHA declarations produced arbitrary supplied opponent binaries. Existing
checkpoint tests and explicit binary digests do not replace those checks.

## Publication and concurrent Mac integration

The initial source snapshots were published with identical Git trees through the
connected account, with Gabriel's explicit author exception. See
[publication mapping](bench/evidence/draw-rule-v1/publication.json) and
[public links](PUBLIC-LINKS.txt).

The target advanced to `626bfcadf4f791bc1d139d7ad1d1d51efd471d5d` during
publication. The final integration preserves its engine, retired TT records,
reservation ledger, historical audit and log. Both referee entrypoints use
`skua.actual-draw.v1`; checkpoints without the required policy/history remain
refused even without a run manifest. Both original Mac draw regressions remain
in `bench/test_draw_rule_mac.py`. Two integration regressions were red first.
The fresh integration build has the same binary SHA-256 as the measured build.
The 95-tool-test and 20-UCI-test final log is
[here](bench/evidence/draw-rule-v1/integration-make-test-final.txt).
