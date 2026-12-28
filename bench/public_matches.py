#!/usr/bin/env python3
"""Fixed-size public matches. Default: read-only preflight; --run requires AC.

No early statistical stopping, replacement openings or outcome-based exclusions.
Source commits are declarations; binary and tool SHA-256 values are measured.
The engine build must be supplied by its owner. No engine is built or edited here.
"""

import argparse
import csv
import datetime as dt
import fcntl
import io
import json
import os
from pathlib import Path
import platform
import re

import chess
from backfill import digest, key
from day import atomic, run
from day_game import SF3_SHA, SKUA, SF3, check_depth
from draw_rules import CURRENT, adjudicate, opening_board
from judge import reserve
from pool_io import load_pools
from mac_guard import Control, prepare, read
import run_audit as audit

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = "b615779ba2f145704d37c8082393b41a79d1251a"
SUITES = ["champion"] + [f"sf3-depth-{n}" for n in range(2, 7)]


def suite_spec(name):
    if name == "champion":
        return "judge", None, 200
    if name in SUITES:
        return "sf3", int(name[-1]), 100
    raise ValueError("unsupported public suite")


def gate(path):
    if path is None:
        raise ValueError("new-rule acceptance report missing")
    value = json.loads(path.read_text())
    if value.get("draw_rule") != CURRENT or value.get("state") != "ACCEPT":
        raise ValueError("gate must ACCEPT under the current draw rule")
    return dict(file=audit.relative_name(path), sha256=digest(path.read_bytes()),
                pairs=value.get("pairs"), state="ACCEPT", draw_rule=CURRENT)


def preview(path, rows, identity, count):
    """Use the same ID and position exclusions as reserve(), without any write."""
    state = json.loads(path.read_text()) if path.exists() else {}
    existing = state.get(identity["run"])
    if existing is not None:
        if existing["identity"] != identity or len(existing["rows"]) != count:
            raise ValueError("changed reservation identity or count")
        approved = {row["id"]: row for row in rows}
        if any(approved.get(row["id"]) != row for row in existing["rows"]):
            raise ValueError("changed reservation rows or input pool")
        return existing["rows"]
    used = {r["id"] for entry in state.values() for r in entry["rows"]}
    starts = {key(chess.Board(r["fen"])) for entry in state.values() for r in entry["rows"]}
    fresh = []
    for row in rows:
        canonical = key(chess.Board(row["fen"]))
        if row["id"] in used or canonical in starts:
            continue
        board, _, _ = opening_board(row)
        if not board.is_valid() or adjudicate(board) is not None:
            raise ValueError("invalid or terminal judging opening")
        fresh.append(row)
        used.add(row["id"]); starts.add(canonical)
        if len(fresh) == count:
            return fresh
    raise ValueError("insufficient unseen openings")


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--suite", choices=SUITES, required=True)
    p.add_argument("--engine", type=Path, required=True)
    p.add_argument("--opponent", type=Path, required=True)
    p.add_argument("--engine-source", required=True, help="declared 40-character Skua source commit")
    p.add_argument("--opponent-source", default=ORIGINAL, help="declared original Skua source commit")
    p.add_argument("--pool", type=Path, action="append", help="repeat to add checksum-pinned judging pools")
    p.add_argument("--reserved", type=Path, default=ROOT / "night/judging/reserved.json")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--label", default="public", help="new label for a new run; same label resumes")
    p.add_argument("--gate1a", type=Path)
    p.add_argument("--gate2a", type=Path)
    p.add_argument("--jobs", type=int, choices=range(1, 6), default=3)
    action = p.add_mutually_exclusive_group()
    action.add_argument("--preflight", action="store_true", help="default: check inputs, never reserve or play")
    action.add_argument("--run", action="store_true", help="run exact public size after successful preflight")
    return p


