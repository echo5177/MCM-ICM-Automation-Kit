"""Check declarations at the model ladder, without executing submitted commands.

Each comparison has shared data and units. Each run records its own test-set
fingerprint and information horizon. Proof of provenance still requires a rerun.
"""
from __future__ import annotations

import json
import math
from pathlib import Path


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _missing(record, *names):
    return [k for k in names if not isinstance(record.get(k), str) or not record[k].strip()
            or record[k].strip().startswith("[")]


def _special_checks(spec):
    fields = {
        "interval": ("target", "kind", "method"),
        "test": ("null", "assumptions", "family", "selection", "correction"),
        "ode": ("lhs_unit", "rhs_unit", "initial", "boundary", "scheme"),
        "milp": ("solver_status", "recheck"),
    }
    declared = spec.get("checks")
    if not isinstance(declared, list) or any(not isinstance(k, str) or k not in fields for k in declared):
        yield "checks must list applicable checks (interval/test/ode/milp), or []"
        declared = []
    for name, required in fields.items():
        if name not in declared and name not in spec:
            continue
        item = spec.get(name)
        if not isinstance(item, dict):
            yield f"{name}: missing evidence object"
            continue
        missing = _missing(item, *required)
        if missing:
            yield f"{name}: document {', '.join(missing)}"
        if name == "interval":
            kind, target = item.get("kind"), item.get("target")
            if (kind, target) not in (("CI", "parameter"), ("PI", "observation")):
                yield "interval: CI estimates a parameter, PI predicts a new observation"
            level = item.get("level")
            if not _number(level) or not 0 < level < 1:
                yield "interval: level must be a fraction in (0,1)"
        if name == "test":
            size = item.get("size")
            if type(size) is not int or size < 1:
                yield "test: give the size of the eligible family before screening"
            if item.get("selection") not in ("fixed", "searched"):
                yield "test: selection must be fixed or searched"
            if item.get("selection") == "searched" and _missing(item, "selection_adjustment"):
                yield "test: account for the search in the null or validate on fresh data"
        if name == "ode":
            if item.get("lhs_unit") != item.get("rhs_unit"):
                yield "ode: different equation units, convert both sides to the same canonical unit"
            step = item.get("step")
            if not _number(step) or step <= 0:
                yield "ode: step must be positive"
        if name in ("ode", "milp"):
            errors = ["half_step_delta"] if name == "ode" else ["max_violation", "max_integer_error"]
            for key in errors:
                error = item.get(key)
                tol = item.get(key + "_tol")
                if not all(_number(x) and x >= 0 for x in (error, tol)) or error > tol:
                    yield f"{name}: missing, invalid or excessive {key} against {key}_tol"
        if name == "milp" and item.get("solver_status") not in ("optimal", "feasible"):
            yield "milp: verify a feasible incumbent before reporting a solution"


def _comparison(spec, expected):
    missing = _missing(spec, "version", "unit", "command")
    if missing:
        yield "document " + ", ".join(missing)
    design = spec.get("design")
    if design not in ("forecast", "paired"):
        yield "design must be forecast or paired"
    yield from _special_checks(spec)
    folds = spec.get("folds")
    if not isinstance(folds, list) or not folds:
        yield "give at least one evaluation fold"
        return
    seen = set()
    for i, fold in enumerate(folds, 1):
        if not isinstance(fold, dict) or _missing(fold, "id") or fold["id"] in seen:
            yield f"fold {i}: missing or duplicate fold id"
            continue
        label = fold["id"]
        seen.add(label)
        runs = fold.get("runs")
        if not isinstance(runs, dict) or set(runs) != expected:
            yield f"{label}: expected exactly the ladder rungs {sorted(expected)}"
            continue
        if design == "forecast":
            cutoff, start, end = (fold.get(k) for k in ("as_of", "test_start", "test_end"))
            if not all(_number(x) for x in (cutoff, start, end)) or not cutoff < start <= end:
                yield f"{label}: need as_of < test_start <= test_end on the same time scale"
                continue
        reference = runs.get("0")
        for rung, run in runs.items():
            where = f"{label} rung {rung}"
            if not isinstance(run, dict) or _missing(run, "test_id", "unit", "pool"):
                yield f"{where}: record test_id, unit and pool (or 'none')"
                continue
            if run["unit"] != spec.get("unit"):
                yield f"{where}: score unit differs from declared unit {spec.get('unit')}"
            if isinstance(reference, dict):
                for key in ("test_id", "pool"):
                    if run[key] != reference.get(key):
                        yield f"{where}: {key} differs from baseline"
            if design == "forecast":
                for key in ("train_until", "calibration_until", "features_until", "post_until"):
                    if key in run and run[key] is None and key in ("train_until", "calibration_until"):
                        continue  # Explicitly unfitted or uncalibrated.
                    date = run.get(key)
                    if not _number(date) or date > cutoff:
                        yield f"{where}: {key}={date} missing or later than as_of={cutoff}"


def check_protocol(path: Path, groups):
    """Yield (requirement ID or None for file errors, diagnostic) for active models."""
    active = {key: {str(r.rung) for r in rungs} for key, rungs in groups.items()
              if any(not r.not_applicable for r in rungs)}
    if not active:
        return
    try:
        specs = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        yield None, f"{path.name}: cannot read protocol ({type(exc).__name__})"
        return
    if not isinstance(specs, dict):
        yield None, f"{path.name}: expected an object keyed by requirement ID"
        return
    for key, expected in active.items():
        spec = specs.get(key)
        if not isinstance(spec, dict):
            yield key, f"{key}: add an experiment to {path.name}"
            continue
        for problem in _comparison(spec, expected):
            yield key, f"{key}: {problem}"
