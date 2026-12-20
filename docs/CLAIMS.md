# Phase 0 evidence

[Start here](START-HERE.md) · [Verification plan](../proofs/README.md)

**CHECKED** means a compiler or finite test was run. **MEASURED** means the
workload, host, tool versions and commands accompany the data. **PROVEN**
requires a machine-checked theorem, a replay and explicit assumptions.
No theorem about Algorab has this status yet.

| Label | Scope | Evidence |
|---|---|---|
| CHECKED | Linux x86-64 and macOS arm64 build and test at 741625d | [Pinned CI run](https://github.com/gabe-maxxing/algorab/actions/runs/50492918555) · [Workflow](../.github/workflows/check.yml) |
| CHECKED | Both board layouts match published leaf counts at depths 1–4 for positions 1–6 and mirrored 4 | [Tests and source](../test/perft.ml) · [CI](https://github.com/gabe-maxxing/algorab/pull/1/checks) |
| CHECKED | FEN round trips, saved-parent undo, depth-2 divide totals and selected state transitions | [Regression tests](../test/perft.ml) · [trace](RULES.md) |
| CHECKED | Sorted moves of the boxed CLI match python-chess on 17 positions | [Corpus](../oracle/corpus.fen) · [comparison](../oracle/compare) · [examples](../oracle/README.md) |
| MEASURED | Mean absolute error in depth-three leaves across 80 held-out positions — training mean 10547.51, cubic 6932.45, linear 5242.22 | [Protocol](../pilot/results.md) · [data](../pilot/data.csv) · [script](../pilot/workload.py) |
| CHECKED | Local start depth 5 and 1,199 sorted move lists from seeded games at 741625d | [Reproduction and results in PR 1](https://github.com/gabe-maxxing/algorab/pull/1) |
| CHECKED | Ideal bound-tree path counts for level-regular examples and structural counts for five depth-3 positions | [Test](../test/leaf_paths.ml) · [Assumptions](research/ALGORITHMS.md) |
| CHECKED | Bit-parallel attacks agree with both layouts on 36,224 square/colour checks each | [Test](../test/attack_masks.ml) · [Corpus](../oracle/corpus.fen) |
| CHECKED | 532,480 post-toggle observations per layout, with a deliberately broken control | [Manual finite check](../proofs/TOGGLE-CHECK.md) |
| CHECKED | Different membership-test counts for two mirrored fixtures at depth 3 | [Diagnostic and output](../bench/WORK-COUNTS.md) |
| CHECKED | Allocation sites and a generic call in one Linux x86-64 build | [Native code inspection](performance/COMPILER.md) |
| CHECKED | External Kaoly OCaml client returned 20 for the average of 10, 20 and 30 | [Smoke transcript](kaoly-smoke.md) |
| MEASURED | Boxed and split start-position throughput, allocation, GC, latency and process peak RSS on one Linux host | [Protocol and machine](../experiments/001-64th-bit/README.md) · [CSV](../experiments/001-64th-bit/raw.csv) · [Table](../experiments/001-64th-bit/results.md) |
| MEASURED | Aggregate throughput ranked the two layouts in opposite orders across two runs | [Repeat and raw data](../experiments/001-64th-bit/REPEAT.md) |

The manual checks are separate from CI. Limit every conclusion to its tested
scope. Hypotheses about the [next experiments](performance/IDEAS.md) and
[playing strength](research/OPPONENTS.md) remain open.
