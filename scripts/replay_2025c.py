"""Recompute #1 from the private 2025 C processed tables, without importing project code.

Install .[modeling] and point --processed at data/processed. Only aggregate diagnostics
and input hashes go to stdout. The frozen forecasts identify postprocessing effects,
conditional on the original population, announced programme and base learners.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import stdtr
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler


def scale(x, pool):
    total = x.sum(axis=0)
    if not np.all(np.isfinite(x)) or np.any(total <= 0) or pool <= 0:
        raise ValueError("invalid forecast mass")
    return x * (pool / total)


def weights(history):
    start = np.full(3, 1 / 3)
    if not history:
        return start
    design, target = (np.concatenate(parts) for parts in zip(*history))
    fit = minimize(lambda w: np.mean((design @ w - target) ** 2), start,
                   method="SLSQP", bounds=[(0, 1)] * 3,
                   constraints={"type": "eq", "fun": lambda w: w.sum() - 1})
    if not fit.success:
        raise ValueError(fit.message)
    return fit.x


def forecast(frame, country, target):
    pool = "games_total_medals" if target == "Total" else "games_total_golds"
    sizes = country.groupby("Year")[pool]
    if (sizes.nunique() != 1).any() or frame.duplicated(["Year", "NOC_code"]).any():
        raise ValueError("ambiguous yearly pool or duplicated test key")
    sizes = sizes.first()
    history, folds, errors, hits = [], [], [], []
    for year, test in frame.groupby("Year", sort=True):
        previous = year - 4
        mass = float(sizes.loc[previous])
        raw = test[["pred_anscombe", "pred_nb", "pred_gbdt"]].to_numpy()
        naive = test["pred_naive"].to_numpy()
        # Column-normalize the recorded forecasts. The original oracle multiplier cancels.
        design = scale(raw, mass)
        w = weights(history)
        predictions = np.column_stack([naive, raw[:, 0], test.pred_ensemble,
                                       scale(naive, mass), design[:, 0], design @ w])
        if history:
            # Prequential empirical PI, no exchangeability or conditional coverage claim.
            radius = np.quantile(np.abs(np.vstack(errors)[:, 5]), .95, method="higher")
        else:
            radius = None
        # No current labels or pool enter the new predictions or empirical radius above.
        actual = test[target].to_numpy()
        err = predictions - actual[:, None]
        if radius is not None:
            hits.extend(np.abs(err[:, 5]) <= radius)
        folds.append(dict(year=int(year), n=len(test), train=[1988, int(previous)],
                          calibration=[f["year"] for f in folds], previous_pool=mass,
                          oracle_pool=float(sizes.loc[year]), weights=w.round(5).tolist(),
                          radius=radius, rmse=np.sqrt((err ** 2).mean(axis=0)).round(5).tolist()))
        history.append((design, actual))
        errors.append(err)
    return dict(columns=["naive", "old_ridge", "old_stack", "scaled_naive", "lag_ridge", "past_stack"],
                folds=folds, n=len(frame), pi_n=len(hits),
                empirical_coverage=float(np.mean(hits)) if hits else None,
                rmse=np.sqrt((np.vstack(errors) ** 2).mean(axis=0)).round(5).tolist())


def series(country, sports, hosts):
    """Reconstruct the original descriptive Ridge residuals, grouped by series length."""
    keys = ["Year", "NOC_code"]

    def clean(df):
        return df[(df.Year >= 1984) & (df.NOC_code != "AIN")].replace({"NOC_code": {"ROC": "RUS"}})

    df = clean(sports).groupby(keys + ["canonical_sport"], as_index=False).agg(
        medals=("sport_total_raw", "sum"), athletes=("sport_athletes", "sum"),
        events=("sport_events", "max"))
    df = df.merge(clean(country).groupby(keys, as_index=False).Total.sum(), on=keys, how="left")
    home = hosts[~hosts.cancelled].set_index("Year").host_noc
    df["host"] = df.Year.map(home) == df.NOC_code
    by_sport = df.groupby("canonical_sport")
    rate = by_sport.medals.transform("sum") / by_sport.athletes.transform("sum").clip(lower=1)
    other = (df.Total.fillna(0) - df.medals).clip(lower=0)
    x = np.column_stack([rate * df.athletes, np.log1p(df.athletes), np.log1p(df.events),
                         np.log1p(other), df.host])
    x = StandardScaler().fit_transform(x)
    df["residual"] = df.medals - np.maximum(0, Ridge(alpha=50).fit(x, df.medals).predict(x))
    groups = {}
    for _, g in df.sort_values("Year").groupby(["NOC_code", "canonical_sport"]):
        if len(g) >= 6 and g.medals.sum() >= 4:
            groups.setdefault(len(g), []).append(g[["medals", "residual", "host"]].to_numpy(float))
    return [np.stack(groups[n]) for n in sorted(groups)]


def search(raw, residual, home):
    """Vectorized original best one-sided Welch split per draw and eligible series."""
    best = np.full(residual.shape[:-1], -np.inf)
    prob, lift = np.ones_like(best), np.zeros_like(best)
    n = residual.shape[-1]
    for i in range(2, n - 1):
        pre, post = residual[..., :i], residual[..., i:]
        base = pre.mean(-1)
        change = post.mean(-1) - base
        valid = (~home[..., i] & (change > .8)
                 & (raw[..., i:].mean(-1) - raw[..., :i].mean(-1) > .8)
                 & (post[..., :2].min(-1) > base + .5))
        a = pre.var(-1, ddof=1) / i
        b = post.var(-1, ddof=1) / (n - i)
        with np.errstate(invalid="ignore", divide="ignore"):
            score = change / np.sqrt(a + b)
            df = (a + b)**2 / (a*a / (i-1) + b*b / (n-i-1))
        take = valid & (score > best)
        best[take] = score[take]
        lift[take] = np.round(change[take], 2)
        prob[take] = stdtr(np.nan_to_num(df[take], nan=1.), -score[take])
    return best, prob, lift


def bh(p, family):
    """BH adjusted p-values. Excluded columns must have p=1 and be last after sorting."""
    order = p.argsort(axis=-1)
    ranked = np.take_along_axis(p, order, -1) * np.asarray(family)[..., None] / np.arange(1, p.shape[-1]+1)
    # Exclude padding before the running minimum so it cannot dilute a candidate q.
    ranked = np.where(np.arange(p.shape[-1]) < np.asarray(family)[..., None], ranked, 1.)
    q = np.minimum.accumulate(ranked[..., ::-1], axis=-1)[..., ::-1].clip(0, 1)
    return np.take_along_axis(q, order.argsort(axis=-1), -1)


def scan(groups, rng=None, draws=1, rotate=False):
    scores = []
    for g in groups:
        raw, residual, home = g.transpose(2, 0, 1)
        home = home.astype(bool)
        # Keep host observations and possible break dates fixed. Move raw and residual together.
        index = np.broadcast_to(np.arange(g.shape[1]), (draws, *home.shape)).copy()
        if rng is not None:
            for j, flags in enumerate(home):
                free = np.flatnonzero(~flags)
                if len(free) < 2:
                    continue
                if rotate:
                    offsets = rng.integers(len(free), size=(draws, 1))
                    order = (np.arange(len(free)) + offsets) % len(free)
                else:
                    order = rng.random((draws, len(free))).argsort(axis=1)
                index[:, j, free] = free[order]
        scores.append(search(np.take_along_axis(raw[None], index, -1),
                             np.take_along_axis(residual[None], index, -1), home))
    best, p, lifts = [np.concatenate(x, axis=1) for x in zip(*scores)]
    candidates = (best > -np.inf).sum(1)
    selected = (p < .05) & (bh(p, candidates) < .15)
    count = selected.sum(1)
    # Empty selected sets contribute zero, never silently drop a draw.
    mean = (selected * lifts).sum(1) / np.maximum(count, 1)
    return best, np.column_stack([candidates, count, mean])


def null_replay(groups, draws, seed, rotate):
    observed, totals = scan(groups)
    exceed = np.zeros(observed.shape[1], dtype=int)
    rng, simulations = np.random.default_rng(seed), []
    for start in range(0, draws, 128):
        best, values = scan(groups, rng, min(128, draws - start), rotate)
        exceed += (best >= observed).sum(0)
        simulations.append(values)
    # For a series with no eligible observed cut, best=-inf and p=1.
    p = (exceed + 1) / (draws + 1)
    q = bh(p, p.size)
    sims = np.vstack(simulations)
    return dict(family=p.size, observed=totals[0].tolist(), draws=draws, seed=seed,
                null_quantiles=np.quantile(sims, [.025, .5, .975], axis=0).round(5).tolist(),
                upper_tail=(((sims >= totals).sum(0) + 1) / (draws + 1)).tolist(),
                min_p=float(p.min()), min_q=float(q.min()), surviving=int(((p < .05) & (q < .15)).sum()))


def replay(folder, draws):
    hashes = {}

    def load(stem):
        file = folder / (stem + ".csv")
        hashes[file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
        return pd.read_csv(file)

    country = load("panel_country_year")
    results = {t: forecast(load("r1_oof_" + t.lower()), country, t) for t in ("Total", "Gold")}
    groups = series(country, load("panel_country_sport_year"), load("clean_hosts"))
    for kind in ("shuffle", "rotate"):
        results[kind] = null_replay(groups, draws, seed=202501, rotate=kind == "rotate")
    return dict(sha256=hashes, **results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processed", type=Path, required=True)
    parser.add_argument("--draws", type=int, default=9999)
    args = parser.parse_args()
    if args.draws < 1:
        parser.error("draws must be positive")
    print(json.dumps(replay(args.processed, args.draws), indent=2, allow_nan=False))
