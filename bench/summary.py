"""Render nearest-rank percentiles and aggregate counters from stdin."""
import csv
import sys
from statistics import mean

rows = list(csv.DictReader(sys.stdin))
print("| layout | runs | nodes/s | words/node | mean GC ms/run | p50 ms | p99 ms | peak KiB |")
print("|---|---:|---:|---:|---:|---:|---:|---:|")
for layout in ("boxed", "split"):
    samples = [r for r in rows if r["layout"] == layout]
    assert len(samples) == 100
    times = sorted(float(r["seconds"]) for r in samples)
    rate = sum(int(r["nodes"]) for r in samples) / sum(times)
    words = mean(float(r["words_per_node"]) for r in samples)
    gc = mean(int(r["gc_ns"]) for r in samples) / 1e6
    peak = max(int(r["peak_kib"]) for r in samples)
    print(f"| {layout} | 100 | {rate:.0f} | {words:.3f} | {gc:.4f} | "
          f"{times[49]*1000:.3f} | {times[98]*1000:.3f} | {peak} |")
