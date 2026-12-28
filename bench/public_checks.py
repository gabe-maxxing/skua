#!/usr/bin/env python3
"""Fixed non-match checks. No opponent, strength estimate, or synthetic evidence."""

import argparse
import csv
import datetime as dt
import importlib.metadata
import io
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys

import run_audit as audit
import run_matrix as matrix

ROOT = audit.ROOT
SCHEMA = "skua.public-checks.v1"
NODES = 20000
SCOPE = ("One 20000-node warmup per FEN; clear TT; full major GC; calibrate the "
         "empty allocation-counter pair. Measure native Search.run at depth cap124 "
         "and node cap20000, including reset, iterative deepening, no-op iteration "
         "callback, cancellation unwind and root hash check. Excludes parsing, "
         "buffer/TT creation, warmup, GC, clocks, protocol and reporting. "
         "Words are total allocated bytes divided by Sys.word_size/8, not live RAM.")


def fixtures():
    return audit.read_epd(ROOT / "bench/openings.epd", 50, 50)


def plan(rows):
    if len(rows) != 50 or rows[0]["id"] != "O01":
        raise ValueError("require the frozen 50-position corpus beginning with O01")

    def job(kind, index, fixture):
        return dict(fixture=fixture, budget=dict(id="nodes20000", kind="nodes", value=NODES),
                    variant="all_cuts", order=index + 1, search_id=f"{kind}:{index+1:03}")

    return ([job("repeat", i, rows[0]) for i in range(100)],
            [job("speed", i, row) for i, row in enumerate(rows)])


def repeat_summary(rows):
    good = [r for r in rows if r["status"] == "COMPLETE"]
    values = [(r["bestmove"], r["score_cp"], r["score_mate"], r["nodes"]) for r in good]
    different = sum(v != values[0] for v in values) if values else None
    complete = len(rows) == len(good) == 100
    return dict(status=("PASS" if different == 0 else "DIFFERENT_RESULTS") if complete else "FAILED",
                expected_processes=100, observed_processes=len(rows), completed_processes=len(good),
                unique_results=len(set(values)), runs_differing_from_first=different,
                comparison_fields=["bestmove", "score_cp", "score_mate", "nodes"],
                timing_compared=False, fixture_id="O01")


def speed_summary(rows):
    good = [r for r in rows if r["status"] == "COMPLETE"]

    def describe(field):
        values = [r[field] for r in good if r[field] is not None]
        if any(not math.isfinite(v) or v < 0 for v in values):
            raise ValueError("invalid NPS")
        return dict(observations=len(values), median=statistics.median(values) if values else None,
                    slowest=min(values) if values else None)

    reported, wall = describe("nps_reported"), describe("nps_play_wall")
    complete = len(rows) == len(good) == reported["observations"] == wall["observations"] == 50
    return dict(status="COMPLETE" if complete else "FAILED", expected_positions=50,
                completed_positions=len(good), reported=reported, play_wall=wall,
                scope="One fresh process per FEN. Wall NPS includes engine.play protocol overhead; excludes spawn/configure/quit.",
                interval_95=None, interval_reason="Descriptive fixed-corpus timings; no population interval.")


def assert_binary(path, expected):
    if not path.is_file() or audit.sha256_file(path) != expected:
        raise ValueError("binary changed: " + audit.relative_name(path))


def checked_search(job, args, fingerprint):
    assert_binary(args.engine, fingerprint)
    return matrix.search_once(job, args)


def heap_summary(rows, positions):
    if len(rows) != len(positions) or len(positions) != 50:
        raise ValueError("heap measurement must cover all 50 positions")
    counts, words = [], []
    for row, fixture in zip(rows, positions):
        if (row["id"], row["fen"]) != (fixture["id"], fixture["fen"]):
            raise ValueError("heap position differs from predeclared corpus")
        n, w = int(row["nodes"]), float(row["allocated_words"])
        if not 0 < n <= NODES or not math.isfinite(w) or w < 0:
            raise ValueError("invalid heap observation")
        if not math.isclose(float(row["words_per_node"]), w / n, rel_tol=1e-10, abs_tol=1e-14):
            raise ValueError("incorrect words per node")
        counts.append(n)
        words.append(w)
    return dict(status="MEASURED", positions=50, nodes=sum(counts), allocated_words=sum(words),
                words_per_node=sum(words)/sum(counts), positions_with_allocation=sum(w > 0 for w in words),
                max_words_per_node=max(w/n for w, n in zip(words, counts)), scope=SCOPE,
                formal_proof=False)


