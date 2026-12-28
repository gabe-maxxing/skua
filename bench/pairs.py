"""Paired measurements. No retrospective strength decisions on belt data."""

import csv, json, math, random, statistics
from collections import defaultdict
from draw_rules import CURRENT, LEGACY, resolve


def pair_rows(games):
    groups = defaultdict(dict)
    seen = set()
    starts = set()
    ids = set()
    rows = []
    dropped = []
    run = None
    policy = None
    for g in games:
        value = resolve(g.get("draw_rule"), allow_legacy=True)
        if policy is not None and value != policy:
            raise ValueError("mixed draw rules")
        policy = value
        if run is None:
            run = g["run"]
        if run != g["run"]:
            raise ValueError("mixed runs")
        p = groups[g["pair"]]
        c = g["colour"]
        if c in p or c not in ("white", "black") or g["score"] not in (0, 0.5, 1):
            raise ValueError("invalid colour or score")
        p[c] = g
    for i, p in sorted(groups.items()):
        if len(p) != 2:
            raise ValueError(f"incomplete pair {i}")
        a, b = p["white"], p["black"]
        if (
            a["opening"] != b["opening"]
            or a["fen"] != b["fen"]
            or {a["half"], b["half"]} != {1, 2}
        ):
            raise ValueError("mismatched halves")
        start = " ".join(a["fen"].split()[:4])
        if start in starts or a["opening"] in ids:
            raise ValueError("reused opening")
        starts.add(start)
        ids.add(a["opening"])
        ends = {a["final"], b["final"]}
        # Preserve historical accounting only when replaying old-policy data.
        # Final positions are outcomes, not an independence/exclusion criterion.
        if policy == LEGACY and ends & seen:
            dropped.append(i)
            continue
        seen.update(ends)
        rows.append(
            dict(
                run=run,
                pair=i,
                opening=a["opening"],
                white=a["score"],
                black=b["score"],
                score=a["score"] + b["score"],
            )
        )
    return rows, dropped


def critical(df):
    # Substitute t = sqrt(df) tan(theta) in the Student density.
    # Integrate cos(theta)^(df-1) by reduction and invert the central mass.
    def integral(x):
        c = math.cos(x)
        a, b = x, math.sin(x)
        for k in range(2, df):
            a, b = b, (math.sin(x) * c ** (k - 1) + (k - 1) * a) / k
        return b if df > 1 else x

    lo, hi = 0, math.pi / 2
    target = 0.95 * integral(hi)
    for _ in range(48):
        mid = (lo + hi) / 2
        if integral(mid) < target:
            lo = mid
        else:
            hi = mid
    return math.sqrt(df) * math.tan(hi)


def sequential(scores):
    # Predictable betting factors are nonnegative on [0,1]. Under H0 the
    # positive product has expectation <=1, under H1 the negative one does.
    # Ville's threshold 20 controls each error even with optional stopping.
    h = 1 / (1 + 10 ** (-35 / 400))
    up = down = 0.0
    squares = 0.25
    for i, x in enumerate(scores, 1):
        bet = min(1.9, (h - 0.5) * i / squares)
        up += math.log1p(bet * (x - 0.5))
        down += math.log1p(-min(bet, 0.99 / (1 - h)) * (x - h))
        squares += (x - 0.5) ** 2
        if max(up, down) >= math.log(20):
            return ("ACCEPT" if up >= down else "REJECT", i, up, down)
        if i == 400:
            return ("PARKED", i, up, down)
    return ("CONTINUE", len(scores), up, down)


def report(rows, judge=False):
    scores = [r["score"] / 2 for r in rows]
    n = len(scores)
    if not n:
        raise ValueError("no independent pairs")
    state, at, up, down = (
        sequential(scores) if judge else ("DESCRIPTIVE", None, None, None)
    )
    mean = statistics.mean(scores)
    interval = boot = None
    if n > 1:
        radius = critical(n - 1) * statistics.stdev(scores) / math.sqrt(n)
        interval = [mean - radius, mean + radius]
        rng = random.Random(20261226)
        sim = sorted(sum(rng.choices(scores, k=n)) / n for _ in range(4000))
        boot = [sim[99], sim[3899]]
    return dict(
        pairs=n,
        mean=mean,
        pentanomial=[scores.count(i / 4) for i in range(5)],
        t95=interval,
        bootstrap95=boot,
        seed=20261226,
        state=state,
        decision_pair=at,
        log_e0=up,
        log_e35=down,
    )


def save(out, games, judge=False):
    rows, dropped = pair_rows(games)
    r = report(rows, judge)
    kept = {a["pair"] for a in rows}

    def wdl(values):
        return [values.count(v) for v in (1, 0.5, 0)]

    r.update(
        raw_wdl=wdl([g["score"] for g in games]),
        wdl=wdl([g["score"] for g in games if g["pair"] in kept]),
        dropped=dropped,
        draw_rule=games[0].get("draw_rule", LEGACY),
        draw_rule_label="actual draw rule" if games[0].get("draw_rule") == CURRENT else "old draw rule",
    )
    out.mkdir(exist_ok=True, parents=True)
    with (out / "pairs.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (out / "games.jsonl").write_text(
        "".join(json.dumps(g, sort_keys=True) + "\n" for g in games)
    )
    (out / "report.json").write_text(json.dumps(r, indent=2) + "\n")
    return r
