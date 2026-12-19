# Experiment 001 · The 64th bit

MEASURED — [raw samples](raw.csv), [summary](results.md), [host](machine.txt).
Run from the root on Linux with the versions in machine.txt.

```sh
dir=experiments/001-64th-bit
{ uname -smr; lscpu | grep -E '^Model name|^Architecture'; nproc; cat /sys/fs/cgroup/{cpu.max,memory.max}; ocamlopt -version; dune --version; python3 -V; } > "$dir/machine.txt"
bench/run > "$dir/raw.csv"
python3 bench/summary.py < "$dir/raw.csv" > "$dir/results.md"
```

[Protocol](../../bench/measure.ml) — separate native processes, boxed first.
Start position, depth 3, one warmup, full collection before each timed run.
Each sample checks 8,902 leaves. Wall time uses Unix.gettimeofday.
Rate divides total leaves by total seconds. Times use nearest ranks 50 and 99.
Allocation averages the change in minor + major − promoted words per leaf
including counter overhead. GC time covers the union of OCaml runtime events
EV_MINOR, EV_MAJOR and EV_MAJOR_SLICE between polls around each run.
Lost events abort the sample. Peak RSS uses Linux VmHWM, a process high
water mark including instrumentation. No CPU affinity or isolation.

See the [second run and its raw samples](REPEAT.md). To preserve both
traces, use the [scratch output commands](../../bench/README.md) for a new run.
