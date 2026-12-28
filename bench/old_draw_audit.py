"""Catalogue old-rule archives without changing moves, results or raw bytes."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import chess
from draw_rules import CURRENT, LEGACY, adjudicate


def catalogue(root):
    runs = []
    for path in sorted(root.rglob("games.jsonl*")):
        if path.name not in ("games.jsonl", "games.jsonl.gz"):
            continue
        data = path.read_bytes()
        text = gzip.decompress(data).decode() if path.suffix == ".gz" else data.decode()
        games = [json.loads(line) for line in text.splitlines() if line.strip()]
        if not games or any(g.get("draw_rule", LEGACY) != LEGACY for g in games):
            continue
        prospective = []
        current_terminals = Counter()
        old_terminations = Counter()
        for game in games:
            board = chess.Board(game["fen"])
            for move in game["moves"]:
                board.push_uci(move)
            old = adjudicate(board, LEGACY)
            if old is None or old.result() != game["result"] or old.termination.name != game["termination"]:
                raise ValueError(f"historical terminal mismatch: {path.name} pair {game['pair']}")
            new = adjudicate(board)
            old_terminations[old.termination.name] += 1
            current_terminals[new.termination.name if new else "NOT_TERMINAL"] += 1
            if old.winner is None and new is None:
                prospective.append(dict(pair=game["pair"], half=game["half"],
                                        opening=game["opening"], reason=old.termination.name))
        scores = [g["score"] for g in games]
        runs.append(dict(path=path.relative_to(root).as_posix(), sha256=hashlib.sha256(data).hexdigest(),
                         draw_rule=LEGACY, label="old draw rule", games=len(games),
                         raw_wdl=[scores.count(x) for x in (1, .5, 0)],
                         old_terminations=dict(old_terminations),
                         current_terminal_counts=dict(current_terminals),
                         prospective_only_draws=prospective,
                         usable_for_new_rule_strength=False))
    return dict(schema="skua.old-draw-audit.v1", draw_rule=LEGACY, replacement=CURRENT,
                history_scope="Replay from each recorded opening FEN, as the historical runner did.",
                runs=runs, games=sum(r["games"] for r in runs),
                prospective_only_draws=sum(len(r["prospective_only_draws"]) for r in runs),
                new_rule_wdl=None,
                limitation="No continuations were played. This is not a new-rule score or a prediction of outcomes.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("night"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("refusing to overwrite an existing catalogue")
    result = catalogue(args.root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in ("games", "prospective_only_draws", "new_rule_wdl")}))


if __name__ == "__main__":
    main()
