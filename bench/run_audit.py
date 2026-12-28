#!/usr/bin/env python3
"""Reproducible, fail-closed Skua audit. Python is outside the playing engine.

Only observed data enter reports. A depth or node budget is deterministic for
the pinned engine/configuration; wall time and movetime searches are not.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import html
import importlib.metadata
import io
import json
import math
import os
from pathlib import Path
import platform
import random
import shutil
import statistics
import subprocess
import sys
import time
from typing import Any
from draw_rules import CURRENT, DESCRIPTION, adjudicate

ROOT = Path(__file__).resolve().parents[1]
BASE_COMMIT = "632765e29492f369711d1329c5af9153d4270dbe"
Z95 = 1.959963984540054
CUT_OPTIONS = ("EnableNMP", "EnableLMR", "EnableFutility")
AB_FIELDS = [
    "id", "category", "fen", "budget_kind", "budget_value", "depth",
    "depth_base", "depth_cuts", "same_completed_depth", "run_order",
    "nodes_base", "nodes_cuts", "delta_nodes", "bestmove_base", "bestmove_cuts",
    "score_cp_base", "score_cp_cuts", "score_mate_base", "score_mate_cuts",
    "score_diff", "elapsed_ms_base", "elapsed_ms_cuts",
    "engine_time_ms_base", "engine_time_ms_cuts", "completed_base", "completed_cuts",
]
GAME_FIELDS = [
    "game_id", "pair_id", "opening_id", "fen", "skua_color", "status",
    "result", "skua_result", "termination", "played_plies", "skua_nodes",
    "stockfish_nodes", "elapsed_ms", "budget_kind", "budget_value",
    "hash_mb", "threads", "error",
]
MOVE_FIELDS = [
    "game_id", "played_ply", "engine", "color", "move", "depth", "nodes",
    "score_cp", "score_mate", "score_bound", "completed_iteration", "elapsed_ms", "engine_time_ms",
]


class AuditError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def command_output(command: list[str], cwd: Path = ROOT) -> str | None:
    try:
        result = subprocess.run(command, cwd=cwd, text=True, capture_output=True,
                                timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.rstrip("\n") if result.returncode == 0 else None


def relative_name(path: Path) -> str:
    """Reports expose repo-relative paths or an external binary's basename."""
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.name


def sanitized_text(value: object) -> str:
    text = str(value)
    for path in (str(ROOT), str(ROOT.parent), str(Path.home())):
        if path and path != "/":
            text = text.replace(path, "<workspace>")
    return text


def safe_error(error: object) -> str:
    return sanitized_text(error)[:2000]


def require_oracle() -> Any:
    try:
        import chess
        import chess.engine
        import chess.pgn
    except ImportError as error:
        raise AuditError("Install the existing README pins: python-chess==1.999 chess==1.11.2") from error
    if chess.__version__ != "1.11.2" or importlib.metadata.version("python-chess") != "1.999":
        raise AuditError("Oracle version mismatch: require python-chess==1.999 chess==1.11.2")
    return chess


def read_epd(path: Path, minimum: int, maximum: int | None = None) -> list[dict[str, Any]]:
    chess = require_oracle()
    records: list[dict[str, Any]] = []
    ids, positions = set(), set()
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            board = chess.Board()
            operations = board.set_epd(line)
        except ValueError as error:
            raise AuditError(f"{relative_name(path)}:{number}: invalid EPD") from error
        ident = operations.get("id")
        if not isinstance(ident, str) or not ident or ident in ids:
            raise AuditError(f"{relative_name(path)}:{number}: missing or duplicate id")
        if not board.is_valid() or board.is_game_over(claim_draw=True):
            raise AuditError(f"{relative_name(path)}:{number}: invalid or terminal fixture")
        fen = board.fen(en_passant="fen")
        # Clocks do not turn an otherwise identical opening into a new sample.
        position = " ".join(fen.split()[:4])
        if position in positions:
            raise AuditError(f"{relative_name(path)}:{number}: duplicate position")
        ids.add(ident)
        positions.add(position)
        records.append({"id": ident, "fen": fen,
                        "category": operations.get("c1", "unspecified"),
                        "provenance": operations.get("c0", "unspecified")})
    if len(records) < minimum or (maximum is not None and len(records) > maximum):
        raise AuditError(f"{relative_name(path)} has {len(records)} positions; expected {minimum}..{maximum or 'unbounded'}")
    return records


def wilson(successes: int, trials: int) -> dict[str, Any] | None:
    """Two-sided Wilson score interval for binary successes, not chess score."""
    if not isinstance(successes, int) or not isinstance(trials, int) or not 0 <= successes <= trials:
        raise ValueError("require integers 0 <= successes <= trials")
    if trials == 0:
        return None
    proportion = successes / trials
    z2 = Z95 * Z95
    denominator = 1 + z2 / trials
    center = (proportion + z2 / (2 * trials)) / denominator
    half = Z95 * math.sqrt(proportion * (1 - proportion) / trials + z2 / (4 * trials * trials)) / denominator
    return {"successes": successes, "trials": trials, "estimate": proportion,
            "low": max(0.0, center - half), "high": min(1.0, center + half)}


def quantile(values: list[float], probability: float) -> float:
    index = (len(values) - 1) * probability
    lower = math.floor(index)
    upper = math.ceil(index)
    return values[lower] + (values[upper] - values[lower]) * (index - lower)


def pair_hoeffding(win_rate: float, non_loss_rate: float, pairs: int) -> dict[str, Any] | None:
    """Conditional interval for bounded pair means; no game-independence claim.

    For independent Xi in [0,1], Hoeffding gives
    P(|mean(X)-mean(E[X])| >= e) <= 2 exp(-2 m e^2).
    Games inside Xi may be dependent. Independence across opening pairs and a
    probability model for those outcomes are assumptions, not facts of this
    fixed deterministic experiment. Related prefixes/censoring can violate it.
    Reference: Hoeffding (1963), DOI 10.1080/01621459.1963.10500830.
    """
    if pairs == 0:
        return None
    if pairs < 0 or not 0 <= win_rate <= non_loss_rate <= 1:
        raise ValueError("invalid bounded pair observations")
    half = math.sqrt(math.log(2 / .05) / (2 * pairs))
    def interval(value: float) -> dict[str, float]:
        return {"estimate": value, "low": max(0.0, value - half), "high": min(1.0, value + half)}
    return {"method": "Hoeffding bound on independent [0,1] pair means", "confidence": .95,
            "n_pairs": pairs, "half_width": half,
            "win_rate": interval(win_rate), "non_loss_rate": interval(non_loss_rate),
            "assumptions": "Conditional on independent opening-pair outcomes; within-pair dependence allowed. This fixed book is not a random population sample. Related opening lines and selective censoring can invalidate coverage; no extrapolated win probability."}


