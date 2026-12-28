#!/usr/bin/env python3
"""Verify a self-contained Skua v2 report without executing either engine.

Schema evaluation uses only the explicitly supported subset in the adjacent
schema, rejecting unknown keywords/references. This is not a general JSON Schema
implementation. Raw legality uses the already pinned chess==1.11.2 oracle.
Checksums establish file identity, not execution, authorship or playing strength.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import random
import re
import statistics
import sys
from draw_rules import CURRENT, LEGACY, adjudicate, resolve

SCHEMA = Path(__file__).with_name("summary.schema.json")
KEYWORDS = {"$schema", "$id", "$defs", "$ref", "title", "description", "type",
            "const", "enum", "required", "properties", "additionalProperties",
            "items", "minItems", "maxItems", "minimum", "maximum", "minLength",
            "maxLength", "pattern", "allOf", "anyOf", "if", "then", "else"}


class VerificationError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise VerificationError(message)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def load_json(text):
    def bad_constant(value):
        raise VerificationError("non-finite JSON constant: " + value)
    return json.loads(text, object_pairs_hook=_pairs, parse_constant=bad_constant)


def _numeric(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _equal(left, right):
    if _numeric(left) and _numeric(right):
        return left == right
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(_equal(left[key], right[key]) for key in left)
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(_equal(a, b) for a, b in zip(left, right))
    return type(left) is type(right) and left == right


def _type(value, name):
    return {"null": lambda: value is None, "boolean": lambda: isinstance(value, bool),
            "string": lambda: isinstance(value, str), "array": lambda: isinstance(value, list),
            "object": lambda: isinstance(value, dict), "number": lambda: _numeric(value),
            "integer": lambda: _numeric(value) and int(value) == value}[name]()


def check_schema_document(schema, root=None):
    root = schema if root is None else root
    if isinstance(schema, bool):
        return
    require(isinstance(schema, dict), "schema node must be an object or boolean")
    require(not (set(schema) - KEYWORDS), "unsupported schema keyword: " + ", ".join(sorted(set(schema) - KEYWORDS)))
    if "$ref" in schema:
        ref = schema["$ref"]
        require(isinstance(ref, str) and ref.startswith("#/$defs/") and ref.count("/") == 2,
                "only local $defs references are supported")
        require(ref[8:] in root.get("$defs", {}), "unresolved schema reference")
    if "type" in schema:
        kinds = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        require(all(k in {"null", "boolean", "string", "array", "object", "integer", "number"} for k in kinds), "unknown schema type")
    for name in ("$defs", "properties"):
        for item in schema.get(name, {}).values():
            check_schema_document(item, root)
    for name in ("items", "additionalProperties", "if", "then", "else"):
        if name in schema:
            check_schema_document(schema[name], root)
    for name in ("allOf", "anyOf"):
        for item in schema.get(name, []):
            check_schema_document(item, root)


def schema_errors(value, schema, root, path="$", depth=0):
    require(depth < 100, "schema recursion limit exceeded")
    if isinstance(schema, bool):
        return [] if schema else [path + ": forbidden value/property"]
    errors = []
    if "$ref" in schema:
        errors += schema_errors(value, root["$defs"][schema["$ref"][8:]], root, path, depth + 1)
    if "type" in schema:
        kinds = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_type(value, kind) for kind in kinds):
            errors.append(path + ": wrong type")
    if "const" in schema and not _equal(value, schema["const"]):
        errors.append(path + ": wrong constant")
    if "enum" in schema and not any(_equal(value, candidate) for candidate in schema["enum"]):
        errors.append(path + ": value outside enum")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(path + ": missing " + key)
        properties = schema.get("properties", {})
        for key, item in value.items():
            rule = properties.get(key, schema.get("additionalProperties", True))
            errors += schema_errors(item, rule, root, path + "." + key, depth + 1)
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", math.inf):
            errors.append(path + ": array size outside limits")
        for index, item in enumerate(value):
            errors += schema_errors(item, schema.get("items", True), root, f"{path}[{index}]", depth + 1)
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", math.inf):
            errors.append(path + ": string size outside limits")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            errors.append(path + ": pattern mismatch")
    if _numeric(value) and (value < schema.get("minimum", -math.inf) or value > schema.get("maximum", math.inf)):
        errors.append(path + ": number outside limits")
    for branch in schema.get("allOf", []):
        errors += schema_errors(value, branch, root, path, depth + 1)
    if "anyOf" in schema and not any(not schema_errors(value, branch, root, path, depth + 1) for branch in schema["anyOf"]):
        errors.append(path + ": no anyOf branch matched")
    if "if" in schema:
        branch = "else" if schema_errors(value, schema["if"], root, path, depth + 1) else "then"
        if branch in schema:
            errors += schema_errors(value, schema[branch], root, path, depth + 1)
    return errors


def validate_schema(data, schema_path=SCHEMA):
    schema = load_json(Path(schema_path).read_text(encoding="utf-8"))
    check_schema_document(schema)
    errors = schema_errors(data, schema, schema)
    require(not errors, "schema: " + "; ".join(errors[:20]))


def verify_files(summary, directory):
    directory = Path(directory).resolve()
    files, seen = {}, set()
    for name, record in summary["raw_files"].items():
        require(name == Path(name).name and name not in {"", ".", ".."}, "invalid raw-file key")
        raw = record["path"]
        relative = PurePosixPath(raw)
        require(not relative.is_absolute() and ".." not in relative.parts and "\\" not in raw
                and "\0" not in raw and raw not in {"", "."}, "unsafe raw-file path: " + name)
        path = (directory / raw).resolve()
        require(path.is_relative_to(directory), "raw-file path escapes report directory: " + name)
        require(path not in seen and path.is_file(), "missing or duplicate raw file: " + name)
        seen.add(path)
        require(path.stat().st_size == record["size_bytes"], "raw-file byte count mismatch: " + name)
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        require(digest == record["sha256"], "raw-file checksum mismatch: " + name)
        files[name] = path
    return files


def csv_rows(path, required):
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        header = reader.fieldnames or []
        require(len(header) == len(set(header)) and set(required) <= set(header), path.name + ": missing/duplicate CSV columns")
        rows = list(reader)
    require(all(None not in row and None not in row.values() for row in rows), path.name + ": malformed CSV row")
    return rows


def integer(value, label, minimum=None, nullable=False):
    if nullable and value == "":
        return None
    require(isinstance(value, str) and re.fullmatch(r"-?\d+", value) is not None, label + ": invalid integer")
    result = int(value)
    require(minimum is None or result >= minimum, label + ": integer below minimum")
    return result


def boolean(value, label):
    require(value in {"True", "False", "true", "false"}, label + ": invalid boolean")
    return value.lower() == "true"


def same(actual, expected, label):
    if _numeric(actual) and _numeric(expected):
        require(math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-10), label + ": numeric mismatch")
    else:
        require(_equal(actual, expected), label + ": mismatch")


def oracle():
    try:
        import chess
        import chess.pgn
    except ImportError as error:
        raise VerificationError("Use the existing pinned oracle: chess==1.11.2") from error
    require(chess.__version__ == "1.11.2", "oracle version must be chess==1.11.2")
    return chess


def verify_ablation(summary, files):
    chess = oracle()
    ab = summary["ablation_summary"]
    if ab["status"] != "MEASURED":
        return 0
    rows = csv_rows(files["ablation_nodes.csv"], ["id", "fen", "nodes_base", "nodes_cuts", "delta_nodes",
        "bestmove_base", "bestmove_cuts", "depth_base", "depth_cuts", "completed_base", "completed_cuts",
        "score_cp_base", "score_cp_cuts", "score_mate_base", "score_mate_cuts", "score_diff",
        "same_completed_depth", "budget_kind", "budget_value"])
    require(len(rows) >= 1, "measured ablation is empty")
    ids, fens = set(), set()
    deltas, base_nodes, cut_nodes = [], [], []
    counts = dict(bestmove_comparison_pairs=0, bestmove_changes=0, cp_score_changes=0,
                  mate_score_pairs=0, completed_depth_mismatches=0, incomplete_searches=0,
                  pairs_with_incomplete_search=0)
    for row in rows:
        ident = row["id"]
        require(ident and ident not in ids and row["fen"] not in fens, "duplicate ablation id/FEN")
        ids.add(ident); fens.add(row["fen"])
        board = chess.Board(row["fen"])
        require(board.is_valid(), ident + ": invalid FEN")
        nb = integer(row["nodes_base"], ident, 0); nc = integer(row["nodes_cuts"], ident, 0)
        delta = integer(row["delta_nodes"], ident)
        same(delta, nc - nb, ident + " delta_nodes")
        base_nodes.append(nb); cut_nodes.append(nc); deltas.append(delta)
        db = integer(row["depth_base"], ident, 0); dc = integer(row["depth_cuts"], ident, 0)
        cb = boolean(row["completed_base"], ident); cc = boolean(row["completed_cuts"], ident)
        same(cb, db > 0, ident + " completed_base"); same(cc, dc > 0, ident + " completed_cuts")
        same(boolean(row["same_completed_depth"], ident), cb and cc and db == dc, ident + " same depth")
        for side in ("base", "cuts"):
            require(chess.Move.from_uci(row["bestmove_" + side]) in board.legal_moves, ident + ": illegal best move")
        cpb = integer(row["score_cp_base"], ident, nullable=True); cpc = integer(row["score_cp_cuts"], ident, nullable=True)
        mb = integer(row["score_mate_base"], ident, nullable=True); mc = integer(row["score_mate_cuts"], ident, nullable=True)
        require((cpb is None) != (mb is None) and (cpc is None) != (mc is None), ident + ": ambiguous score kind")
        score_delta = integer(row["score_diff"], ident, nullable=True)
        expected = cpc - cpb if cb and cc and cpb is not None and cpc is not None else None
        same(score_delta, expected, ident + " score_diff")
        kind = row["budget_kind"]; value = integer(row["budget_value"], ident, 1)
        same(kind, ab["budget"]["kind"], ident + " budget kind"); same(value, ab["budget"]["value"], ident + " budget")
        if kind == "depth":
            require(db == dc == value, ident + ": incomplete requested depth")
        if kind == "nodes":
            require(max(nb, nc) <= value, ident + ": Skua node limit exceeded")
        counts["bestmove_comparison_pairs"] += cb and cc
        counts["bestmove_changes"] += cb and cc and row["bestmove_base"] != row["bestmove_cuts"]
        counts["cp_score_changes"] += score_delta not in (0, None)
        counts["mate_score_pairs"] += mb is not None or mc is not None
        counts["completed_depth_mismatches"] += cb and cc and db != dc
        counts["incomplete_searches"] += int(not cb) + int(not cc)
        counts["pairs_with_incomplete_search"] += not (cb and cc)
    expected = {**counts, "positions": len(rows), "total_nodes_base": sum(base_nodes),
                "total_nodes_cuts": sum(cut_nodes), "mean_delta_nodes": statistics.mean(deltas),
                "median_delta_nodes": statistics.median(deltas)}
    for name, value in expected.items():
        same(ab.get(name), value, "ablation_summary." + name)
    return len(rows)


def wilson(successes, n):
    if n == 0:
        return None
    z = 1.959963984540054
    center = (successes + z * z / 2) / (n + z * z)
    radius = z * math.sqrt(successes * (n - successes) / n + z * z / 4) / (n + z * z)
    return {"successes": successes, "trials": n, "estimate": successes / n,
            "low": max(0., center - radius), "high": min(1., center + radius)}


def verify_intervals(summary, complete):
    sf = summary["stockfish_wdl"]
    n = 2 * len(complete)
    successes = [(sum(row["skua_result"] == "W" for row in pair),
                  sum(row["skua_result"] in {"W", "D"} for row in pair)) for pair in complete]
    total_wins = sum(x[0] for x in successes); total_nonloss = sum(x[1] for x in successes)
    for rate, total in (("win_rate", total_wins), ("non_loss_rate", total_nonloss)):
        expected = wilson(total, n)
        actual = summary["wilson_ci_95"][rate]
        if expected is None:
            same(actual, None, "Wilson " + rate)
        else:
            for key, value in expected.items():
                same(actual.get(key), value, "Wilson " + rate + "." + key)
    bound = sf["pair_hoeffding_ci_95"]
    if not complete:
        same(bound, None, "pair Hoeffding interval")
    else:
        width = math.sqrt(math.log(40) / (2 * len(complete)))
        same(bound["n_pairs"], len(complete), "Hoeffding pair count")
        same(bound["half_width"], width, "Hoeffding half width")
        for rate, total in (("win_rate", total_wins), ("non_loss_rate", total_nonloss)):
            for key, value in {"estimate": total / n, "low": max(0., total / n - width),
                               "high": min(1., total / n + width)}.items():
                same(bound[rate][key], value, "Hoeffding " + rate + "." + key)
    bootstrap = sf["pair_bootstrap_percentiles_95"]
    if len(complete) < 2:
        same(bootstrap, None, "pair bootstrap")
    else:
        require(isinstance(bootstrap, dict), "missing pair bootstrap")
        same(bootstrap["seed"], summary["metadata"]["seed"], "bootstrap seed")
        resamples = bootstrap["resamples"]
        require(type(resamples) is int and 1 <= resamples <= 100_000, "invalid bootstrap resamples")
        rng = random.Random(bootstrap["seed"])
        samples = [[], []]
        for _ in range(resamples):
            picked = [successes[rng.randrange(len(complete))] for _ in complete]
            for index in (0, 1):
                samples[index].append(sum(x[index] for x in picked) / n)
        for rate, sample in zip(("win_rate", "non_loss_rate"), samples):
            sample.sort()
            for index, probability in enumerate((.025, .975)):
                position = (len(sample) - 1) * probability
                low = math.floor(position); high = math.ceil(position)
                value = sample[low] + (sample[high] - sample[low]) * (position - low)
                same(bootstrap[rate][index], value, "bootstrap " + rate)


def verify_games(summary, files, *, allow_legacy_draw_rule=False):
    sf = summary["stockfish_wdl"]
    if sf["status"] == "NOT_RUN":
        return {"games": 0, "plies": 0}
    games = csv_rows(files["stockfish_games.csv"], ["game_id", "pair_id", "opening_id", "fen",
        "skua_color", "status", "result", "skua_result", "termination", "played_plies",
        "skua_nodes", "stockfish_nodes", "budget_kind", "budget_value", "hash_mb", "threads", "error"])
    moves = csv_rows(files["stockfish_moves.csv"], ["game_id", "played_ply", "engine", "color", "move", "nodes", "depth", "score_cp", "score_mate", "score_bound", "completed_iteration"])
    if sf["status"] == "SKIPPED":
        require(not games and not moves and not files["stockfish_games.pgn"].read_text().strip(), "SKIPPED contains fabricated game records")
        require(not files["stockfish_options.jsonl"].read_text().strip(), "SKIPPED contains option records")
        require(summary["metadata"].get("stockfish", {}).get("status") == "SKIPPED", "inconsistent opponent SKIPPED metadata")
        return {"games": 0, "plies": 0}
    try:
        policy = resolve(summary["metadata"].get("draw_rule_version"),
                         allow_legacy=allow_legacy_draw_rule)
    except ValueError as error:
        raise VerificationError(str(error)) from error
    chess = oracle()
    identities = [row["game_id"] for row in games]
    require(len(identities) == len(set(identities)), "duplicate game id")
    by_id, groups, ply_rows = {}, {}, {}
    for row in games:
        by_id[row["game_id"]] = row
        groups.setdefault(row["pair_id"], []).append(row)
        require(row["status"] in {"COMPLETE", "CENSORED", "TIMEOUT", "ERROR"}, "unknown game status")
        require(row["skua_color"] in {"white", "black"}, "invalid Skua color")
        require(row["termination"], "missing game termination")
        for field in ("hash_mb", "threads"):
            same(integer(row[field], field, 1), summary["metadata"][field], "game " + field)
        declared = sf["budget"]
        same(row["budget_kind"], declared["kind"], "game budget kind")
        same(integer(row["budget_value"], "game budget", 1), declared["value"], "game budget value")
        if row["status"] != "COMPLETE":
            require(row["result"] == "*" and row["skua_result"] == "", "unfinished game assigned W/D/L")
        if row["status"] in {"TIMEOUT", "ERROR"}:
            require(row["error"], "missing timeout/error description")
        played = integer(row["played_plies"], "played_plies", 0)
        require(played <= sf["max_additional_plies"], "game exceeded declared ply cap")
        if row["status"] == "CENSORED":
            same(played, sf["max_additional_plies"], "censored game ply cap")
    for pair in groups.values():
        require(len(pair) <= 2 and len({r["skua_color"] for r in pair}) == len(pair), "duplicate paired color")
        require(len({r["fen"] for r in pair}) == 1 and len({r["opening_id"] for r in pair}) == 1, "paired opening mismatch")
    for row in moves:
        require(row["game_id"] in by_id, "move references unknown game")
        ply_rows.setdefault(row["game_id"], []).append(row)
    pgn_count, plies, seen = 0, 0, set()
    with files["stockfish_games.pgn"].open(encoding="utf-8") as stream:
        while (game := chess.pgn.read_game(stream)) is not None:
            require(not game.errors, "PGN contains illegal/unparseable moves")
            ident = game.headers.get("Round")
            require(ident in by_id and ident not in seen, "PGN game id missing, duplicate or unmatched")
            seen.add(ident); pgn_count += 1
            row = by_id[ident]
            same(game.headers.get("PairId"), row["pair_id"], "PGN PairId")
            same(game.headers.get("OpeningId"), row["opening_id"], "PGN OpeningId")
            same(game.headers.get("Result"), row["result"], "PGN Result")
            same(game.headers.get("Termination"), row["termination"], "PGN Termination")
            if policy == CURRENT:
                same(game.headers.get("DrawRule"), CURRENT, "PGN draw rule")
            board = game.board()
            same(board.fen(en_passant="fen"), chess.Board(row["fen"]).fen(en_passant="fen"), "PGN starting FEN")
            trace = ply_rows.get(ident, [])
            sequence = list(game.mainline_moves())
            same(len(sequence), integer(row["played_plies"], "played_plies", 0), "PGN move count")
            same(len(trace), len(sequence), "per-ply CSV count")
            totals = {"skua": 0, "stockfish": 0}
            for index, (move, measured) in enumerate(zip(sequence, trace), 1):
                require(adjudicate(board, policy) is None, "move after terminal position")
                require(move in board.legal_moves, "illegal PGN move")
                same(integer(measured["played_ply"], "played_ply", 1), index, "per-ply index")
                same(measured["move"], move.uci(), "PGN/per-ply move")
                color = "white" if board.turn else "black"
                expected_engine = "skua" if color == row["skua_color"] else "stockfish"
                same(measured["color"], color, "per-ply color")
                same(measured["engine"], expected_engine, "per-ply engine")
                nodes = integer(measured["nodes"], "nodes", 0)
                totals[expected_engine] += nodes
                depth = integer(measured["depth"], "depth", 0)
                bound = measured["score_bound"]
                require(bound in {"EXACT", "LOWER", "UPPER"}, "invalid per-ply score bound")
                cp = integer(measured["score_cp"], "score_cp", nullable=True)
                mate = integer(measured["score_mate"], "score_mate", nullable=True)
                require((cp is None) != (mate is None), "ambiguous per-ply score kind")
                same(boolean(measured["completed_iteration"], "completed_iteration"), depth > 0 and bound == "EXACT", "per-ply completion")
                if expected_engine == "skua" and declared["kind"] == "nodes":
                    require(nodes <= declared["value"], "Skua per-move node budget exceeded")
                board.push(move); plies += 1
            for engine in totals:
                same(integer(row[engine + "_nodes"], "node total", 0), totals[engine], "game " + engine + " nodes")
            if row["status"] == "COMPLETE":
                outcome = adjudicate(board, policy)
                require(outcome is not None, "COMPLETE PGN is not terminal under the recorded draw rule")
                same(row["result"], outcome.result(), "PGN outcome")
                same(row["termination"], outcome.termination.name, "PGN termination rule")
                result = "D" if outcome.winner is None else "W" if outcome.winner == (row["skua_color"] == "white") else "L"
                same(row["skua_result"], result, "Skua W/D/L from PGN")
            if row["status"] == "CENSORED":
                require(adjudicate(board, policy) is None, "terminal game mislabeled CENSORED")
    same(pgn_count, len(games), "PGN/CSV games")
    complete = [pair for pair in groups.values() if len(pair) == 2 and all(r["status"] == "COMPLETE" for r in pair)]
    counted = [row for pair in complete for row in pair]
    counts = {letter: sum(r["skua_result"] == letter for r in counted) for letter in "WDL"}
    expected = {**counts, "N": len(counted), "attempted_games": len(games), "complete_pairs": len(complete),
        "excluded_pairs": len(groups) - len(complete), "completed_games_before_pair_filter": sum(r["status"] == "COMPLETE" for r in games),
        "censored_games": sum(r["status"] == "CENSORED" for r in games), "timeout_games": sum(r["status"] == "TIMEOUT" for r in games),
        "error_games": sum(r["status"] == "ERROR" for r in games), "noncomplete_games": sum(r["status"] != "COMPLETE" for r in games)}
    for key, value in expected.items():
        same(sf.get(key), value, "stockfish_wdl." + key)
    same(sf["scheduled_games"], 2 * sf["planned_pairs"], "scheduled paired games")
    require(len(games) <= sf["scheduled_games"], "too many attempted games")
    if sf["status"] == "MEASURED":
        require(len(games) == sf["scheduled_games"] and not expected["noncomplete_games"], "MEASURED match is incomplete")
    same(sf["budget"], summary["metadata"]["match_budget"], "match metadata budget")
    verify_options(summary, files, by_id)
    verify_intervals(summary, complete)
    return {"games": pgn_count, "plies": plies, "complete_pairs": len(complete),
            "draw_rule_version": policy,
            "draw_rule_label": "old draw rule" if policy == LEGACY else "actual draw rule"}


def verify_options(summary, files, games):
    """Check retained settings against the client cache and sent UCI commands.

    The cache is client-side evidence, not an engine configuration readback.
    Advertised defaults do not require a redundant setoption command.
    """
    metadata = summary["metadata"]["stockfish"]
    require(metadata.get("status") == "FOUND", "played games lack FOUND opponent metadata")
    for field in ("advertised_uci_options", "advertised_defaults", "applied_options", "protocol_cached_options"):
        require(field in metadata, "missing opponent option evidence: " + field)
    advertised = metadata["advertised_uci_options"]
    require(isinstance(advertised, list) and advertised, "missing advertised UCI options")
    names = [item["name"] for item in advertised]
    require(len(names) == len(set(names)), "duplicate advertised UCI option")
    defaults = {item["name"]: item["default"] for item in advertised if item["type"] != "button"}
    same(defaults, metadata["advertised_defaults"], "advertised defaults")
    expected = {"stockfish": metadata["applied_options"], "skua": summary["stockfish_wdl"]["skua_options"]}
    for options in expected.values():
        for key, field in (("Hash", "hash_mb"), ("Threads", "threads")):
            same(options[key], summary["metadata"][field], "requested " + key)
    records = [load_json(line) for line in files["stockfish_options.jsonl"].read_text().splitlines() if line.strip()]
    ids = [row["game_id"] for row in records]
    require(len(ids) == len(set(ids)) and set(ids) == set(games), "per-game option records mismatch")
    for record in records:
        game = games[record["game_id"]]
        same(record["opening_id"], game["opening_id"], "option opening id")
        same(record["status"], game["status"], "option game status")
        requested = record["requested_options"]
        require(isinstance(requested, dict) and set(requested) <= set(expected), "invalid requested engine options")
        if game["status"] in {"COMPLETE", "CENSORED"}:
            same(set(requested), set(expected), "missing game options")
        for engine, options in requested.items():
            same(options, expected[engine], "per-game requested options")
            cache = record["protocol_cached_options"][engine]
            for key, value in options.items():
                same(cache.get(key), value, "protocol cache " + key)
        for engine in expected:
            commands = record["sent_setoption_commands"][engine]
            require(isinstance(commands, list) and all(isinstance(line, str) and line.startswith("setoption name ") and "\n" not in line and "\r" not in line for line in commands), "invalid setoption evidence")


def verify(summary_path, schema_path=SCHEMA, *, allow_legacy_draw_rule=False):
    summary_path = Path(summary_path)
    require(summary_path.stat().st_size <= 20_000, "summary.json exceeds 20,000 bytes")
    summary = load_json(summary_path.read_text(encoding="utf-8"))
    validate_schema(summary, schema_path)
    files = verify_files(summary, summary_path.parent)
    if summary["status"] == "FAILED":
        return {"artifact_valid": True, "schema_version": summary["schema_version"], "run_status": "FAILED",
                "raw_files_checked": len(files), "semantic_verification": "NOT_RUN: failed exports may contain incomplete raw records",
                "scope": "Failure schema and raw-file identity only; no successful run or completed-game statistics asserted."}
    if summary["status"] != "FAILED":
        required = {"ablation_nodes.csv", "stockfish_games.csv", "stockfish_games.pgn", "stockfish_moves.csv", "stockfish_options.jsonl", "invariants.json", "search_checks.json"}
        require(required <= files.keys(), "missing required raw artifact")
        for filename, field in (("invariants.json", "invariant_checks"), ("search_checks.json", "search_checks")):
            require(_equal(load_json(files[filename].read_text()), summary[field]), "raw gate/summary mismatch: " + filename)
            require(summary[field].get("formal_proof") is False, "finite checks cannot claim formal proof")
        same(summary["ablation_summary"]["budget"], summary["metadata"]["budget"], "ablation metadata budget")
        expected_status = "PARTIAL" if summary["stockfish_wdl"]["status"] == "PARTIAL" else "CHECKED_AND_MEASURED"
        same(summary["status"], expected_status, "overall status")
    positions = verify_ablation(summary, files) if "ablation_nodes.csv" in files else 0
    games = verify_games(summary, files, allow_legacy_draw_rule=allow_legacy_draw_rule) if "stockfish_games.csv" in files else {"games": 0, "plies": 0}
    return {"artifact_valid": True, "schema_version": summary["schema_version"], "run_status": summary["status"],
            "raw_files_checked": len(files), "ablation_positions_checked": positions, **games,
            "scope": "Schema, raw bytes, finite arithmetic and legal-game consistency; not execution attestation or a proof of engine correctness."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--schema", type=Path, default=SCHEMA)
    parser.add_argument("--allow-legacy-draw-rule", action="store_true",
                        help="replay old draw rule archives explicitly; never label them new measurements")
    args = parser.parse_args(argv)
    try:
        result = verify(args.summary, args.schema, allow_legacy_draw_rule=args.allow_legacy_draw_rule)
    except (VerificationError, OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"artifact_valid": False, "error": str(error)}))
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
