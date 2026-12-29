"""Generate a tiny real ladder, then mutate one declaration per test."""
import json

import pytest

from mcm_workflow_kit.config import WorkflowConfig, load_config
from mcm_workflow_kit.model_ladder_checker import run_model_ladder_checks
from scripts.new_problem import scaffold

CONFIG = "MCM_Workflow_Automation_Kit/workflow_config.json"
PROTOCOL = "reports/experiment_protocol.json"
LADDER = ("req_id,rung,model,metric,value,higher_is_better,kept,note\n"
          "R1,0,last value,RMSE,3.46,no,no,\n"
          "R1,1,ridge,RMSE,3.02,no,yes,\n")


def example():
    run = dict(test_id="cohort-v3", pool="lag", unit="medals", train_until=2020,
               calibration_until=None, features_until=2023, post_until=2020)
    return dict(version="panel-v2", command="python scripts/run_all.py", unit="medals",
                design="forecast", checks=[], folds=[
                    dict(id="2024", as_of=2023, test_start=2024, test_end=2024,
                         runs={"0": dict(run, train_until=None), "1": run})])


def check(root, spec, stage="final", ladder=LADDER, config=None):
    (root / "reports").mkdir(exist_ok=True)
    (root / "reports/model_ladder.csv").write_text(ladder, encoding="utf-8")
    (root / PROTOCOL).write_text(json.dumps({"R1": spec}), encoding="utf-8")
    config = config or WorkflowConfig.from_mapping(
        {"release_stage": stage, "experiment_protocol_file": PROTOCOL})
    return run_model_ladder_checks(root, config)


def test_real_scaffold(tmp_path):
    root = tmp_path / "new"
    assert scaffold(root, "A", False, 2027) == 0
    config = load_config(root / CONFIG)
    assert config.experiment_protocol_file == PROTOCOL
    assert "[req_id]" in json.loads((root / PROTOCOL).read_text(encoding="utf-8"))
    spec = example()
    spec["folds"][0]["runs"]["1"]["features_until"] = 2025
    result = check(root, spec, config=config)
    assert any(m.level == "warn" and "features_until" in m.message for m in result.messages)


@pytest.mark.parametrize(("field", "value"), [
    ("features_until", 2024), ("train_until", 2024), ("calibration_until", 2025),
    ("post_until", 2024), ("test_id", "different"), ("pool", "realized"), ("unit", "gold")
])
def test_localizes_contaminated_comparison(tmp_path, field, value):
    spec = example()
    spec["folds"][0]["runs"]["1"][field] = value
    result = check(tmp_path, spec)
    assert result.status == "fail"
    assert any("R1: 2024 rung 1" in m.message and field in m.message for m in result.messages)
    assert not result.rows[1]["vs_baseline"]
    assert check(tmp_path, spec, "draft").status == "warn"


def test_clean_forecast_and_bad_folds(tmp_path):
    spec = example()
    assert check(tmp_path, spec).status == "pass"
    spec["folds"][0]["test_start"] = 2023
    assert check(tmp_path, spec).status == "fail"
    spec["folds"][0]["runs"].pop("0")
    assert any("rungs" in m.message for m in check(tmp_path, spec).messages)


CASES = [
    ("interval", dict(kind="PI", target="observation", level=.95, method="previous folds"),
     dict(kind="CI"), "CI estimates"),
    ("test", dict(null="no change", assumptions="exchangeable within groups", family="all series",
                  size=484, selection="searched", correction="BH", selection_adjustment="max per shuffle"),
     dict(selection_adjustment=""), "account for the search"),
    ("ode", dict(lhs_unit="W", rhs_unit="W", initial="T=295 K", boundary="insulated",
                 scheme="Euler", step=.5, half_step_delta=.02, half_step_delta_tol=.05),
     dict(rhs_unit="kW"), "equation units"),
    ("milp", dict(solver_status="feasible", recheck="evaluate Ax-b on exported x", max_violation=0,
                  max_violation_tol=0, max_integer_error=1e-9, max_integer_error_tol=1e-6),
     dict(max_integer_error=.3), "max_integer_error"),
]


@pytest.mark.parametrize(("name", "valid", "bad", "diagnostic"), CASES)
def test_applicable_checks_only(tmp_path, name, valid, bad, diagnostic):
    spec = example()
    spec.update(design="paired", checks=[name])
    spec["folds"] = [{"id": "base", "runs": {k: dict(test_id="same", unit="medals", pool="none")
                                             for k in ("0", "1")}}]
    spec[name] = valid
    assert check(tmp_path, spec).status == "pass"
    spec[name] = {**valid, **bad}
    assert any(m.level == "fail" and diagnostic in m.message for m in check(tmp_path, spec).messages)
    del spec[name]
    assert check(tmp_path, spec).status == "fail"


def test_no_spurious_winner_across_different_metrics(tmp_path):
    ladder = LADDER.replace("RMSE,3.02", "MSE,7.02")
    result = check(tmp_path, example(), ladder=ladder)
    assert result.status == "fail" and not result.rows[1]["vs_baseline"]
    assert all("loses" not in m.message for m in result.messages)


def test_protocol_cannot_disappear_or_hide_nonfinite_scores(tmp_path):
    config = WorkflowConfig.from_mapping({"experiment_protocol_file": PROTOCOL})
    assert check(tmp_path, example(), ladder=LADDER.replace("3.02", "NaN")).status == "fail"
    check(tmp_path, example())
    (tmp_path / PROTOCOL).write_text("{", encoding="utf-8")
    assert run_model_ladder_checks(tmp_path, config).status == "fail"
    (tmp_path / PROTOCOL).unlink()
    assert run_model_ladder_checks(tmp_path, config).status == "fail"