def pair_statistics(rows: list[dict[str, Any]], seed: int, resamples: int = 5000) -> dict[str, Any]:
    """Exclude an entire pair if either color is censored, missing or erroneous."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        groups.setdefault(str(row["pair_id"]), []).append(row)
    complete = []
    for pair in groups.values():
        if (len(pair) == 2 and {r["skua_color"] for r in pair} == {"white", "black"}
                and len({r["fen"] for r in pair}) == 1
                and all(r["status"] == "COMPLETE" and r["skua_result"] in {"W", "D", "L"} for r in pair)):
            complete.append(pair)
    counted = [row for pair in complete for row in pair]
    counts = {letter: sum(row["skua_result"] == letter for row in counted) for letter in "WDL"}
    n = len(counted)
    reference = {"win_rate": wilson(counts["W"], n),
                 "non_loss_rate": wilson(counts["W"] + counts["D"], n),
                 "interpretation": "Marginal binomial reference only: games within an opening pair are dependent. No independent-game coverage claim or extrapolation."}
    bootstrap = None
    if len(complete) >= 2:
        rng = random.Random(seed)
        successes = [(sum(row["skua_result"] == "W" for row in pair),
                      sum(row["skua_result"] in "WD" for row in pair)) for pair in complete]
        wins, non_losses = [], []
        for _ in range(resamples):
            chosen = [successes[rng.randrange(len(successes))] for _ in successes]
            wins.append(sum(value[0] for value in chosen) / n)
            non_losses.append(sum(value[1] for value in chosen) / n)
        wins.sort()
        non_losses.sort()
        bootstrap = {"resampling_unit": "whole opening pair", "seed": seed,
                     "resamples": resamples,
                     "win_rate": [quantile(wins, .025), quantile(wins, .975)],
                     "non_loss_rate": [quantile(non_losses, .025), quantile(non_losses, .975)],
                     "interpretation": "Exploratory percentile bootstrap, conditional on completed pairs in this fixed book. Boundary samples can give degenerate intervals; related opening lines may remain dependent."}
    return {"W": counts["W"], "D": counts["D"], "L": counts["L"], "N": n,
            "attempted_games": len(rows), "complete_pairs": len(complete),
            "excluded_pairs": len(groups) - len(complete),
            "completed_games_before_pair_filter": sum(row["status"] == "COMPLETE" for row in rows),
            "censored_games": sum(row["status"] == "CENSORED" for row in rows),
            "timeout_games": sum(row["status"] == "TIMEOUT" for row in rows),
            "error_games": sum(row["status"] == "ERROR" for row in rows),
            "noncomplete_games": sum(row["status"] != "COMPLETE" for row in rows),
            "wilson_ci_95": reference, "pair_bootstrap_percentiles_95": bootstrap,
            "pair_hoeffding_ci_95": pair_hoeffding(counts["W"] / n, (counts["W"] + counts["D"]) / n, len(complete)) if n else None}


def open_csv(path: Path, fields: list[str]):
    stream = path.open("w", encoding="utf-8", newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    stream.flush()
    return stream, writer


def budget(args: argparse.Namespace) -> dict[str, Any]:
    return {"kind": args.budget, "value": getattr(args, args.budget),
            "units": {"depth": "plies", "nodes": "reported search nodes", "movetime": "milliseconds"}[args.budget]}


def limit(args: argparse.Namespace):
    chess = require_oracle()
    if args.budget == "movetime":
        return chess.engine.Limit(time=args.movetime / 1000)
    return chess.engine.Limit(**{args.budget: getattr(args, args.budget)})


def match_arguments(args: argparse.Namespace) -> argparse.Namespace:
    """Keep the match budget independent of the ablation workload."""
    values = vars(args).copy()
    values.update(budget=args.match_budget, depth=args.match_depth,
                  nodes=args.match_nodes, movetime=args.match_movetime)
    return argparse.Namespace(**values)


def open_traced_engine(path: Path, timeout: float, commands: list[str]):
    """Record actual outgoing UCI option commands without collecting search logs."""
    chess = require_oracle()
    class TracedProtocol(chess.engine.UciProtocol):
        latest_score_bound: str | None = None

        def send_line(self, line: str) -> None:
            if line.startswith("setoption "):
                commands.append(sanitized_text(line))
            if line.startswith("go "):
                self.latest_score_bound = None
            super().send_line(line)

        def line_received(self, line: str) -> None:
            bound = uci_score_bound(line)
            if bound is not None:
                self.latest_score_bound = bound
            super().line_received(line)
    return chess.engine.SimpleEngine.popen(TracedProtocol, str(path), timeout=timeout)


def uci_score_bound(line: str) -> str | None:
    """Bound from this score line, before python-chess merges stale info flags."""
    fields = line.split()
    if len(fields) < 2 or fields[0] != "info" or fields[1] == "string" or "score" not in fields:
        return None
    index = fields.index("score")
    if len(fields) <= index + 2 or fields[index + 1] not in {"cp", "mate"}:
        return None
    try:
        int(fields[index + 2])
    except ValueError:
        return None
    tag = fields[index + 3] if len(fields) > index + 3 else None
    return "LOWER" if tag == "lowerbound" else "UPPER" if tag == "upperbound" else "EXACT"


def latest_score_info(engine: Any, info: dict[str, Any]) -> dict[str, Any]:
    """Keep the score's actual tag, rather than a flag from an earlier info row."""
    observed = engine.protocol.latest_score_bound
    if observed is None:
        return info
    result = {key: value for key, value in info.items() if key not in {"lowerbound", "upperbound"}}
    if observed != "EXACT":
        result["lowerbound" if observed == "LOWER" else "upperbound"] = True
    return result


def option_metadata(engine: Any, requested: dict[str, Any]) -> dict[str, Any]:
    advertised = [{"name": option.name, "type": option.type, "default": option.default,
                   "min": option.min, "max": option.max, "var": option.var}
                  for option in engine.options.values()]
    return {"advertised_uci_options": advertised,
            "advertised_defaults": {item["name"]: item["default"] for item in advertised if item["type"] != "button"},
            "applied_options": requested,
            "protocol_cached_options": dict(engine.protocol.config),
            "option_evidence": "Defaults advertised at UCI startup plus requested settings accepted by the pinned client. protocol_cached_options is python-chess state, not engine readback. Per-game actual sent setoption commands are retained in stockfish_options.jsonl; defaults need not cause a redundant setoption command."}


def configure(engine: Any, args: argparse.Namespace, skua: bool, cuts: bool) -> dict[str, Any]:
    requested: dict[str, Any] = {"Hash": args.hash_mb, "Threads": args.threads}
    if skua:
        requested.update({name: cuts for name in CUT_OPTIONS})
    else:
        # Disable strength handicaps and tablebases when advertised. Stockfish's
        # own executable/embedded evaluation stays external and is fingerprinted.
        for name, value in (("UCI_LimitStrength", False), ("SyzygyPath", ""),
                            ("UCI_AnalyseMode", False), ("Skill Level", 20)):
            if name in engine.options:
                requested[name] = value
    missing = [name for name in requested if name not in engine.options]
    if missing:
        raise AuditError("Missing required UCI options: " + ", ".join(missing))
    engine.configure(requested)
    engine.ping()
    return requested