def new_output(path):
    # Refuse even a partially written earlier run. A new measurement needs a new path.
    path.mkdir(parents=True, exist_ok=False)


def check_saved(path):
    summary = json.loads((path / "summary.json").read_text())
    if summary.get("schema") != SCHEMA:
        raise ValueError("unknown public-check schema")
    for name, expected in summary["raw_sha256"].items():
        file = path / name
        if Path(name).name != name or not file.is_file() or audit.sha256_file(file) != expected:
            raise ValueError("evidence checksum mismatch: " + name)
    return summary


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def metadata(args, positions):
    inputs = sorted({*ROOT.glob("engine/*.ml"), *ROOT.glob("bench/*.py"), ROOT / "engine/dune", ROOT / "dune-project",
                     ROOT / "bench/public_metrics.ml", ROOT / "bench/public_checks.py", ROOT / "bench/dune",
                     ROOT / "bench/run_matrix.py", ROOT / "bench/run_audit.py", ROOT / "bench/openings.epd",
                     ROOT / "test/test_invariants.ml", ROOT / "test/test_search.ml"})
    cpu = platform.processor() or None
    if Path("/proc/cpuinfo").exists():
        cpu = next((line.partition(":")[2].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                    if line.startswith("model name")), cpu)
    names = ("engine", "invariants", "search_tests", "metrics")
    command = ["python3", "bench/public_checks.py", "--output", audit.relative_name(args.output)]
    for name in names:
        command.extend(["--" + name.replace("_", "-"), audit.relative_name(getattr(args, name))])
    command.extend(["--timeout", str(args.timeout), "--invariant-timeout", str(args.invariant_timeout)])
    return dict(git_commit=audit.command_output(["git", "rev-parse", "HEAD"]),
                source_file_sha256={audit.relative_name(p): audit.sha256_file(p) for p in inputs},
                source_status=audit.command_output(["git", "status", "--porcelain=v1", "--", *[audit.relative_name(p) for p in inputs]]),
                binaries={name: dict(file=audit.relative_name(getattr(args, name)),
                                     sha256=audit.sha256_file(getattr(args, name))) for name in names},
                host=dict(system=platform.system(), machine=platform.machine(), release=platform.release(),
                          cpu_model=cpu, affinity=sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
                          load_at_start=list(os.getloadavg()) if hasattr(os, "getloadavg") else None,
                          cgroup_limits={n: (Path("/sys/fs/cgroup")/n).read_text().strip() for n in ("cpu.max", "memory.max")
                                         if (Path("/sys/fs/cgroup")/n).is_file()}),
                versions=dict(python=platform.python_version(), chess=importlib.metadata.version("chess"),
                              python_chess=importlib.metadata.version("python-chess"),
                              ocaml=audit.command_output(["ocamlopt", "-version"]), dune=audit.command_output(["dune", "--version"])),
                command_argv=command, settings=matrix.options("all_cuts", 16, 1), nodes=NODES,
                positions=positions, determinism_fixture_id="O01", determinism_processes=100)