def preflight(args):
    mode, depth, count = suite_spec(args.suite)
    errors = []
    # No Mac sensor command is executed on an unsupported host. Unknown is
    # recorded as unknown; absence of a battery is not evidence of AC power.
    power = read() if platform.system() == "Darwin" else {"ac": None, "charge": None}
    if power.get("ac") is not True:
        errors.append("mains power not verified")
    if platform.system() != "Darwin":
        errors.append("current resource guard requires macOS; no telemetry override is available")
    if power.get("charge") is not None and power["charge"] < 20:
        errors.append("battery charge below guard threshold")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", args.label):
        errors.append("invalid run label")
    if not re.fullmatch(r"[a-f0-9]{40}", args.engine_source):
        errors.append("engine source must be a declared full commit SHA")
    if mode == "judge" and args.opponent_source != ORIGINAL:
        errors.append("champion suite opponent must declare b615779")
    hashes = {}
    for name in ("engine", "opponent"):
        path = getattr(args, name)
        if not path.is_file() or not os.access(path, os.X_OK):
            errors.append(name + " executable missing or not executable")
            hashes[name] = None
        else:
            hashes[name] = digest(path.read_bytes())
    if mode == "judge" and hashes["engine"] is not None and hashes["engine"] == hashes["opponent"]:
        errors.append("same build")
    if mode == "sf3" and hashes["opponent"] != SF3_SHA:
        errors.append("Stockfish 3 (2013) binary pin missing or mismatched")
    gates = {}
    if mode == "sf3":
        for name in ("gate1a", "gate2a"):
            try:
                gates[name] = gate(getattr(args, name))
            except (OSError, ValueError, TypeError, KeyError) as error:
                errors.append(name + ": " + audit.safe_error(error))
        if args.gate1a and args.gate2a and args.gate1a.resolve() == args.gate2a.resolve():
            errors.append("1a and 2a require distinct acceptance reports")
    pools = args.pool or [ROOT / "bench/pool/positions.tsv"]
    try:
        rows, pins = load_pools(pools)
    except (OSError, ValueError, TypeError, KeyError, IndexError) as error:
        rows, pins = [], []
        errors.append("opening pool: " + audit.safe_error(error))
    dependencies = ["public_matches.py", "day.py", "day_game.py", "draw_rules.py", "judge.py",
                    "pairs.py", "backfill.py", "mac_guard.py", "run_audit.py", "pool_io.py"]
    command = ["python3", "bench/public_matches.py", "--suite", args.suite,
               "--engine", audit.relative_name(args.engine), "--opponent", audit.relative_name(args.opponent),
               "--engine-source", args.engine_source, "--opponent-source", args.opponent_source,
               "--reserved", audit.relative_name(args.reserved), "--output", audit.relative_name(args.output),
               "--label", args.label, "--jobs", str(args.jobs), "--run"]
    for path in pools:
        command.extend(["--pool", audit.relative_name(path)])
    for name in ("gate1a", "gate2a"):
        if getattr(args, name) is not None:
            command.extend(["--" + name, audit.relative_name(getattr(args, name))])
    identity = dict(run=f"public-actual-draw-v1-{args.suite}-{args.label}", mode=mode, depth=depth,
                    fixed_pairs=count, draw_rule=CURRENT,
                    engine_sha256=hashes["engine"], opponent_sha256=hashes["opponent"],
                    declared_engine_source=args.engine_source,
                    declared_opponent_source=args.opponent_source if mode == "judge" else "Stockfish 3 (2013)",
                    source_identity_scope="source SHA is declared; binary and tool digests are measured",
                    engine_options=SKUA, opponent_options=SKUA if mode == "judge" else SF3,
                    limit=dict(nodes=20000, opponent_depth=depth), threads=1, hash_mb=16,
                    host=dict(system=platform.system(), machine=platform.machine(), release=platform.release()),
                    command_argv=command,
                    pools=pins, prerequisite_gates=gates,
                    tool_sha256={name: digest((ROOT/"bench"/name).read_bytes()) for name in dependencies})
    selected = []
    try:
        selected = preview(args.reserved, rows, identity, count)
    except (OSError, ValueError, TypeError, KeyError) as error:
        errors.append("reservation: " + audit.safe_error(error))
    config = args.output / "config.json"
    if config.exists():
        try:
            previous = json.loads(config.read_text())
            expected = dict(identity, openings_sha256=digest(json.dumps(selected, sort_keys=True).encode()))
            if previous != expected:
                errors.append("incompatible resume: source, options, draw rule or openings changed")
        except (OSError, ValueError) as error:
            errors.append("invalid prior manifest: " + audit.safe_error(error))
    elif args.output.exists() and any(args.output.iterdir()):
        errors.append("output already contains data without a matching current manifest")
    result = dict(schema="skua.public-match-preflight.v1", status="BLOCKED" if errors else "READY",
                  suite=args.suite, planned_pairs=count, planned_games=count*2, early_stopping=False,
                  draw_rule=CURRENT, power_ac=power.get("ac"), charge=power.get("charge"),
                  identity=identity, selected_openings=len(selected), errors=errors,
                  measurements=None, source_commit=audit.command_output(["git", "rev-parse", "HEAD"]))
    return result, identity, rows


