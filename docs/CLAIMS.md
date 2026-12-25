# Evidence

[Start here](START-HERE.md) · [Verification plan](../proofs/README.md)

**CHECKED** means a compiler or finite test was run. **MEASURED** means the
workload, host, tool versions and commands accompany the data. **PROVEN**
requires a machine-checked theorem, a replay and explicit assumptions.
No theorem about Algorab has this status yet.

## Skua v1.0 branch

The new implementation starts at `632765e29492f369711d1329c5af9153d4270dbe`.
The [implementation boundary](SKUA-V1.md) and [audit protocol](../bench/AUDIT.md)
define the workload. [summary.json](../bench/out/summary.json) records the exact
measured source commit, executable digest, host, flags, actual versions and
commands; a later commit only adds the generated report files.

| Label | Scope | Evidence |
|---|---|---|
| CHECKED | Mutable rule kernel: 28 perft counts, 7 exact divide maps, 17,929 hash checks, 7,936 full-state round-trips and 1,024 seeded comparisons with the retained rules | [Native invariant test](../test/test_invariants.ml) · [Raw output](../bench/out/invariants.json) |
| CHECKED | PVS versus exhaustive control on 5 finite cases, draw/mate ordering, strict budgets, cancellation, PV legality, TT bounds/context and all 7 nonempty cut configurations | [Search tests](../test/test_search.ml) · [Raw output](../bench/out/search_checks.json) |
| CHECKED | Native UCI handshake/depth-5 play, live input/stop/timer behavior, option/position errors, 145 independent python-chess legal move sets and EP divide | [16 protocol tests](../test/test_uci.py) |
| CHECKED | Wilson arithmetic, paired-game filtering, corpus replay, failed gates, absent-Stockfish output and escaped standalone HTML | [Harness tests](../bench/test_audit.py) |
| MEASURED | Zero allocated words in the stated warmed native make/unmake, perft and cuts-off/cuts-on search workloads; setup/protocol/reporting excluded | [Invariant scope](../test/test_invariants.ml) · [Search scope](../test/test_search.ml) · raw JSON above |
| MEASURED | 32-position cut ablation at the recorded budget; individual scores, moves and actual node counts retained | [Raw CSV](../bench/out/ablation_nodes.csv) · [Summary](../bench/out/summary.json) |

The local run uses OCaml 5.3.0, Dune 3.17.2, Python 3.12.16 and the existing
python-chess 1.999 / chess 1.11.2 pins. Python differs from the original 3.12.14
runtime pin and is recorded explicitly. This new engine was tested locally on
Linux x86-64; the historical macOS CI evidence below is not a new Skua CI result.
No locally installed Stockfish was available for the recorded export. Its suite
is skipped, with null W/D/L and intervals. No playing-strength claim follows.

## Retained Phase 0 evidence

The following rows describe the earlier revisions and experiments, not new
Skua measurements. Historical raw data remain unchanged.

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
