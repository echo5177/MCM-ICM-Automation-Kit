"""Deterministic acceptance tests, no official files or private PDFs required."""
import csv
import os
from pathlib import Path
import re

import pytest

from scripts.new_problem import scaffold
from scripts.robustness_examples import (
    ballots, battery, duration, eliminated_bound, hit, one_hour_boundary, route, votes,
)


def test_terminal_event_and_no_crossing():
    assert duration(8, .1, soc=0) == duration(8, .5) == 0
    assert duration(8, 0) == pytest.approx(4 * (3.2*.8 + .8**2/2) / 8)
    for p in [6, 8, 10]:
        times = [duration(p, r) for r in [0, .08, .10, .12]]
        assert all(x > y for x, y in zip(times, times[1:]))
    assert one_hour_boundary(6) is None and one_hour_boundary(10) is None
    assert duration(8, one_hour_boundary(8)) == pytest.approx(1)
    err = battery()["max_error_seconds"]
    assert err[50] > err[100] > err[200] and err[200] < .001
    with pytest.raises(ValueError):
        duration(0, .1)


@pytest.mark.parametrize("availability", [.8, .9, 1.])
@pytest.mark.parametrize("payload", [100, 125, 150])
def test_transport_integer_solution_is_minimal(availability, payload):
    r = route(3, availability, payload)
    landed = min(int(537000*availability), 450000)
    assert r["feasible"]
    assert landed + r["required"]*payload >= 500000
    assert landed + (r["required"]-1)*payload < 500000
    assert (r["shortfall_after_ablation"] == 0) == (availability == .8)
    assert route(1, availability, payload)["unmet_at_limit"] > 0


def test_share_bounds_and_equal_lowest_scores():
    assert eliminated_bound([.25]*4, 1) == pytest.approx(.25)
    assert eliminated_bound([.9, .05, .05], 0) is None
    assert hit([.2, .2, .6], [.7, .2, .1], 0, 0) == .5
    assert hit([.2, .2, .6], [.7, .2, .1], 0, .75) == 0


def test_temporal_split_and_no_elimination_as_feature(tmp_path):
    path = tmp_path / "example.csv"
    header = ["season", "results"] + [f"week{w}_judge{j}_score"
                                     for w in range(1, 12) for j in range(1, 5)]

    def generate(loser):
        with path.open("w", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(header)
            for season in [1, 3, 18, 19, 28]:
                for i in range(3):
                    result = "Eliminated Week 2" if i == loser else "finalist"
                    if season == 19 and i == 2:
                        result = "Withdrew"
                    writer.writerow([season, result] + [i+5, 6, 7, "N/A", 8-i, 7, 6, "N/A"] +
                                    [0, 0, 0, "N/A"] * 9)

    generate(0)
    first, skipped = ballots(path)
    assert [s for s, *_ in first] == [3, 18]
    assert skipped["withdrawal"] == 1
    assert votes(path) == votes(path)
    assert votes(path)["including_withdrawals"][0] == 2
    generate(1)
    second, _ = ballots(path)
    assert [a[:-1] for a in first] == [b[:-1] for b in second]
    assert first[0][-1] != second[0][-1]


def test_new_problem_carries_all_cases_and_decision_field(tmp_path):
    root = tmp_path / "demo"
    assert scaffold(root, "F", False, 2027) == 0
    text = (root / "MCM_Workflow_Automation_Kit/docs/robustness.md").read_text(encoding="utf-8")
    assert re.findall(r"\*\*([A-F][12])\*\*", text) == [f"{t}{n}" for t in "ABCDEF" for n in (1, 2)]
    assert len(set(re.findall(r"\b26\d{5} p", text))) == 12
    assert "note" in (root / "reports/model_ladder.csv").read_text(encoding="utf-8").splitlines()[0]


def test_optional_independent_reproduction():
    """Use a second solver and the real file only when explicitly supplied."""
    if not os.getenv("MCM_2026_C_CSV"):
        pytest.skip("set MCM_2026_C_CSV to the local official problem C data")
    scipy = pytest.importorskip("scipy")
    import numpy as np

    for p in [6, 8, 10]:
        for r in [.08, .10, .12]:
            def current(s):
                return (3.2 + s - np.sqrt((3.2+s)**2 - 4*p*r)) / (2*r)

            def cutoff(t, y):
                return y[0] - current(y[0]) * r

            cutoff.terminal = True
            sol = scipy.integrate.solve_ivp(lambda t, y: [-current(y[0])/4], [0, 3], [.8], events=cutoff,
                                            rtol=1e-11, atol=1e-13, max_step=.01)
            assert sol.t_events[0][0] == pytest.approx(duration(p, r), abs=1e-8)

    csv_path = Path(os.environ["MCM_2026_C_CSV"])
    results = votes(csv_path)
    assert results["eligible"] == results["ambiguous"] == 155
    assert results["held_out"][0] == 53
    assert results["held_out"][1][2] == pytest.approx(19/53)
    cases, _ = ballots(csv_path)
    for _, judges, _, out in cases:
        n = len(judges)
        unit = np.eye(n)[out]
        for sign, target in [(1, 0.), (-1, eliminated_bound(judges, out))]:
            result = scipy.optimize.linprog(sign*unit, A_ub=unit - np.eye(n),
                                            b_ub=np.array(judges)-judges[out],
                                            A_eq=np.ones((1, n)), b_eq=[1], method="highs")
            assert result.success and sign*result.fun == pytest.approx(target, abs=1e-8)
