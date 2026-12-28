"""Run guarded, checkpointed pairs, adjudicating only in opening order."""

import argparse, csv, fcntl, gzip, json, os, signal, subprocess, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from day_game import check_depth, play_pair
from backfill import digest
from pairs import pair_rows, save, sequential
from mac_guard import Control, prepare, read, status
from draw_rules import CURRENT, resolve, validate_game

POOL = Path(__file__).parent / "pool" / "positions.tsv"


def atomic(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def commit_pair(path, games):
    if len(games) != 2:
        raise ValueError("incomplete")
    pair_rows(games)
    atomic(path, gzip.compress(json.dumps(games).encode(), mtime=0))


def ledger(out, rows, settings):
    """Ignore out-of-order workers until earlier openings have resolved."""
    games = []
    scores = []
    judge = settings["mode"] == "judge"
    for i, row in enumerate(rows, 1):
        p = out / f"{i:05}.json.gz"
        if not p.exists():
            break
        pair = json.loads(gzip.decompress(p.read_bytes()))
        for g in pair:
            # A missing run manifest must not turn legacy games into resumable
            # checkpoints. Historical replay belongs to the explicit verifier.
            resolve(g.get("draw_rule"))
            if (g["pair"], g["opening"], g["fen"]) != (
                i,
                row["id"],
                row["fen"],
            ) or digest(g["pgn"].encode()) != g["pgn_sha256"]:
                raise ValueError("changed checkpoint")
            for k in ("run", "engine_sha256", "opponent_sha256"):
                if g[k] != settings[k]:
                    raise ValueError("changed engine or run")
            validate_game(g, row)
        games.extend(pair)
    accepted, _ = pair_rows(games)
    scores = [r["score"] / 2 for r in accepted]
    fixed = settings.get("fixed_pairs")
    if fixed is not None:
        if type(fixed) is not int or fixed <= 0 or len(rows) < fixed:
            raise ValueError("invalid fixed pair count")
        count = fixed
        done = len(scores) >= count
    elif judge:
        verdict, count, *_ = sequential(scores)
        done = verdict != "CONTINUE"
    else:
        count = 25
        done = len(scores) >= count
    if done:
        # Parallel workers can finish beyond the first deciding pair.
        end = accepted[count - 1]["pair"]
        return games[: 2 * end], scores[:count], True
    return games, scores, False


def finalize(out, games, judge):
    text = "".join(g.pop("pgn") for g in games)
    atomic(out / "games.pgn.gz", gzip.compress(text.encode(), mtime=0))
    return save(out, games, judge)


def run(out, rows, settings, control, cap):
    settings = dict(settings, draw_rule=resolve(settings.get("draw_rule", CURRENT)))
    out.mkdir(parents=True, exist_ok=True)
    manifest = out / "config.json"
    identity = {k: v for k, v in settings.items() if k not in ("engine", "opponent")}
    identity["openings_sha256"] = digest(json.dumps(rows, sort_keys=True).encode())
    if manifest.exists() and json.loads(manifest.read_text()) != identity:
        raise ValueError("incompatible resume")
    atomic(manifest, json.dumps(identity, indent=2).encode())
    workers = {}
    awake = None
    tick = 0
    games, scores, done = ledger(out, rows, settings)
    running = True

    def halt(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, halt)
    signal.signal(signal.SIGINT, halt)
    with ThreadPoolExecutor(max_workers=5) as pool:
        try:
            while not done:
                if not running:
                    raise SystemExit("stopped")
                now = time.monotonic()
                if now >= tick:
                    x = read()
                    state, jobs = control.update(x, now)
                    jobs = min(jobs, cap)
                    x.update(
                        state=state,
                        jobs=jobs,
                        missing=[k for k, v in x.items() if v is None],
                    )
                    if x["missing"]:
                        print("Unavailable:", x["missing"], flush=True)
                    with (out / "guard.jsonl").open("a") as f:
                        print(json.dumps(x), file=f)
                    if jobs and awake is None:
                        awake = subprocess.Popen(
                            ["caffeinate", "-is", "-w", str(os.getpid())]
                        )
                    if not jobs and awake is not None:
                        awake.terminate()
                        awake.wait()
                        awake = None
                    for i in sorted(workers)[jobs:]:
                        workers[i][1].set()
                    status(
                        f"{settings['run']} · {len(scores)} pairs · {jobs} parallel · {state} · {x['heat']}",
                        "match",
                    )
                    tick = now + 10
                changed = False
                for i, (job, cancel) in list(workers.items()):
                    if not job.done():
                        continue
                    del workers[i]
                    pair = job.result()
                    if pair:
                        commit_pair(out / f"{i:05}.json.gz", pair)
                        changed = True
                if changed:
                    games, scores, done = ledger(out, rows, settings)
                    if done:
                        break
                for i, row in enumerate(rows, 1):
                    if len(workers) >= jobs:
                        break
                    if i in workers or (out / f"{i:05}.json.gz").exists():
                        continue
                    cancel = threading.Event()
                    workers[i] = (
                        pool.submit(play_pair, i, row, settings, cancel),
                        cancel,
                    )
                if jobs and not workers:
                    raise RuntimeError("opening pool exhausted")
                time.sleep(0.1)
        finally:
            for _, cancel in workers.values():
                cancel.set()
            if awake is not None:
                awake.terminate()
                awake.wait()
    return finalize(out, games, settings["mode"] == "judge" and "fixed_pairs" not in settings)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--engine", type=Path, required=True)
    p.add_argument("--sf3", type=Path, required=True)
    p.add_argument("--jobs", type=int, choices=range(1, 6), default=5)
    args = p.parse_args()
    prepare()
    if read()["ac"] is not True:
        raise SystemExit("mains required")
    os.nice(10)
    args.out.mkdir(parents=True, exist_ok=True)
    lock = (args.out / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    rows = load_pool("train")
    control = Control(args.jobs)
    results = {}
    for k, mode in enumerate(["random", "material"] + ["sf3"] * 6):
        depth = k - 1 if mode == "sf3" else None
        name = mode + (f"-depth-{depth}" if depth else "")
        settings = dict(
            mode=mode,
            depth=depth,
            run=name,
            engine=str(args.engine),
            opponent=str(args.sf3),
            engine_sha256=digest(args.engine.read_bytes()),
            opponent_sha256=digest(
                (
                    args.sf3 if depth else Path(__file__).with_name("day_game.py")
                ).read_bytes()
            ),
        )
        if depth:
            settings["probe"] = check_depth(args.sf3, depth)
        r = run(
            args.out / name, rows[50 * k : 50 * k + 50], settings, control, args.jobs
        )
        results[name] = r["mean"]
        print(name, r, flush=True)
        if depth and r["mean"] < 0.10:
            break
    chosen = min(
        (name for name in results if name.startswith("sf3")),
        key=lambda name: abs(results[name] - 0.5),
    )
    atomic(
        args.out / "belts.json",
        json.dumps(dict(scores=results, nearest_sf3=chosen), indent=2).encode(),
    )
    status(f"P3 finished · {chosen}", "P3", 100)


def load_pool(split):
    expected = POOL.with_suffix(".sha256").read_text().split()[0]
    if digest(POOL.read_bytes()) != expected:
        raise ValueError("opening checksum mismatch")
    with POOL.open() as f:
        return [r for r in csv.DictReader(f, delimiter="\t") if r["split"] == split]


if __name__ == "__main__":
    main()