def search_result(info: dict[str, Any], board: Any, move: Any, elapsed: float,
                  allow_bound: bool = False) -> dict[str, Any]:
    if "nodes" not in info or "depth" not in info or "score" not in info:
        raise AuditError("Search omitted required UCI nodes, depth or score")
    if any(not isinstance(info[key], int) or info[key] < 0 for key in ("nodes", "depth")):
        raise AuditError("Search reported invalid negative/noninteger depth or node count")
    bounded = bool(info.get("lowerbound") or info.get("upperbound"))
    if info.get("lowerbound") and info.get("upperbound"):
        raise AuditError("Root score is tagged with contradictory bounds")
    if bounded and not allow_bound:
        raise AuditError("Root score is a bound, not an exact completed-iteration score")
    if move is None or move not in board.legal_moves:
        raise AuditError("Engine returned no legal move for a nonterminal fixture")
    score = info["score"].pov(board.turn)
    return {"nodes": int(info["nodes"]), "depth": int(info["depth"]),
            "score_cp": score.score(), "score_mate": score.mate(),
            "score_bound": "LOWER" if info.get("lowerbound") else "UPPER" if info.get("upperbound") else "EXACT",
            "completed": info["depth"] > 0 and not bounded,
            "bestmove": move.uci(), "elapsed_ms": elapsed * 1000,
            "engine_time_ms": info["time"] * 1000 if "time" in info else None}


def ablation(args: argparse.Namespace, fixtures: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, Any]]:
    chess = require_oracle()
    rng = random.Random(args.seed)
    rows, engine_metadata = [], {}
    csv_stream, writer = open_csv(args.output / "ablation_nodes.csv", AB_FIELDS)
    try:
        for fixture in fixtures:
            variants = [("base", False), ("cuts", True)]
            rng.shuffle(variants)
            measured = {}
            for name, cuts in variants:
                # Each side of every pair starts from a fresh process, empty TT,
                # identical FEN and identical resource options.
                with chess.engine.SimpleEngine.popen_uci(str(args.engine), timeout=args.timeout) as engine:
                    config = configure(engine, args, skua=True, cuts=cuts)
                    engine_metadata = {"uci_name": engine.id.get("name", "UNVERIFIED"),
                                       "options_base": {**config, **{key: False for key in CUT_OPTIONS}},
                                       "options_cuts": {**config, **{key: True for key in CUT_OPTIONS}}}
                    board = chess.Board(fixture["fen"])
                    started = time.monotonic()
                    result = engine.play(board, limit(args), info=chess.engine.INFO_ALL)
                    measured[name] = search_result(result.info, board, result.move, time.monotonic() - started)
                    value = measured[name]
                    if args.budget == "depth" and value["depth"] != args.depth:
                        raise AuditError(f"{fixture['id']}/{name}: completed depth {value['depth']} differs from requested {args.depth}")
                    if args.budget == "nodes" and value["nodes"] > args.nodes:
                        raise AuditError(f"{fixture['id']}/{name}: reported node budget exceeded")
            base, cuts = measured["base"], measured["cuts"]
            row = {"id": fixture["id"], "category": fixture["category"], "fen": fixture["fen"],
                   "budget_kind": args.budget, "budget_value": budget(args)["value"],
                   "depth": args.depth if args.budget == "depth" else None,
                   "depth_base": base["depth"], "depth_cuts": cuts["depth"],
                   "same_completed_depth": base["completed"] and cuts["completed"] and base["depth"] == cuts["depth"],
                   "run_order": "/".join(name for name, _ in variants),
                   "nodes_base": base["nodes"], "nodes_cuts": cuts["nodes"],
                   "delta_nodes": cuts["nodes"] - base["nodes"],
                   "bestmove_base": base["bestmove"], "bestmove_cuts": cuts["bestmove"],
                   "score_cp_base": base["score_cp"], "score_cp_cuts": cuts["score_cp"],
                   "score_mate_base": base["score_mate"], "score_mate_cuts": cuts["score_mate"],
                   "score_diff": cuts["score_cp"] - base["score_cp"] if base["completed"] and cuts["completed"] and base["score_cp"] is not None and cuts["score_cp"] is not None else None,
                   "elapsed_ms_base": base["elapsed_ms"], "elapsed_ms_cuts": cuts["elapsed_ms"],
                   "engine_time_ms_base": base["engine_time_ms"], "engine_time_ms_cuts": cuts["engine_time_ms"],
                   "completed_base": base["completed"], "completed_cuts": cuts["completed"]}
            writer.writerow(row)
            csv_stream.flush()
            rows.append(row)
            print(f"ablation {len(rows)}/{len(fixtures)} {fixture['id']}: delta_nodes={row['delta_nodes']}", flush=True)
    finally:
        csv_stream.close()
    deltas = [row["delta_nodes"] for row in rows]
    summary = {"status": "MEASURED", "positions": len(rows), "budget": budget(args),
               "delta_definition": "nodes_cuts - nodes_base; negative means fewer counted nodes in this run",
               "mean_delta_nodes": statistics.mean(deltas), "median_delta_nodes": statistics.median(deltas),
               "total_nodes_base": sum(row["nodes_base"] for row in rows),
               "total_nodes_cuts": sum(row["nodes_cuts"] for row in rows),
               "bestmove_comparison_pairs": sum(row["completed_base"] and row["completed_cuts"] for row in rows),
               "bestmove_changes": sum(row["completed_base"] and row["completed_cuts"] and row["bestmove_base"] != row["bestmove_cuts"] for row in rows),
               "cp_score_changes": sum(row["score_diff"] not in (0, None) for row in rows),
               "mate_score_pairs": sum(row["score_mate_base"] is not None or row["score_mate_cuts"] is not None for row in rows),
               "completed_depth_mismatches": sum(row["completed_base"] and row["completed_cuts"] and not row["same_completed_depth"] for row in rows),
               "incomplete_searches": sum(int(not row["completed_base"]) + int(not row["completed_cuts"]) for row in rows),
               "pairs_with_incomplete_search": sum(not (row["completed_base"] and row["completed_cuts"]) for row in rows),
               "order": "seeded AB/BA per FEN, fresh process per variant; one observation per variant",
               "interpretation": "Ablation is a finite search-work comparison, not move-quality evidence. Depth-0 fallback searches have no completed iteration and are excluded from score differences/bestmove comparisons. Selective cuts can change scores and moves. Equal node budgets do not imply equal completed depth; movetime is environment-dependent."}
    return summary, rows, engine_metadata


def find_stockfish(argument: str | None) -> Path | None:
    if argument:
        located = shutil.which(argument)
        path = Path(located or argument).resolve()
        if not path.is_file() or not os.access(path, os.X_OK):
            raise AuditError("Explicit Stockfish executable does not exist or is not executable")
        return path
    located = shutil.which("stockfish")
    candidates = [Path(located)] if located else [Path("/usr/games/stockfish"), Path("/usr/local/games/stockfish")]
    return next((path.resolve() for path in candidates if path.is_file() and os.access(path, os.X_OK)), None)


