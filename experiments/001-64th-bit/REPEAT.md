# Experiment 001 · Same protocol, second run

[First run](README.md) · [Second CSV](repeat.csv) · [How to compare builds](../../bench/README.md)

**MEASURED** — native build from [741625d](https://github.com/gabe-maxxing/algorab/tree/741625d5c944f0bb7781694477d348ac1177844f).
The [recorded host and tool versions](machine.txt) matched on replay.
Both traces use one process per layout, boxed first, with 100 timed runs of
start-position perft at depth 3. No source or compiler optimisation changed.

## Reproduce from the root

```sh
set -eu
dir=experiments/001-64th-bit
dune build bench/measure.exe
bench/run > _build/repeat.csv
python3 bench/summary.py < _build/repeat.csv
python3 bench/summary.py < "$dir/repeat.csv"
```

## Second run

| layout | runs | nodes/s | words/node | mean GC ms/run | p50 ms | p99 ms | peak KiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| boxed | 100 | 2303891 | 294.473 | 0.0215 | 3.684 | 6.762 | 6084 |
| split | 100 | 2098316 | 294.473 | 0.0269 | 4.121 | 7.034 | 6052 |

**MEASURED** — aggregate nodes/s ranked split first in the [original](results.md)
and boxed first in this repeat. Both layouts recorded the same words per
leaf to three decimal places in both traces. Each process contributes many
observations under a shared environment. The two traces do not isolate
run order, scheduling, cache state or representation effects.

Before choosing a layout, repeat fresh process pairs with balanced ordering
and more than one position. Treat process pairs as the units of comparison.
See [Kalibera and Jones, Rigorous benchmarking in reasonable time](https://doi.org/10.1145/2464157.2464160).