def write_status(path, status, **fields):
    atomic(path / "run-status.json", (json.dumps(dict(status=status, draw_rule=CURRENT,
           updated_utc=dt.datetime.now(dt.timezone.utc).isoformat(), **fields), indent=2)+"\n").encode())


def main(argv=None):
    args = parser().parse_args(argv)
    result, identity, rows = preflight(args)
    print(json.dumps(result, indent=2), flush=True)
    if result["status"] != "READY":
        return 2
    if not args.run:
        return 0
    # Same lock as judge.py. No reservation is consumed before all checks pass.
    args.reserved.parent.mkdir(parents=True, exist_ok=True)
    with (args.reserved.parent / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        result, identity, rows = preflight(args)
        if result["status"] != "READY":
            print(json.dumps(result, indent=2), flush=True)
            return 2
        try:
            prepare()
            if read().get("ac") is not True:
                raise ValueError("mains power not verified after guard setup")
        except Exception as error:
            print(json.dumps(dict(status="BLOCKED", errors=[audit.safe_error(error)])))
            return 2
        chosen = reserve(args.reserved, rows, identity, identity["fixed_pairs"])
        args.output.mkdir(parents=True, exist_ok=True)
        settings = dict(identity, engine=str(args.engine.resolve()), opponent=str(args.opponent.resolve()))
        try:
            if identity["mode"] == "sf3":
                check_depth(args.opponent, identity["depth"])
            write_status(args.output, "RUNNING", planned_pairs=identity["fixed_pairs"], measurements=None)
            measured = run(args.output, chosen, settings, Control(args.jobs), args.jobs)
            for name in ("engine", "opponent"):
                if digest(getattr(args, name).read_bytes()) != identity[name+"_sha256"]:
                    raise ValueError(name + " binary changed during run; measurements invalid")
            for name, fingerprint in identity["tool_sha256"].items():
                if digest((ROOT/"bench"/name).read_bytes()) != fingerprint:
                    raise ValueError("referee tools changed during run; measurements invalid")
            if measured["pairs"] != identity["fixed_pairs"] or measured["state"] != "DESCRIPTIVE" or measured["dropped"]:
                raise ValueError("fixed public match is incomplete or used sequential/exclusion filtering")
            write_status(args.output, "COMPLETE", measurements=measured)
            print(json.dumps(measured, indent=2), flush=True)
            return 0
        except (Exception, KeyboardInterrupt, SystemExit) as error:
            write_status(args.output, "ABORTED" if isinstance(error, (KeyboardInterrupt, SystemExit)) else "ERROR",
                         error=audit.safe_error(error), measurements=None,
                         checkpoint_files=len(list(args.output.glob("[0-9]*.json.gz"))))
            print(json.dumps(dict(status="INCOMPLETE", error=audit.safe_error(error), measurements=None)), flush=True)
            return 3


if __name__ == "__main__":
    raise SystemExit(main())