def validate_game_pgn(text: str, opening_fen: str, final_board: Any,
                      played_plies: int, result: str) -> None:
    """Check every exported move and the exact six-field initial/final position."""
    chess = require_oracle()
    source = io.StringIO(text)
    game = chess.pgn.read_game(source)
    if game is None or game.errors or chess.pgn.read_game(source) is not None:
        raise AuditError("PGN export did not parse as exactly one valid game")
    board = game.board()
    initial = chess.Board(opening_fen)
    if board.fen(en_passant="fen") != initial.fen(en_passant="fen") or game.headers["Result"] != result:
        raise AuditError("PGN opening/result differs from the measured game")
    count = 0
    for move in game.mainline_moves():
        if move not in board.legal_moves:
            raise AuditError("PGN export contains an illegal move")
        board.push(move)
        count += 1
    if count != played_plies or board.fen(en_passant="fen") != final_board.fen(en_passant="fen"):
        raise AuditError("PGN replay differs from the measured final board")


def one_game(args: argparse.Namespace, opening: dict[str, Any], pair_id: int,
             skua_white: bool, stockfish_path: Path, move_writer: Any,
             option_writer: Any = None) -> tuple[dict[str, Any], str]:
    chess = require_oracle()
    board = chess.Board(opening["fen"])
    ident = f"{pair_id:03d}-{'W' if skua_white else 'B'}"
    started = time.monotonic()
    status, result_text, outcome, error_text = "CENSORED", "*", None, ""
    termination = "maximum additional plies reached; not adjudicated as a draw"
    played = 0
    totals: dict[str, int | None] = {"skua": 0, "stockfish": 0}
    names = {"skua": "skua-v1.0", "stockfish": "Stockfish"}
    sent: dict[str, list[str]] = {"skua": [], "stockfish": []}
    requested: dict[str, Any] = {}
    opened: dict[str, Any] = {}
    try:
        with open_traced_engine(args.engine, args.timeout, sent["skua"]) as skua, \
             open_traced_engine(stockfish_path, args.timeout, sent["stockfish"]) as opponent:
            opened.update(skua=skua, stockfish=opponent)
            requested["skua"] = configure(skua, args, skua=True, cuts=True)
            requested["stockfish"] = configure(opponent, args, skua=False, cuts=False)
            names = {"skua": skua.id.get("name", "skua-v1.0"), "stockfish": opponent.id.get("name", "Stockfish")}
            for ply in range(args.max_plies):
                outcome = adjudicate(board)
                if outcome is not None:
                    break
                is_skua = board.turn == skua_white
                name = "skua" if is_skua else "stockfish"
                engine = skua if is_skua else opponent
                tick = time.monotonic()
                response = engine.play(board, limit(args), game=ident, info=chess.engine.INFO_ALL)
                measured = search_result(latest_score_info(engine, response.info), board, response.move,
                                         time.monotonic() - tick, allow_bound=True)
                # Stockfish may stop after an iteration rather than the precise
                # requested node; retain actual counts instead of hiding overshoot.
                totals[name] = int(totals[name]) + measured["nodes"]
                move_writer.writerow({"game_id": ident, "played_ply": ply + 1, "engine": name,
                                      "color": "white" if board.turn else "black", "move": measured["bestmove"],
                                      "depth": measured["depth"], "nodes": measured["nodes"],
                                      "score_cp": measured["score_cp"], "score_mate": measured["score_mate"],
                                      "score_bound": measured["score_bound"],
                                      "completed_iteration": measured["completed"],
                                      "elapsed_ms": measured["elapsed_ms"], "engine_time_ms": measured["engine_time_ms"]})
                board.push(response.move)
                played += 1
            outcome = adjudicate(board)
            if outcome is not None:
                status = "COMPLETE"
                result_text = outcome.result()
                termination = outcome.termination.name
    except (TimeoutError, subprocess.TimeoutExpired) as error:
        status, error_text = "TIMEOUT", safe_error(error)
        result_text = "*"
        termination = "engine/protocol timeout; no W/D/L assignment"
    except Exception as error:
        # A protocol failure is evidence about the run, never an invented loss
        # for the opponent or a draw assigned by the ply cap.
        status, error_text = "ERROR", safe_error(error)
        result_text = "*"
        termination = "engine/protocol failure; censored without a W/D/L assignment"
    skua_result = None
    if status == "COMPLETE":
        skua_result = "D" if outcome.winner is None else "W" if outcome.winner == skua_white else "L"
    row = {"game_id": ident, "pair_id": pair_id, "opening_id": opening["id"], "fen": opening["fen"],
           "skua_color": "white" if skua_white else "black", "status": status, "result": result_text,
           "skua_result": skua_result, "termination": termination, "played_plies": played,
           "skua_nodes": totals["skua"], "stockfish_nodes": totals["stockfish"],
           "elapsed_ms": (time.monotonic() - started) * 1000,
           "budget_kind": args.budget, "budget_value": budget(args)["value"],
           "hash_mb": args.hash_mb, "threads": args.threads, "error": error_text}
    game = chess.pgn.Game.from_board(board)
    game.headers.update({"Event": "Skua audit", "Site": "local", "Date": dt.datetime.now(dt.timezone.utc).strftime("%Y.%m.%d"),
                         "Round": ident, "White": names["skua"] if skua_white else names["stockfish"],
                         "Black": names["stockfish"] if skua_white else names["skua"], "Result": result_text,
                         "Termination": termination, "OpeningId": opening["id"], "PairId": str(pair_id),
                         "SetUp": "1", "FEN": opening["fen"],
                         "RunLabel": args.run_label, "BudgetKind": args.budget,
                         "BudgetValue": str(budget(args)["value"]), "HashMB": str(args.hash_mb),
                         "Threads": str(args.threads), "DrawRule": CURRENT})
    pgn = str(game.accept(chess.pgn.StringExporter(headers=True, variations=False, comments=True)))
    validate_game_pgn(pgn, opening["fen"], board, played, result_text)
    if option_writer is not None:
        option_writer.write(json.dumps({"game_id": ident, "opening_id": opening["id"], "status": status,
                           "requested_options": requested,
                           "protocol_cached_options": {name: dict(engine.protocol.config) for name, engine in opened.items()},
                           "sent_setoption_commands": sent}, allow_nan=False, sort_keys=True) + "\n")
        option_writer.flush()
    return row, pgn