def run_searches(path, jobs, args, fingerprint):
    rows = []
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=matrix.SEARCH_FIELDS, lineterminator="\n")
        writer.writeheader()
        for job in jobs:
            row = checked_search(job, args, fingerprint)
            writer.writerow(row)
            stream.flush()
            rows.append(row)
            if len(rows) % 10 == 0:
                print(f"{path.stem}: {len(rows)}/{len(jobs)}", flush=True)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="Verify saved raw-file hashes; no searches or writes")
    parser.add_argument("--engine", type=Path, default=ROOT / "_build/default/engine/skua.exe")
    parser.add_argument("--invariants", type=Path, default=ROOT / "_build/default/test/test_invariants.exe")
    parser.add_argument("--search-tests", type=Path, default=ROOT / "_build/default/test/test_search.exe")
    parser.add_argument("--metrics", type=Path, default=ROOT / "_build/default/bench/public_metrics.exe")
    parser.add_argument("--timeout", type=float, default=120.)
    parser.add_argument("--invariant-timeout", type=float, default=600.)
    args = parser.parse_args(argv)
    args.hash_mb, args.threads, args.seed = 16, 1, 20261228
    for name in ("output", "engine", "invariants", "search_tests", "metrics"):
        setattr(args, name, getattr(args, name).resolve())
    if args.timeout <= 0 or args.invariant_timeout <= 0:
        parser.error("timeouts must be positive")
    if args.check:
        value = check_saved(args.output)
        print(json.dumps({"status": value["status"], "raw_hashes_match": True}))
        return int(value["status"] != "COMPLETE")
    new_output(args.output)
    summary = dict(schema=SCHEMA, status="FAILED", generated_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                   strength_claim=False, metadata={}, perft=None, determinism=None, speed=None, heap=None,
                   unverified_or_skipped=["Finite checks, not a proof over all positions.",
                                         "Shared-host timing; this suite runs no opponents or strength matches."])
    try:
        positions = fixtures()
        repeated, speeds = plan(positions)
        summary["metadata"] = metadata(args, positions)
        write_json(args.output / "manifest.json", summary["metadata"])
        summary["metadata"]["compiler_flags"] = audit.write_build_commands(args.output, args.engine)
        checks = audit.run_invariants(args)
        summary["perft"] = dict(status="CHECKED", counts_checked=checks["perft_checks"],
                                 max_depth=checks["perft_max_depth"], differences=0,
                                 fixture_source="test/test_invariants.ml", raw="invariants.json")
        audit.run_search_tests(args)
        fingerprint = summary["metadata"]["binaries"]["engine"]["sha256"]
        repeats = run_searches(args.output / "determinism.csv", repeated, args, fingerprint)
        summary["determinism"] = repeat_summary(repeats)
        timings = run_searches(args.output / "speed.csv", speeds, args, fingerprint)
        summary["speed"] = speed_summary(timings)
        fen_file = args.output / "heap-fens.tsv"
        fen_file.write_text("".join(f"{r['id']}\t{r['fen']}\n" for r in positions))
        assert_binary(args.metrics, summary["metadata"]["binaries"]["metrics"]["sha256"])
        value = subprocess.run([str(args.metrics), str(fen_file)], text=True, capture_output=True,
                               timeout=args.invariant_timeout, check=False)
        (args.output / "heap.csv").write_text(value.stdout)
        (args.output / "heap.stderr.txt").write_text(audit.sanitized_text(value.stderr))
        if value.returncode:
            raise ValueError("native heap measurement failed")
        heap_rows = list(csv.DictReader(io.StringIO(value.stdout)))
        summary["heap"] = heap_summary(heap_rows, positions)
        for name, pin in summary["metadata"]["binaries"].items():
            assert_binary(getattr(args, name), pin["sha256"])
        summary["status"] = ("COMPLETE" if summary["determinism"]["status"] == "PASS"
                             and summary["speed"]["status"] == "COMPLETE" else "FAILED")
    except Exception as error:
        summary["error"] = audit.safe_error(error)
    finally:
        summary["raw_sha256"] = {p.name: audit.sha256_file(p) for p in sorted(args.output.iterdir())
                                 if p.is_file() and p.name != "summary.json" and not p.name.endswith(".tmp")}
        write_json(args.output / "summary.json", summary)
    print(json.dumps({"status": summary["status"], "summary": audit.relative_name(args.output / "summary.json"),
                      "error": summary.get("error")}))
    return int(summary["status"] != "COMPLETE")


if __name__ == "__main__":
    raise SystemExit(main())
