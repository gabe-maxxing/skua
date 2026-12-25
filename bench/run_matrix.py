#!/usr/bin/env python3
"""Finite five-configuration Skua ablation; no opponent or strength inference.

Defaults: depth 4, depth 5, and 20,000 nodes, on the existing 32-position corpus.
Each search uses a fresh process. Failed or incomplete observations remain raw
rows with explicit status and never become fabricated scores or zero timings.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import random
import re
import statistics
import subprocess
import sys
import time
from typing import Any

import run_audit as audit

ROOT = audit.ROOT
VARIANTS = {
    "baseline": (False, False, False),
    "nmp_only": (True, False, False),
    "lmr_only": (False, True, False),
    "futility_only": (False, False, True),
    "all_cuts": (True, True, True),
}
COUNTERS = ("qnodes", "tt_hits", "nmp_cuts", "lmr_searches", "futility_skips", "horizon_limits")
SEARCH_FIELDS = [
    "search_id", "order", "fixture_id", "category", "fen", "budget_id", "budget_kind",
    "budget_value", "variant", "engine_name", "hash_mb", "threads", "seed", "enable_nmp", "enable_lmr",
    "enable_futility", "status", "completed_iteration", "budget_satisfied", "depth",
    "seldepth", "nodes", "score_cp", "score_mate", "bestmove", "pv", "nps_reported",
    "engine_time_ms", "play_elapsed_ms", "nps_play_wall", "process_elapsed_ms",
    *COUNTERS, "aborted_reported", "info_string", "error",
]
PAIR_FIELDS = [
    "comparison_id", "fixture_id", "fen", "budget_id", "budget_kind", "budget_value",
    "variant", "baseline_search_id", "variant_search_id", "status", "reason",
    "nodes_base", "nodes_variant", "delta_nodes", "depth_base", "depth_variant",
    "same_completed_depth", "bestmove_base", "bestmove_variant", "bestmove_stable",
    "score_cp_base", "score_cp_variant", "score_mate_base", "score_mate_variant",
    "score_stable", "score_diff_cp", "nps_reported_base", "nps_reported_variant",
    "delta_nps_reported", "nps_play_wall_base", "nps_play_wall_variant",
]


def budgets(depths: list[int], node_budget: int) -> list[dict[str, Any]]:
    if not depths or len(set(depths)) != len(depths) or any(not 1 <= d <= 124 for d in depths):
        raise ValueError("depths must be unique integers in 1..124")
    if node_budget < 1:
        raise ValueError("node budget must be positive")
    return [{"id": f"depth{d}", "kind": "depth", "value": d} for d in depths] + [
        {"id": f"nodes{node_budget}", "kind": "nodes", "value": node_budget}]


def options(variant: str, hash_mb: int, threads: int) -> dict[str, Any]:
    if threads != 1 or not 1 <= hash_mb <= 1024:
        raise ValueError("require Threads=1 and Hash in 1..1024 MB")
    return {"Hash": hash_mb, "Threads": threads,
            **dict(zip(audit.CUT_OPTIONS, VARIANTS[variant]))}


def plan(fixtures: list[dict[str, Any]], limits: list[dict[str, Any]], seed: int) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    result = []
    for limit in limits:
        for fixture in fixtures:
            variants = list(VARIANTS)
            rng.shuffle(variants)
            for variant in variants:
                result.append({"fixture": fixture, "budget": limit, "variant": variant,
                               "order": len(result) + 1,
                               "search_id": f"{limit['id']}:{fixture['id']}:{variant}"})
    return result


def empty_row(job: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    fixture, limit, variant = job["fixture"], job["budget"], job["variant"]
    flags = VARIANTS[variant]
    return {**dict.fromkeys(SEARCH_FIELDS), "search_id": job["search_id"], "order": job["order"],
            "fixture_id": fixture["id"], "category": fixture["category"], "fen": fixture["fen"],
            "budget_id": limit["id"], "budget_kind": limit["kind"], "budget_value": limit["value"],
            "variant": variant, "hash_mb": args.hash_mb, "threads": args.threads, "seed": args.seed,
            "enable_nmp": flags[0], "enable_lmr": flags[1], "enable_futility": flags[2],
            "status": "NOT_RUN", "error": ""}


def parsed_counters(text: str) -> dict[str, Any]:
    result = dict.fromkeys((*COUNTERS, "aborted_reported"))
    for key in COUNTERS:
        found = re.search(r"(?:^|\s)" + key + r"=(\d+)(?=\s|$)", text)
        if found:
            result[key] = int(found.group(1))
    found = re.search(r"(?:^|\s)aborted=(true|false)(?=\s|$)", text)
    if found:
        result["aborted_reported"] = found.group(1) == "true"
    return result


def measured_result(info: dict[str, Any], board: Any, move: Any, elapsed: float,
                    limit: dict[str, Any]) -> dict[str, Any]:
    value = audit.search_result(info, board, move, elapsed)
    if limit["kind"] == "depth" and value["depth"] != limit["value"]:
        raise audit.AuditError("completed depth differs from requested depth")
    if limit["kind"] == "nodes" and value["nodes"] > limit["value"]:
        raise audit.AuditError("reported node count exceeds requested cap")
    nps = info.get("nps")
    if nps is not None and (type(nps) is not int or nps < 0):
        raise audit.AuditError("invalid reported nps")
    pv = info.get("pv", [])
    probe = board.copy(stack=True)
    for candidate in pv:
        if candidate not in probe.legal_moves:
            raise audit.AuditError("illegal move in reported PV")
        probe.push(candidate)
    if pv and pv[0] != move:
        raise audit.AuditError("PV first move differs from bestmove")
    text = audit.sanitized_text(info.get("string", ""))
    return {"status": "COMPLETE" if value["completed"] else "INCOMPLETE",
            "completed_iteration": value["completed"], "budget_satisfied": True,
            "depth": value["depth"], "seldepth": info.get("seldepth"), "nodes": value["nodes"],
            "score_cp": value["score_cp"], "score_mate": value["score_mate"],
            "bestmove": value["bestmove"], "pv": " ".join(m.uci() for m in pv),
            "nps_reported": nps, "engine_time_ms": value["engine_time_ms"],
            "play_elapsed_ms": elapsed * 1000,
            "nps_play_wall": value["nodes"] / elapsed if elapsed > 0 else None,
            "info_string": text, **parsed_counters(text)}


def search_once(job: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    chess = audit.require_oracle()
    row = empty_row(job, args)
    started = time.monotonic()
    play_started = None
    try:
        with chess.engine.SimpleEngine.popen_uci(str(args.engine), timeout=args.timeout) as engine:
            row["engine_name"] = engine.id.get("name")
            requested = options(job["variant"], args.hash_mb, args.threads)
            missing = set(requested).difference(engine.options)
            if missing:
                raise audit.AuditError("missing UCI options: " + ", ".join(sorted(missing)))
            engine.configure(requested)
            engine.ping()
            board = chess.Board(job["fixture"]["fen"])
            limit = job["budget"]
            play_started = time.monotonic()
            response = engine.play(board, chess.engine.Limit(**{limit["kind"]: limit["value"]}),
                                   info=chess.engine.INFO_ALL)
            elapsed = time.monotonic() - play_started
            row.update(measured_result(response.info, board, response.move, elapsed, limit))
    except (TimeoutError, subprocess.TimeoutExpired) as error:
        row.update(status="TIMEOUT", error=audit.safe_error(error) or "engine operation timed out")
    except Exception as error:
        row.update(status="ERROR", error=audit.safe_error(error))
    row["process_elapsed_ms"] = (time.monotonic() - started) * 1000
    if row["play_elapsed_ms"] is None and play_started is not None:
        row["play_elapsed_ms"] = (time.monotonic() - play_started) * 1000
    return row


def comparisons(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    indexed = {}
    for row in rows:
        key = (row["budget_id"], row["fixture_id"], row["variant"])
        if key in indexed:
            raise audit.AuditError("duplicate matrix search identity")
        indexed[key] = row
    result = []
    for candidate in rows:
        if candidate["variant"] == "baseline":
            continue
        key = (candidate["budget_id"], candidate["fixture_id"], "baseline")
        baseline = indexed.get(key)
        complete = baseline is not None and baseline["status"] == candidate["status"] == "COMPLETE"
        measured = baseline is not None and baseline["status"] in {"COMPLETE", "INCOMPLETE"} \
            and candidate["status"] in {"COMPLETE", "INCOMPLETE"}
        if baseline is not None and any(baseline[k] != candidate[k] for k in (
                "fen", "budget_kind", "budget_value", "hash_mb", "threads", "seed")):
            raise audit.AuditError("paired matrix configurations do not match")
        pair = {**dict.fromkeys(PAIR_FIELDS), "comparison_id": candidate["search_id"] + ":vs_baseline",
                "fixture_id": candidate["fixture_id"], "fen": candidate["fen"],
                "budget_id": candidate["budget_id"], "budget_kind": candidate["budget_kind"],
                "budget_value": candidate["budget_value"], "variant": candidate["variant"],
                "baseline_search_id": baseline["search_id"] if baseline else None,
                "variant_search_id": candidate["search_id"],
                "status": "COMPLETE" if complete else "INCOMPLETE" if measured else "UNAVAILABLE",
                "reason": "" if complete else f"baseline={baseline['status'] if baseline else 'MISSING'}; variant={candidate['status']}"}
        if measured:
            pair.update(nodes_base=baseline["nodes"], nodes_variant=candidate["nodes"],
                        delta_nodes=candidate["nodes"] - baseline["nodes"],
                        depth_base=baseline["depth"], depth_variant=candidate["depth"],
                        same_completed_depth=baseline["depth"] == candidate["depth"],
                        nps_reported_base=baseline["nps_reported"], nps_reported_variant=candidate["nps_reported"],
                        delta_nps_reported=candidate["nps_reported"] - baseline["nps_reported"]
                        if baseline["nps_reported"] is not None and candidate["nps_reported"] is not None else None,
                        nps_play_wall_base=baseline["nps_play_wall"], nps_play_wall_variant=candidate["nps_play_wall"])
        if complete:
            pair.update(bestmove_base=baseline["bestmove"], bestmove_variant=candidate["bestmove"],
                        bestmove_stable=baseline["bestmove"] == candidate["bestmove"],
                        score_cp_base=baseline["score_cp"], score_cp_variant=candidate["score_cp"],
                        score_mate_base=baseline["score_mate"], score_mate_variant=candidate["score_mate"],
                        score_stable=(baseline["score_cp"], baseline["score_mate"]) ==
                                     (candidate["score_cp"], candidate["score_mate"]),
                        score_diff_cp=candidate["score_cp"] - baseline["score_cp"]
                        if baseline["score_cp"] is not None and candidate["score_cp"] is not None else None)
        result.append(pair)
    return result


def describe(values: list[float | int]) -> dict[str, Any]:
    return {"n": len(values), "mean": statistics.mean(values) if values else None,
            "median": statistics.median(values) if values else None}


def aggregate(rows: list[dict[str, Any]], pairs: list[dict[str, Any]],
              limits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups = []
    for limit in limits:
        for variant in VARIANTS:
            group = [r for r in rows if r["budget_id"] == limit["id"] and r["variant"] == variant]
            observed = [r for r in group if r["status"] in {"COMPLETE", "INCOMPLETE"}]
            linked = [p for p in pairs if p["budget_id"] == limit["id"] and p["variant"] == variant]
            valid = [p for p in linked if p["status"] == "COMPLETE"]
            counts = {status: sum(r["status"] == status for r in group)
                      for status in ("COMPLETE", "INCOMPLETE", "TIMEOUT", "ERROR", "NOT_RUN")}
            groups.append({"budget_id": limit["id"], "variant": variant,
                "flags": dict(zip(audit.CUT_OPTIONS, VARIANTS[variant])), "search_status_counts": counts,
                "total_nodes": sum(r["nodes"] for r in observed) if observed else None,
                "nodes": describe([r["nodes"] for r in observed]),
                "reported_nps": describe([r["nps_reported"] for r in observed if r["nps_reported"] is not None]),
                "play_wall_nps": describe([r["nps_play_wall"] for r in observed if r["nps_play_wall"] is not None]),
                "completed_depths": sorted({r["depth"] for r in group if r["status"] == "COMPLETE"}),
                "delta_nodes": describe([p["delta_nodes"] for p in linked if p["delta_nodes"] is not None]),
                "completed_comparison_pairs": len(valid),
                "incomplete_comparison_pairs": sum(p["status"] == "INCOMPLETE" for p in linked),
                "unavailable_comparison_pairs": sum(p["status"] == "UNAVAILABLE" for p in linked),
                "completed_depth_mismatches": sum(p["same_completed_depth"] is False for p in valid),
                "bestmove_changes": sum(p["bestmove_stable"] is False for p in valid),
                "score_changes": sum(p["score_stable"] is False for p in valid),
                "same_depth_bestmove_changes": sum(p["same_completed_depth"] and p["bestmove_stable"] is False for p in valid),
                "cut_counter_totals": {key: {"observations": sum(r[key] is not None for r in observed),
                    "total": sum(r[key] for r in observed if r[key] is not None)
                    if any(r[key] is not None for r in observed) else None} for key in COUNTERS}})
    return groups


def write_csv(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def metadata(args: argparse.Namespace, limits: list[dict[str, Any]], fixtures: list[dict[str, Any]]) -> dict[str, Any]:
    inputs = sorted({*ROOT.glob("engine/*.ml"), ROOT / "engine/dune", ROOT / "dune-project",
                     ROOT / "bench/run_audit.py", ROOT / "bench/run_matrix.py", ROOT / "bench/test_matrix.py",
                     ROOT / "bench/ablation.epd", ROOT / "test/test_invariants.ml", ROOT / "test/test_search.ml"})
    source_files = {audit.relative_name(p): audit.sha256_file(p) for p in inputs if p.is_file()}
    status = audit.command_output(["git", "status", "--porcelain=v1", "--untracked-files=all"]) or ""
    dirty = [line[3:] for line in status.splitlines() if line[3:] in source_files]
    cpu = platform.processor() or None
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        cpu = next((line.partition(":")[2].strip() for line in cpuinfo.read_text().splitlines()
                    if line.startswith("model name")), cpu)
    cgroups = {name: (Path("/sys/fs/cgroup") / name).read_text().strip()
               for name in ("cpu.max", "memory.max") if (Path("/sys/fs/cgroup") / name).is_file()}
    argv = ["python3", "bench/run_matrix.py", "--engine", audit.relative_name(args.engine),
            "--invariants", audit.relative_name(args.invariants), "--search-tests", audit.relative_name(args.search_tests),
            "--output", audit.relative_name(args.output), "--depths", *map(str, args.depths),
            "--node-budget", str(args.node_budget), "--hash-mb", str(args.hash_mb), "--threads", "1",
            "--seed", str(args.seed), "--timeout", str(args.timeout), "--invariant-timeout", str(args.invariant_timeout),
            "--max-failures", str(args.max_failures)]
    if args.fixture_ids:
        argv.extend(["--fixture-ids", *args.fixture_ids])
    if args.replace_output:
        argv.append("--replace-output")
    return {"git_commit": audit.command_output(["git", "rev-parse", "HEAD"]),
            "git_head_tree": audit.command_output(["git", "rev-parse", "HEAD^{tree}"]),
            "git_branch": audit.command_output(["git", "branch", "--show-current"]),
            "relevant_source_dirty": bool(dirty), "relevant_dirty_paths": dirty,
            "source_file_sha256": source_files,
            "engine": {"file": audit.relative_name(args.engine), "sha256": audit.sha256_file(args.engine)},
            "gate_binaries": {name: {"file": audit.relative_name(path),
                "sha256": audit.sha256_file(path) if path.is_file() else None}
                for name, path in (("invariants", args.invariants), ("search_tests", args.search_tests))},
            "python_version": platform.python_version(), "chess_version": importlib.metadata.version("chess"),
            "python_chess_distribution": importlib.metadata.version("python-chess"),
            "ocaml_version": audit.command_output(["ocamlopt", "-version"]),
            "dune_version": audit.command_output(["dune", "--version"]),
            "os": {"system": platform.system(), "release": platform.release(), "machine": platform.machine()},
            "cpu_model": cpu, "logical_cpus": os.cpu_count(),
            "cpu_affinity": sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
            "host_load_average_at_start": list(os.getloadavg()) if hasattr(os, "getloadavg") else None,
            "cgroup_limits": cgroups, "budgets": limits, "hash_mb": args.hash_mb, "threads": args.threads,
            "seed": args.seed, "variants": {v: options(v, args.hash_mb, args.threads) for v in VARIANTS},
            "fixture_ids": [f["id"] for f in fixtures], "fixture_count": len(fixtures),
            "full_corpus": not bool(args.fixture_ids), "command_argv": argv,
            "order": "budget order then corpus order; seeded shuffle of five variants within each FEN; fresh process per search"}


def arguments(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine", type=Path, default=ROOT / "_build/default/engine/skua.exe")
    p.add_argument("--output", type=Path, default=ROOT / "bench/matrix")
    p.add_argument("--replace-output", action="store_true",
                   help="Explicitly replace this runner's existing output files; default preserves them")
    p.add_argument("--invariants", type=Path, default=ROOT / "_build/default/test/test_invariants.exe")
    p.add_argument("--search-tests", type=Path, default=ROOT / "_build/default/test/test_search.exe")
    p.add_argument("--depths", nargs="+", type=int, default=[4, 5])
    p.add_argument("--node-budget", type=int, default=20_000)
    p.add_argument("--hash-mb", type=int, default=16)
    p.add_argument("--threads", type=int, choices=[1], default=1)
    p.add_argument("--seed", type=int, default=20261225)
    p.add_argument("--fixture-ids", nargs="+", help="Explicit smoke subset; omitted means the entire corpus")
    p.add_argument("--timeout", type=float, default=120.)
    p.add_argument("--invariant-timeout", type=float, default=600.)
    p.add_argument("--max-failures", type=int, default=3)
    args = p.parse_args(argv)
    try:
        budgets(args.depths, args.node_budget)
        options("baseline", args.hash_mb, args.threads)
    except ValueError as error:
        p.error(str(error))
    if args.timeout <= 0 or args.invariant_timeout <= 0 or args.max_failures < 1:
        p.error("timeouts and max-failures must be positive")
    for name in ("engine", "output", "invariants", "search_tests"):
        setattr(args, name, getattr(args, name).resolve())
    if args.output == ROOT or not args.output.is_relative_to(ROOT):
        p.error("output must be a dedicated directory inside the repository")
    return args


def main(argv: list[str] | None = None) -> int:
    args = arguments(argv)
    owned = ("matrix_searches.csv", "paired_comparisons.csv", "matrix_summary.json",
             "build_commands.txt", "invariants.json", "invariants.stdout.txt", "invariants.stderr.txt",
             "search_checks.json", "search_checks.stdout.txt", "search_checks.stderr.txt")
    existing = [name for name in owned
                if (args.output / name).exists() or (args.output / name).is_symlink()]
    if existing and not args.replace_output:
        print("matrix REFUSED: existing output files in " + audit.relative_name(args.output)
              + ": " + ", ".join(existing)
              + ". Choose a fresh directory or explicitly pass --replace-output.", file=sys.stderr)
        return 2
    args.output.mkdir(parents=True, exist_ok=True)
    for name in owned:
        (args.output / name).unlink(missing_ok=True)
    summary: dict[str, Any] = {"schema_version": "skua-matrix/1.0", "status": "FAILED",
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "metadata": {},
        "unverified_or_skipped": [
            "This is a fixed finite search-work experiment, not evidence of playing strength or pruning soundness.",
            "Single-toggle effects are conditional on the baseline and are not additive components of the combined-cut effect.",
            "Fixed node budgets can complete different depths; depth-0 fallbacks are excluded from score/move comparisons.",
            "nps_reported comes from UCI. nps_play_wall uses nodes / elapsed engine.play wall time, includes protocol overhead, excludes spawn/configure/quit.",
            "Timing is one observation per configuration and is affected by host scheduling. Shared-baseline comparisons are dependent.",
            "Missing cut counters remain null; an absent counter is not treated as zero."]}
    rows: list[dict[str, Any]] = []
    jobs = []
    limits = budgets(args.depths, args.node_budget)
    try:
        audit.require_oracle()
        fixtures = audit.read_epd(ROOT / "bench/ablation.epd", 20, 50)
        if args.fixture_ids:
            wanted = set(args.fixture_ids)
            known = {f["id"] for f in fixtures}
            if len(wanted) != len(args.fixture_ids) or not wanted.issubset(known):
                raise audit.AuditError("fixture IDs must be unique members of the fixed corpus")
            fixtures = [f for f in fixtures if f["id"] in wanted]
            summary["unverified_or_skipped"].append("SUBSET: explicit smoke fixture selection; not the complete matrix.")
        jobs = plan(fixtures, limits, args.seed)
        summary["metadata"] = metadata(args, limits, fixtures)
        summary["metadata"]["compiler_flags"] = audit.write_build_commands(args.output, args.engine)
        summary["invariant_checks"] = audit.run_invariants(args)
        summary["search_checks"] = audit.run_search_tests(args)
        failures = 0
        with (args.output / "matrix_searches.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=SEARCH_FIELDS, lineterminator="\n")
            writer.writeheader()
            for job in jobs:
                if failures >= args.max_failures:
                    row = empty_row(job, args)
                    row["error"] = "not run: configured failure limit reached"
                else:
                    row = search_once(job, args)
                    failures += row["status"] in {"TIMEOUT", "ERROR"}
                    print(f"matrix {len(rows)+1}/{len(jobs)} {row['search_id']}: {row['status']} nodes={row['nodes']} depth={row['depth']}", flush=True)
                writer.writerow(row)
                stream.flush()
                rows.append(row)
        if audit.sha256_file(args.engine) != summary["metadata"]["engine"]["sha256"]:
            raise audit.AuditError("engine executable changed during the matrix")
        for name, digest in summary["metadata"]["source_file_sha256"].items():
            if audit.sha256_file(ROOT / name) != digest:
                raise audit.AuditError("source input changed during the matrix: " + name)
        summary["status"] = "CHECKED_AND_MEASURED" if all(r["status"] == "COMPLETE" for r in rows) else "PARTIAL"
    except Exception as error:
        summary["error"] = audit.safe_error(error)
        summary["unverified_or_skipped"].append("FAILED: " + audit.safe_error(error))
        print("matrix FAILED: " + audit.safe_error(error), file=sys.stderr, flush=True)
    if not rows and jobs:
        rows = [empty_row(job, args) for job in jobs]
        for row in rows:
            row["error"] = "not run: preflight gate failed"
        write_csv(args.output / "matrix_searches.csv", SEARCH_FIELDS, rows)
    if not (args.output / "matrix_searches.csv").is_file():
        write_csv(args.output / "matrix_searches.csv", SEARCH_FIELDS, rows)
    pairs = comparisons(rows)
    write_csv(args.output / "paired_comparisons.csv", PAIR_FIELDS, pairs)
    summary["planned_searches"] = len(jobs)
    summary["search_status_counts"] = {status: sum(r["status"] == status for r in rows)
        for status in ("COMPLETE", "INCOMPLETE", "TIMEOUT", "ERROR", "NOT_RUN")}
    summary["comparison_rows"] = len(pairs)
    summary["groups"] = aggregate(rows, pairs, limits)
    summary["raw_files"] = {name: {"path": audit.relative_name(args.output / name),
        "sha256": audit.sha256_file(args.output / name), "bytes": (args.output / name).stat().st_size}
        for name in owned if name != "matrix_summary.json" and (args.output / name).is_file()}
    (args.output / "matrix_summary.json").write_text(
        json.dumps(summary, separators=(",", ":"), ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(f"matrix {summary['status']}: {audit.relative_name(args.output / 'matrix_summary.json')}", flush=True)
    return 0 if summary["status"] == "CHECKED_AND_MEASURED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