def stockfish_match(args: argparse.Namespace, openings: list[dict[str, Any]], path: Path | None) -> tuple[dict[str, Any], Any, dict[str, Any]]:
    game_stream, game_writer = open_csv(args.output / "stockfish_games.csv", GAME_FIELDS)
    move_stream, move_writer = open_csv(args.output / "stockfish_moves.csv", MOVE_FIELDS)
    pgn_stream = (args.output / "stockfish_games.pgn").open("w", encoding="utf-8")
    option_stream = (args.output / "stockfish_options.jsonl").open("w", encoding="utf-8")
    try:
        if path is None:
            return {"status": "SKIPPED", "reason": "stockfish not found", "W": None, "D": None, "L": None, "N": None}, None, {"status": "SKIPPED", "reason": "stockfish not found"}
        match_args = match_arguments(args)
        fingerprint = sha256_file(path)
        if args.stockfish_sha256 and fingerprint != args.stockfish_sha256.lower():
            raise AuditError("Stockfish binary SHA256 differs from the requested pin")
        probe_commands: list[str] = []
        with open_traced_engine(path, args.timeout, probe_commands) as engine:
            config = configure(engine, match_args, skua=False, cuts=False)
            metadata = {"status": "FOUND", "binary": path.name, "sha256": fingerprint,
                        "uci_name": engine.id.get("name", "UNVERIFIED"), "options": config,
                        **option_metadata(engine, config), "probe_sent_setoption_commands": probe_commands,
                        "evaluation": "External binary's installed default; no labels or weights imported into Skua",
                        "pin": "REQUIRED_AND_MATCHED" if args.stockfish_sha256 else "UNPINNED: use --stockfish-sha256 with this digest on replay"}
        order = list(enumerate(openings, 1))
        rng = random.Random(args.seed)
        rng.shuffle(order)
        rows = []
        for pair_id, opening in order:
            colors = [True, False]
            rng.shuffle(colors)
            for skua_white in colors:
                row, pgn = one_game(match_args, opening, pair_id, skua_white, path, move_writer, option_stream)
                game_writer.writerow(row)
                game_stream.flush()
                move_stream.flush()
                pgn_stream.write(pgn + "\n\n")
                pgn_stream.flush()
                rows.append(row)
                print(f"stockfish {len(rows)}/{2 * len(openings)} {row['game_id']}: {row['status']} {row['skua_result'] or '*'}", flush=True)
        if sha256_file(path) != fingerprint:
            raise AuditError("Stockfish binary changed while the match was running")
        stats = pair_statistics(rows, args.seed)
        wilson_data = stats.pop("wilson_ci_95")
        stats.update({"status": "PARTIAL" if stats["noncomplete_games"] or stats["attempted_games"] < 2 * len(openings) else "MEASURED",
                      "planned_pairs": len(openings), "scheduled_games": len(openings) * 2,
                      "population": "Only complete paired-color games from this exact fixed opening corpus",
                      "draw_policy": DESCRIPTION,
                      "draw_rule_version": CURRENT,
                      "censor_policy": "Ply caps, timeouts and engine errors retain distinct statuses without W/D/L. Both games of an incomplete pair are excluded from rates. Per-game failures do not cancel later scheduled games.",
                      "budget": budget(match_args),
                      "skua_options": {"Hash": args.hash_mb, "Threads": args.threads, **{name: True for name in CUT_OPTIONS}},
                      "max_additional_plies": args.max_plies, "fresh_processes_per_game": True})
        return stats, wilson_data, metadata
    finally:
        game_stream.close()
        move_stream.close()
        pgn_stream.close()
        option_stream.close()


def machine_metadata(args: argparse.Namespace) -> dict[str, Any]:
    cpu = platform.processor() or "UNVERIFIED"
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.partition(":")[2].strip()
                break
    files = command_output(["git", "ls-files", "-c", "-o", "--exclude-standard", "-z"])
    digest, included = hashlib.sha256(), 0
    if files is not None:
        for name in sorted(set(files.split("\0"))):
            path = ROOT / name
            if not name or not path.is_file() or path.is_relative_to(args.output):
                continue
            if name.startswith(("_build/", ".venv/", "bench/out/")) or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            data = path.read_bytes()
            digest.update(name.encode("utf-8") + b"\0" + str(len(data)).encode("ascii") + b"\0" + data)
            included += 1
    raw_status = command_output(["git", "status", "--porcelain=v1", "--untracked-files=all"])
    dirty = [line for line in (raw_status or "").splitlines()
             if not (ROOT / line[3:]).is_relative_to(args.output)
             and not line[3:].startswith("bench/out/")
             and "__pycache__" not in Path(line[3:]).parts and not line.endswith(".pyc")]
    compiler = shutil.which("ocamlopt")
    dune = shutil.which("dune")
    config = command_output([compiler, "-config"]) if compiler else None
    config_map = dict(line.split(": ", 1) for line in (config or "").splitlines() if ": " in line)
    flags = []
    for file in (ROOT / "dune", ROOT / "engine/dune", ROOT / "dune-project"):
        if file.exists():
            flags.append({"file": relative_name(file), "sha256": sha256_file(file)})
    affinity = sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None
    cgroups = {}
    for name in ("cpu.max", "memory.max"):
        path = Path("/sys/fs/cgroup") / name
        if path.exists():
            cgroups[name] = path.read_text().strip()
    requested = ["python3", "bench/run_audit.py", "--engine", relative_name(args.engine),
                 "--invariants", relative_name(args.invariants), "--search-tests", relative_name(args.search_tests),
                 "--output", relative_name(args.output),
                 "--budget", args.budget, "--" + args.budget, str(getattr(args, args.budget)),
                 "--match-budget", args.match_budget, "--match-" + args.match_budget,
                 str(getattr(args, "match_" + args.match_budget)), "--run-label", args.run_label,
                 "--hash-mb", str(args.hash_mb), "--threads", str(args.threads), "--seed", str(args.seed),
                 "--max-plies", str(args.max_plies), "--timeout", str(args.timeout),
                 "--invariant-timeout", str(args.invariant_timeout)]
    if args.stockfish:
        requested.extend(["--stockfish", Path(args.stockfish).name])
    if args.stockfish_sha256:
        requested.extend(["--stockfish-sha256", args.stockfish_sha256])
    if args.prior_exports_unavailable:
        requested.append("--prior-exports-unavailable")
    if args.recovery_note:
        requested.extend(["--recovery-note", sanitized_text(args.recovery_note)])
    if args.replace_output:
        requested.append("--replace-output")
    return {"base_commit": BASE_COMMIT, "git_commit": command_output(["git", "rev-parse", "HEAD"]),
            "draw_rule_version": CURRENT,
            "source_tree": command_output(["git", "rev-parse", "HEAD^{tree}"]),
            "run_label": args.run_label,
            "recovery_provenance": {"prior_exports_unavailable": args.prior_exports_unavailable,
                                    "note": sanitized_text(args.recovery_note),
                                    "measurement_origin": "New execution in this run; source recovery does not recover old measurements."},
            "git_branch": command_output(["git", "branch", "--show-current"]),
            "source_dirty_excluding_output": bool(dirty), "dirty_paths": dirty,
            "source_sha256": digest.hexdigest() if included else None,
            "source_files_hashed": included, "source_digest_definition": "sorted git-tracked and nonignored untracked repo files except generated output; path NUL length NUL bytes",
            "engine_binary": relative_name(args.engine), "engine_sha256": sha256_file(args.engine) if args.engine.is_file() else None,
            "ocaml_version": command_output([compiler, "-version"]) if compiler else None,
            "dune_version": command_output([dune, "--version"]) if dune else None,
            "compiler_config": {key: config_map.get(key) for key in ("version", "architecture", "model", "word_size", "flambda", "native_c_compiler", "native_c_libraries", "ccomp_type")},
            "build_config_files": flags,
            "compiler_flags": "See recorded compile commands in build_commands.txt; no inference from source-only flags",
            "python_version": platform.python_version(), "python_chess_distribution": importlib.metadata.version("python-chess"),
            "chess_version": importlib.metadata.version("chess"),
            "os": {"system": platform.system(), "release": platform.release(), "machine": platform.machine()},
            "cpu_model": cpu, "logical_cpus": os.cpu_count(), "cpu_affinity": affinity,
            "cgroup_limits": cgroups, "threads": args.threads, "hash_mb": args.hash_mb,
            "budget": budget(args), "match_budget": budget(match_arguments(args)),
            "seed": args.seed, "command_argv": requested,
            "reproducibility": "Deterministic position/order/configuration inputs. Wall time, scheduling and movetime output can vary. Fixed depth is not equal compute across engines; equal requested nodes are not equal elapsed time or identical work. Actual per-ply nodes, including opponent overshoot, are retained."}


