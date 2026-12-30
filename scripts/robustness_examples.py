"""Three decision tests from reports/robustness_protocol.md. Standard library only."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import random
from statistics import mean, median


def duration(power, resistance, soc=.8, steps=None):
    """Hours to 3.2 V cutoff for U(s)=3.2+s V, Q=4 Ah under constant W."""
    if steps is not None and (type(steps) is not int or steps < 1):
        raise ValueError("steps must be a positive integer")
    if power <= 0 or resistance < 0 or not 0 <= soc <= 1:
        raise ValueError("invalid power, resistance or charge")
    # Low-current branch: I = 2P/(U + sqrt(U^2 - 4RP)).
    low, high = 3.2 + resistance * power / 3.2, 3.2 + soc
    if high <= low:
        return 0.
    k = 4 * resistance * power

    def primitive(u):
        root = math.sqrt(u*u - k)
        return (u*u + u*root - k*math.log(u + root)) / 2

    if steps is None:
        integral = primitive(high) - primitive(low)
    else:
        width = (high - low) / steps
        points = (low + (i + .5) * width for i in range(steps))
        integral = width * math.fsum(u + math.sqrt(u*u - k) for u in points)
    return 4 * integral / (2 * power)


def one_hour_boundary(power):
    """Refine a bracketed crossing. Never extrapolate outside the resistance grid."""
    lo, hi = .08, .12
    if duration(power, lo) < 1 or duration(power, hi) > 1:
        return None
    for _ in range(45):
        mid = (lo + hi) / 2
        if duration(power, mid) >= 1:
            lo = mid
        else:
            hi = mid
    return lo


def battery():
    grid = [(p, r) for p in (6, 8, 10) for r in (.08, .10, .12)]
    return dict(hours={p: [duration(p, r) for r in (0., .08, .10, .12)] for p in (6, 8, 10)},
                crossing_ohms={p: one_hour_boundary(p) for p in (6, 8, 10)},
                max_error_seconds={n: 3600 * max(abs(duration(p, r, steps=n) - duration(p, r))
                                                 for p, r in grid) for n in (50, 100, 200)})


def route(ports, availability, payload):
    """Minimum direct flights. Return the infeasibility, never deliver missing mass."""
    if ports < 1 or not 0 <= availability <= 1 or payload <= 0:
        raise ValueError("invalid transport scenario")
    target = 100_000_000 // 200
    lift = math.floor(ports * 179_000 * availability)
    landed = min(lift, 3000 * 150)
    flights = math.ceil(max(0, target - landed) / payload)
    relaxed = math.ceil(max(0, target - lift) / payload)
    return dict(required=flights, feasible=flights <= 1000, without_transfer_limit=relaxed,
                shortfall_after_ablation=max(0, target - landed - min(1000, relaxed)*payload),
                unmet_at_limit=max(0, target - landed - 1000*payload))


def eliminated_bound(judges, out):
    """Largest feasible eliminated vote share, allowing ties for lowest total."""
    def required(q):
        return q + math.fsum(max(0., q + judges[out] - s)
                             for i, s in enumerate(judges) if i != out)
    if required(0.) > 1 + 1e-12:
        return None
    lo, hi = 0., 1.
    for _ in range(55):
        mid = (lo + hi) / 2
        if required(mid) <= 1 + 1e-12:
            lo = mid
        else:
            hi = mid
    return lo


def ballots(path, exclude_withdrawals=True):
    """Evaluate only explicit single exits under the assumed percentage regime."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        records = list(csv.DictReader(stream))
    seasons = defaultdict(list)
    for row in records:
        season = int(row["season"])
        if 3 <= season <= 27:
            seasons[season].append(row)

    def scores(row, week):
        return sum(float(row[f"week{week}_judge{j}_score"]) for j in range(1, 5)
                   if row[f"week{week}_judge{j}_score"] not in ("", "N/A"))

    cases, skipped = [], Counter()
    for season, rows in sorted(seasons.items()):
        for week in range(2, 12):
            active = [r for r in rows if scores(r, week) > 0]
            exits = [i for i, r in enumerate(active) if r["results"] == f"Eliminated Week {week}"]
            if len(active) < 3 or len(exits) != 1:
                skipped["small_or_not_single_exit"] += 1
                continue
            if exclude_withdrawals and any(r["results"] == "Withdrew" for r in active):
                skipped["withdrawal"] += 1
                continue
            current = [scores(r, week) for r in active]
            previous = [scores(r, week - 1) for r in active]
            if min(previous) <= 0:
                skipped["incomplete_lag"] += 1
                continue
            total, lag_total = sum(current), sum(previous)
            cases.append((season, [x/total for x in current],
                          [x/lag_total for x in previous], exits[0]))
    return cases, skipped


def hit(judges, prior, out, weight):
    # The common (1-weight)/n in every contestant's fan share cancels.
    totals = [s + weight*p for s, p in zip(judges, prior)]
    floor = min(totals)
    tied = [i for i, value in enumerate(totals) if value <= floor + 1e-12]
    return 1/len(tied) if out in tied else 0.


def votes(path):
    cases, skipped = ballots(path)
    dev = [c for c in cases if c[0] < 18]
    test = [c for c in cases if c[0] >= 18]
    if not dev or not test:
        raise ValueError("need both development and held-out seasons")
    bounds = [eliminated_bound(j, out) for _, j, _, out in cases]
    possible = [b for b in bounds if b is not None]

    def rates(rows):
        return [mean(hit(j, prev, out, w) for _, j, prev, out in rows)
                for w in (0., .5, .75, 1.)]

    rng, placebo = random.Random(202611), []
    for _ in range(500):
        placebo.append(mean(hit(j, rng.sample(prev, len(prev)), out, .75) for _, j, prev, out in test))
    p95 = sorted(placebo)[math.ceil(.95 * len(placebo)) - 1]
    base, lower, primary, upper = rates(test)
    # Secondary checks added after the locked analysis. Neither changes the retention rule.
    wider, _ = ballots(path, exclude_withdrawals=False)
    expanded = [c for c in wider if c[0] >= 18]
    seasons = sorted({c[0] for c in test})
    by_season, leave_out = {}, {}
    for s in seasons:
        rows = [c for c in test if c[0] == s]
        by_season[s] = [len(rows), rates(rows)]
        if len(seasons) > 1:
            reduced = rates([c for c in test if c[0] != s])
            leave_out[s] = reduced[2] - reduced[0]
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), eligible=len(cases),
                excluded=dict(skipped), infeasible=len(bounds)-len(possible),
                ambiguous=sum(b > 1e-9 for b in possible),
                max_share_range=[min(possible), median(possible), max(possible)] if possible else None,
                development=[len(dev), rates(dev)], held_out=[len(test), rates(test)],
                held_out_seasons=by_season, leave_one_season_out_gain=leave_out,
                including_withdrawals=[len(expanded), rates(expanded)],
                placebo_p95=p95, retain_proxy=primary > p95 and min(lower, primary, upper) > base)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--votes", type=Path, help="Official 2026_MCM_Problem_C_Data.csv")
    args = parser.parse_args()
    results = {"A": battery(),
               "B": {f"{n} ports, availability {a}, payload {p}": route(n, a, p)
                     for n in (3, 1) for a in (.8, .9, 1.) for p in (100, 125, 150)}}
    if args.votes:
        results["C"] = votes(args.votes)
    print(json.dumps(results, indent=2, allow_nan=False))
