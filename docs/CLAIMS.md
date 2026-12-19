# Phase 0 evidence

| Label | Scope | Evidence |
|---|---|---|
| CHECKED | Both board layouts match the published leaf counts at depths 1–4 for positions 1–6 and mirrored 4 | [Tests and source](../test/perft.ml) · [CI](https://github.com/gabe-maxxing/algorab/pull/1/checks) |
| CHECKED | FEN round trips, saved-parent undo, depth-2 divide totals and selected state transitions | [Regression tests](../test/perft.ml) |
| CHECKED | Sorted legal moves match python-chess on 17 positions | [Corpus](../oracle/corpus.fen) · [Comparison](../oracle/compare) · [Commands](../README.md) |
| CHECKED | External Kaoly OCaml client returned 20 for the average of 10, 20 and 30 | [Smoke transcript](kaoly-smoke.md) |
| MEASURED | Boxed and split start-position throughput, allocation, GC, latency and process peak RSS on one Linux host | [Protocol and machine](../experiments/001-64th-bit/) · [CSV](../experiments/001-64th-bit/raw.csv) · [Table](../experiments/001-64th-bit/results.md) |
