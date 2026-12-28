"""Reserve a disjoint test set before any candidate sees an opening."""

import argparse, fcntl, json, os
from pathlib import Path
from day import load_pool, run, atomic, Control, prepare, read, digest, status
from backfill import key
from draw_rules import CURRENT, opening_board, adjudicate
from pool_io import load_pools


def reserve(path, rows, identity, count=450):
    # Store reservations outside transient worker folders. Even an abandoned
    # experiment cannot donate exposed positions to another strength test.
    state = json.loads(path.read_text()) if path.exists() else {}
    name = identity["run"]
    if name in state:
        item = state[name]
        if item["identity"] != identity:
            raise ValueError("changed challenger or baseline")
        if len(item["rows"]) != count:
            raise ValueError("changed reservation size")
        return item["rows"]
    used = {r["id"] for entry in state.values() for r in entry["rows"]}
    starts = {key(opening_board(r)[0]) for entry in state.values() for r in entry["rows"]}
    fresh = []
    for row in rows:
        board, _, _ = opening_board(row)
        position = key(board)
        if row["id"] in used or position in starts:
            continue
        if not board.is_valid() or adjudicate(board) is not None:
            raise ValueError("invalid or terminal judging opening")
        fresh.append(row)
        used.add(row["id"])
        starts.add(position)
        if len(fresh) == count:
            break
    if len(fresh) != count:
        raise ValueError("insufficient unseen openings")
    state[name] = dict(identity=identity, rows=fresh)
    atomic(path, json.dumps(state, sort_keys=True).encode())
    return fresh


def retire(path, rows, run_name):
    training = json.loads(path.read_text()) if path.exists() else {}
    training[run_name] = [dict(r, split="train") for r in rows]
    atomic(path, json.dumps(training, sort_keys=True).encode())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("name")
    parser.add_argument("--jobs", type=int, choices=range(1, 6), default=5)
    parser.add_argument("--pool", type=Path, action="append",
                        help="repeat to add checksum-pinned judging pools")
    args = parser.parse_args()
    if Path(args.name).name != args.name or args.name in ("", ".", ".."):
        raise ValueError("invalid name")
    prepare()
    if read()["ac"] is not True:
        raise SystemExit("mains required")
    os.nice(10)
    base = Path("night/judging")
    base.mkdir(exist_ok=True, parents=True)
    lock = (base / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    identity = dict(
        run=args.name,
        mode="judge",
        depth=None,
        engine_sha256=digest(args.candidate.read_bytes()),
        opponent_sha256=digest(args.baseline.read_bytes()),
        draw_rule=CURRENT,
    )
    if identity["engine_sha256"] == identity["opponent_sha256"]:
        raise ValueError("same build")
    pool, pins = load_pools(args.pool or [Path(__file__).parent / "pool/positions.tsv"])
    identity["pools"] = pins
    identity["max_pairs"] = 400
    rows = reserve(base / "reserved.json", pool, identity, count=400)
    settings = dict(identity, engine=str(args.candidate), opponent=str(args.baseline))
    result = run(base / args.name, rows, settings, Control(args.jobs), args.jobs)
    retire(base / "training.json", rows, args.name)
    print(result, flush=True)
    status(f"{args.name} · {result['state']} · {result['pairs']} pairs", "judge", 100)


if __name__ == "__main__":
    main()