def write_build_commands(output: Path, binary: Path) -> dict[str, Any]:
    """Keep the compiler command lines, without exposing absolute local paths."""
    log = ROOT / "_build/skua-audit-build.log"
    if not log.is_file():
        log = ROOT / "_build/log"
    commands = []
    first_line = ""
    newer = False
    if log.is_file():
        lines = log.read_text(errors="replace").splitlines()
        first_line = lines[0] if lines else ""
        newer = binary.is_file() and log.stat().st_mtime_ns >= binary.stat().st_mtime_ns
        for line in lines:
            if line.startswith("$") and any(token in line for token in ("ocamlopt", "ocamlc")):
                commands.append(sanitized_text(line))
    (output / "build_commands.txt").write_text("\n".join(commands) + "\n", encoding="utf-8")
    links_binary = any("skua.exe" in line and "ocamlopt" in line for line in commands)
    return {"status": "RECORDED" if newer and links_binary else "UNVERIFIED",
            "raw_commands": relative_name(output / "build_commands.txt"),
            "command_count": len(commands), "contains_skua_native_link": links_binary,
            "build_log_not_older_than_binary": newer,
            "build_profile": "release" if "--profile release" in first_line else None,
            "build_invocation": sanitized_text(first_line),
            "build_log_sha256": sha256_file(log) if log.is_file() else None}


def run_json_gate(args: argparse.Namespace, binary: Path, stem: str,
                  required_checks: tuple[str, ...]) -> dict[str, Any]:
    if not binary.is_file():
        raise AuditError(f"{stem} executable missing; build its test target first")
    started = time.monotonic()
    result = subprocess.run([str(binary), "--json"], cwd=ROOT, text=True,
                            capture_output=True, timeout=args.invariant_timeout, check=False)
    (args.output / f"{stem}.stdout.txt").write_text(sanitized_text(result.stdout), encoding="utf-8")
    (args.output / f"{stem}.stderr.txt").write_text(sanitized_text(result.stderr), encoding="utf-8")
    if result.returncode:
        raise AuditError(f"{stem} executable failed with exit status {result.returncode}; see {stem}.stderr.txt")
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise AuditError(f"{stem} executable did not return valid JSON") from error
    if not isinstance(data, dict) or any(data.get(key) is not True for key in required_checks):
        raise AuditError(f"{stem} JSON did not confirm: " + ", ".join(required_checks))
    data["audit_wall_seconds"] = time.monotonic() - started
    (args.output / f"{stem}.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return data


def run_invariants(args: argparse.Namespace) -> dict[str, Any]:
    return run_json_gate(args, args.invariants, "invariants", ("perft_ok", "roundtrip_ok", "zobrist_ok"))


def run_search_tests(args: argparse.Namespace) -> dict[str, Any]:
    return run_json_gate(args, args.search_tests, "search_checks",
                         ("search_ok", "pvs_reference_ok", "terminals_ok", "budget_cancel_ok",
                          "pv_legality_ok", "determinism_ok", "tt_bounds_context_ok"))


def display(value: Any) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:,.4f}"
    return str(value)


def table(headers: list[str], rows: list[list[Any]]) -> str:
    head = "".join("<th>" + html.escape(label) + "</th>" for label in headers)
    body = "".join("<tr>" + "".join("<td>" + html.escape(display(value)) + "</td>" for value in row) + "</tr>" for row in rows)
    return '<div class="scroll"><table><thead><tr>' + head + "</tr></thead><tbody>" + body + "</tbody></table></div>"


def render_html(summary: dict[str, Any], ablation_rows: list[dict[str, Any]]) -> str:
    metadata = summary.get("metadata", {})
    ab = summary.get("ablation_summary", {})
    sf = summary.get("stockfish_wdl", {})
    ci = summary.get("wilson_ci_95") or {}
    facts = [["Run status", summary["status"]], ["Run label", metadata.get("run_label")],
             ["Generated UTC", summary["generated_utc"]], ["Source tree", metadata.get("source_tree")],
             ["Commit", metadata.get("git_commit")], ["Source changes", metadata.get("source_dirty_excluding_output")],
             ["Source digest", metadata.get("source_sha256")], ["Engine digest", metadata.get("engine_sha256")],
             ["CPU", metadata.get("cpu_model")], ["OCaml", metadata.get("ocaml_version")],
             ["Ablation budget", json.dumps(metadata.get("budget"))],
             ["Match budget", json.dumps(metadata.get("match_budget"))],
             ["Hash MB / Threads", f"{metadata.get('hash_mb')} / {metadata.get('threads')}"],
             ["Perft gate", summary.get("perft_ok")], ["Search gate", summary.get("search_status")],
             ["Stockfish", metadata.get("stockfish", {}).get("uci_name", sf.get("reason"))],
             ["Match timeouts / errors / censored", f"{sf.get('timeout_games')} / {sf.get('error_games')} / {sf.get('censored_games')}"],
             ["Attempted / scheduled games", f"{sf.get('attempted_games')} / {sf.get('scheduled_games')}"]]
    measurements = [[row["id"], row["category"], row["depth_base"], row["depth_cuts"], row["nodes_base"], row["nodes_cuts"],
                     row["delta_nodes"], row["bestmove_base"], row["bestmove_cuts"], row["score_diff"]] for row in ablation_rows]
    intervals = []
    for key in ("win_rate", "non_loss_rate"):
        value = ci.get(key)
        if value:
            intervals.append([key, value["successes"], value["trials"], value["estimate"], value["low"], value["high"]])
    warnings = "".join("<li>" + html.escape(item) + "</li>" for item in summary.get("unverified_or_skipped", []))
    links = "".join('<li><a href="' + html.escape(Path(path).name, quote=True) + '">' + html.escape(Path(path).name) + "</a></li>" for path in summary.get("raw_paths", {}).values())
    gate_evidence = [[stage, key, value] for stage, record in (("Position", summary.get("invariant_checks", {})), ("Search", summary.get("search_checks", {}))) for key, value in record.items()]
    embedded = json.dumps(summary, indent=2, allow_nan=False)
    pair_ci = sf.get("pair_hoeffding_ci_95")
    bootstrap = sf.get("pair_bootstrap_percentiles_95")
    pair_html = "<h2>Pair-level uncertainty</h2>"
    if pair_ci:
        pair_html += table(["Rate", "Complete pairs", "Observed", "Hoeffding lower", "Hoeffding upper"],
                           [[key, pair_ci["n_pairs"], pair_ci[key]["estimate"], pair_ci[key]["low"], pair_ci[key]["high"]]
                            for key in ("win_rate", "non_loss_rate")])
        pair_html += '<p class="note">' + html.escape(pair_ci["assumptions"]) + "</p>"
    else:
        pair_html += "<p>No complete pairs: no pair-level numerical interval.</p>"
    if bootstrap:
        pair_html += table(["Exploratory pair bootstrap", "Lower", "Upper"],
                           [[key, *bootstrap[key]] for key in ("win_rate", "non_loss_rate")])
        pair_html += "<p>" + html.escape(bootstrap["interpretation"]) + "</p>"
    pair_html += "<p>Legal match moves can carry bound-tagged scores. Raw move rows preserve EXACT / LOWER / UPPER and flag bound-tagged iterations as incomplete; that flag does not censor the game.</p>"
    document = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Skua audit — measured run</title><style>
