# Measuring Algorab

[Start here](../docs/START-HERE.md) · [Count bit tests](WORK-COUNTS.md) · [Experiment designs](../docs/performance/IDEAS.md)

## Repeat the baseline

Use the [tool versions](../README.md) on Linux. Keep historical samples immutable.

```sh
set -eu
dune build bench/measure.exe
bench/run > _build/repeat.csv
python3 bench/summary.py < _build/repeat.csv
dir=experiments/001-64th-bit
python3 bench/summary.py < "$dir/raw.csv" | diff -u "$dir/results.md" -
```

**MEASURED** — [Experiment 001](../experiments/001-64th-bit/README.md) covers
starting perft at depth 3. One process per layout, boxed first. Each run
starts after a full collection. The [summary](summary.py) uses total leaves
over total seconds, nearest-rank p50 and p99 and the largest process high-water mark.

| Readout | What to keep separate |
|---|---|
| Nodes/s | Perft leaves, candidate moves, search visits and Elo |
| Words/leaf | Cumulative OCaml allocations, live heap and memory traffic |
| GC time | Time inside the [recorded GC events](measure.ml), scheduler delays and other work |
| Peak KiB | Linux process VmHWM, shared mappings, tables and OCaml heap statistics |

**MEASURED** — the [second run](../experiments/001-64th-bit/REPEAT.md) reversed the throughput order. Retain both traces.

## Before ranking variants

1. Preserve all [raw rows](../experiments/001-64th-bit/raw.csv). Inspect run order. Boxed runs 26–34 include the slowest sample. Together the rows form one process trace.
2. Predeclare a metric and the smallest gain worth the added complexity. Repeat AB and BA in fresh, randomly ordered process pairs. Record the seed and compare paired differences across processes.
3. Include start, Kiwipete, the sparse endgame and both colours of the mirrored pair. This needs a new harness for FEN selection. The current [runner](run) accepts no FEN.
4. Keep toolchain, flags and CPU placement fixed. Record host, cgroup limits, GC settings and background load. Report each architecture separately. Plan a steady-state run without forced collections as a separate protocol.
5. Reject changes that break [rules checks](../oracle/README.md). Retain neutral and negative results. Report throughput, tail latency, allocation and peak memory together.

Use [the experiment template](../experiments/TEMPLATE.md) for a new run.