:root{color-scheme:light dark;font:15px/1.5 system-ui,sans-serif}body{max-width:1180px;margin:2rem auto;padding:0 1rem}
h1,h2{line-height:1.2}.note{border-left:4px solid #9876ce;padding:.6rem 1rem;background:#9876ce18}
.scroll{overflow:auto}table{border-collapse:collapse;width:100%;margin:1rem 0}th,td{text-align:left;padding:.45rem .6rem;border-bottom:1px solid #8886}
th{white-space:nowrap}td{overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}a{color:#9876ce}
</style></head><body><h1>Skua audit</h1><p class="note">A measured run under one recorded configuration. No Elo estimate, universal performance claim or proof of pruning correctness.</p>
""" + table(["Field", "Observed / configured"], facts) + "<h2>Invariant and search gates</h2>" + table(["Gate", "Check / scope", "Observed value"], gate_evidence) + "<p>Allocation counters cover the recorded native kernels only; setup, clocks, protocol and reporting are outside that measurement.</p><h2>Cut ablation</h2>" + table(["Status", "Positions", "Mean Δ nodes", "Median Δ nodes", "Best-move changes"], [[ab.get("status"), ab.get("positions"), ab.get("mean_delta_nodes"), ab.get("median_delta_nodes"), ab.get("bestmove_changes")]]) + "<p>Δ nodes = cuts − baseline. Score difference is cuts − baseline in centipawns from the side to move; blank when either score is mate or either search lacks a completed iteration. Depth-0 fallbacks are flagged as incomplete in the raw rows. Fewer nodes alone do not establish better play.</p>" + table(["ID", "Category", "Depth B", "Depth C", "Nodes B", "Nodes C", "Δ nodes", "Move B", "Move C", "Δ cp"], measurements) + "<h2>Stockfish paired-color games</h2>" + table(["Status", "W", "D", "L", "N", "Complete pairs", "Censored games"], [[sf.get("status"), sf.get("W"), sf.get("D"), sf.get("L"), sf.get("N"), sf.get("complete_pairs"), sf.get("censored_games")]]) + "<p>" + html.escape(sf.get("reason", sf.get("population", ""))) + "</p>" + table(["Rate", "Successes", "N", "Observed", "Wilson lower", "Wilson upper"], intervals) + "<p class=\"note\">Wilson intervals are marginal binomial reference intervals. Paired games are dependent; these intervals do not establish independent-game coverage or a global win probability. Only complete color pairs enter the reported rates. Censoring can bias the completed subset.</p><h2>Unverified / skipped / limits</h2><ul>" + warnings + "</ul><h2>Raw files</h2><ul>" + links + "</ul><details><summary>Complete summary.json embedded for standalone review</summary><pre>" + html.escape(embedded) + "</pre></details></body></html>\n"
    heading = "<h2>Unverified / skipped / limits</h2>"
    return document.replace(heading, pair_html + heading, 1)


def export(summary: dict[str, Any], args: argparse.Namespace, rows: list[dict[str, Any]]) -> None:
    summary["raw_paths"] = {name: relative_name(args.output / name) for name in (
        "ablation_nodes.csv", "stockfish_games.csv", "stockfish_games.pgn", "stockfish_moves.csv", "stockfish_options.jsonl",
        "invariants.json", "invariants.stdout.txt", "invariants.stderr.txt",
        "search_checks.json", "search_checks.stdout.txt", "search_checks.stderr.txt", "build_commands.txt") if (args.output / name).is_file()}
    summary["raw_files"] = {name: {"path": name, "sha256": sha256_file(args.output / name),
                                  "size_bytes": (args.output / name).stat().st_size}
                            for name in summary["raw_paths"]}
    content = json.dumps(summary, indent=2, allow_nan=False) + "\n"
    if len(content.encode("utf-8")) > 20_000:
        raise AuditError("summary.json exceeded 20 KB; reduce metadata, never silently truncate measurements")
    (args.output / "summary.json").write_text(content, encoding="utf-8")
    (args.output / "audit_report.html").write_text(render_html(summary, rows), encoding="utf-8")


def arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, default=ROOT / "_build/default/engine/skua.exe")
    parser.add_argument("--invariants", type=Path, default=ROOT / "_build/default/test/test_invariants.exe")
    parser.add_argument("--search-tests", type=Path, default=ROOT / "_build/default/test/test_search.exe")
    parser.add_argument("--output", type=Path, default=ROOT / "bench/out")
    parser.add_argument("--replace-output", action="store_true",
                        help="Explicitly replace this harness's existing output files; default preserves evidence")
    parser.add_argument("--budget", choices=("depth", "nodes", "movetime"), default="depth")
    parser.add_argument("--depth", type=int, default=4)
    parser.add_argument("--nodes", type=int, default=100_000)
    parser.add_argument("--movetime", type=int, default=100)
    parser.add_argument("--match-budget", choices=("depth", "nodes", "movetime"), default="nodes",
                        help="Independent Stockfish-match budget; --budget controls ablation only")
    parser.add_argument("--match-depth", type=int, default=4)
    parser.add_argument("--match-nodes", type=int, default=20_000)
    parser.add_argument("--match-movetime", type=int, default=100)
    parser.add_argument("--run-label", default="audit", help="Stable human-readable identifier for this execution")
    parser.add_argument("--prior-exports-unavailable", action="store_true",
                        help="Record that earlier exported artifacts are unavailable; never reconstruct their measurements")
    parser.add_argument("--recovery-note", default="", help="Optional factual source/artifact recovery context")
    parser.add_argument("--hash-mb", type=int, default=16)
    parser.add_argument("--threads", type=int, choices=(1,), default=1)
    parser.add_argument("--seed", type=int, default=20261225)
    parser.add_argument("--stockfish", help="Use an already installed executable; never downloaded")
    parser.add_argument("--stockfish-sha256", help="Require this exact local opponent binary digest")
    parser.add_argument("--max-plies", type=int, default=400)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--invariant-timeout", type=float, default=600.0)
    args = parser.parse_args(argv)
    if any(value <= 0 for value in (args.depth, args.nodes, args.movetime, args.match_depth, args.match_nodes,
                                    args.match_movetime, args.max_plies, args.timeout, args.invariant_timeout)):
        parser.error("budgets, timeouts and max-plies must be positive")
    if not args.run_label or len(args.run_label) > 80 or any(not (c.isascii() and (c.isalnum() or c in "-_.")) for c in args.run_label):
        parser.error("run-label must contain 1-80 ASCII letters, digits, dot, underscore or hyphen")
    if len(args.recovery_note) > 500:
        parser.error("recovery-note must be at most 500 characters")
    if args.stockfish_sha256 and (len(args.stockfish_sha256) != 64 or any(c not in "0123456789abcdefABCDEF" for c in args.stockfish_sha256)):
        parser.error("stockfish-sha256 must be a 64-digit hexadecimal SHA256 digest")
    if not 1 <= args.hash_mb <= 1024:
        parser.error("hash-mb must be in [1, 1024]")
    args.engine, args.invariants, args.search_tests, args.output = args.engine.resolve(), args.invariants.resolve(), args.search_tests.resolve(), args.output.resolve()
    if args.output == ROOT or not args.output.is_relative_to(ROOT):
        parser.error("output must be a dedicated directory inside this repository")
    return args


def main(argv: list[str] | None = None) -> int:
    args = arguments(argv)
    owned = ("summary.json", "audit_report.html", "ablation_nodes.csv", "stockfish_games.csv",
             "stockfish_moves.csv", "stockfish_games.pgn", "stockfish_options.jsonl", "invariants.json", "invariants.stdout.txt", "invariants.stderr.txt",
             "search_checks.json", "search_checks.stdout.txt", "search_checks.stderr.txt", "build_commands.txt")
    existing = [name for name in owned if (args.output / name).exists() or (args.output / name).is_symlink()]
    if existing and not args.replace_output:
        print("audit refused: output already contains evidence (" + ", ".join(existing) +
              "). Choose a fresh --output directory or explicitly pass --replace-output.", file=sys.stderr)
        return 2
    args.output.mkdir(parents=True, exist_ok=True)
    for name in owned:
        (args.output / name).unlink(missing_ok=True)
    summary: dict[str, Any] = {"schema_version": "skua-audit/2.0", "status": "FAILED",
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "metadata": {}, "perft_ok": None,
        "invariant_status": "NOT_RUN", "search_status": "NOT_RUN", "ablation_summary": {"status": "NOT_RUN"},
        "stockfish_wdl": {"status": "NOT_RUN"}, "wilson_ci_95": None,
        "unverified_or_skipped": ["No formal proof of search, hashing or selective pruning soundness.",
            "A 64-bit Zobrist key can collide; round-trip tests are finite correctness checks, not collision-freedom proof.",
            "No Elo estimate or claim of Stockfish dominance is inferred from this run.",
            "Opening corpus is a fixed synthetic selection of legal opening-line prefixes, not a random population sample.",
            "Single thread only. Hash MB limits the requested TT budget, not whole-process resident memory."]}
    rows = []
    try:
        require_oracle()
        summary["metadata"] = machine_metadata(args)
        compiler_flags = write_build_commands(args.output, args.engine)
        summary["metadata"]["compiler_flags"] = compiler_flags
        if compiler_flags["status"] == "UNVERIFIED":
            summary["unverified_or_skipped"].append("UNVERIFIED: a current native-link build log could not be tied to the engine by log contents and file timestamps; binary digest and build config hashes are recorded.")
        if platform.python_version() != "3.12.14":
            summary["unverified_or_skipped"].append(f"Environment deviation: Python {platform.python_version()} used; original README pin is 3.12.14.")
        fixtures = read_epd(ROOT / "bench/ablation.epd", 20, 50)
        openings = read_epd(ROOT / "bench/openings.epd", 50)
        summary["metadata"]["corpora"] = {"ablation": {"path": "bench/ablation.epd", "positions": len(fixtures), "sha256": sha256_file(ROOT / "bench/ablation.epd")},
            "openings": {"path": "bench/openings.epd", "positions": len(openings), "sha256": sha256_file(ROOT / "bench/openings.epd")}}
        summary["invariant_status"] = "RUNNING"
        invariant_data = run_invariants(args)
        summary["perft_ok"] = True
        summary["invariant_status"] = "CHECKED: perft_ok, roundtrip_ok, zobrist_ok"
        summary["invariant_checks"] = invariant_data
        summary["search_status"] = "RUNNING"
        summary["search_checks"] = run_search_tests(args)
        summary["search_status"] = "CHECKED"
        if not args.engine.is_file():
            raise AuditError("Skua executable missing; build engine/skua.exe first")
        ablation_summary, rows, skua_meta = ablation(args, fixtures)
        summary["ablation_summary"] = ablation_summary
        summary["metadata"]["skua_uci"] = skua_meta
        if ablation_summary["incomplete_searches"]:
            summary["unverified_or_skipped"].append(f"UNVERIFIED search-depth comparisons: {ablation_summary['incomplete_searches']} searches returned a depth-0 fallback without a completed iteration. Their pairs are excluded from score/bestmove comparisons; raw node work is retained.")
        stockfish_path = find_stockfish(args.stockfish)
        wdl, intervals, stockfish_meta = stockfish_match(args, openings, stockfish_path)
        summary["stockfish_wdl"], summary["wilson_ci_95"] = wdl, intervals
        summary["metadata"]["stockfish"] = stockfish_meta
        if wdl["status"] == "SKIPPED":
            summary["unverified_or_skipped"].append("SKIPPED: stockfish not found. No games, W/D/L or confidence intervals were fabricated.")
        if wdl.get("noncomplete_games"):
            summary["unverified_or_skipped"].append("Stockfish match is incomplete; incomplete pairs are excluded and censoring may bias the completed subset.")
        summary["status"] = "PARTIAL" if wdl["status"] == "PARTIAL" else "CHECKED_AND_MEASURED"
    except Exception as error:
        if summary["invariant_status"] == "RUNNING":
            summary["invariant_status"] = "FAILED"
        if summary["search_status"] == "RUNNING":
            summary["search_status"] = "FAILED"
        if summary["ablation_summary"]["status"] == "NOT_RUN" and (args.output / "ablation_nodes.csv").is_file():
            with (args.output / "ablation_nodes.csv").open(newline="") as source:
                completed = sum(1 for _ in csv.DictReader(source))
            summary["ablation_summary"] = {"status": "FAILED", "completed_positions": completed}
        summary["error"] = safe_error(error)
        summary["unverified_or_skipped"].append("FAILED: " + safe_error(error))
        print("audit FAILED: " + safe_error(error), file=sys.stderr, flush=True)
    export(summary, args, rows)
    print(f"audit {summary['status']}: {relative_name(args.output / 'summary.json')}", flush=True)
    return 0 if summary["status"] == "CHECKED_AND_MEASURED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
