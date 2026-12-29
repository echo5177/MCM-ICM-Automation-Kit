"""Optional scientific stack, independent of the private 2025 C data."""
import numpy as np
import pandas as pd
import pytest

pytest.importorskip("scipy")
pytest.importorskip("sklearn")
from scripts.replay_2025c import bh, forecast, null_replay, scan


def test_future_labels_and_oracle_scale_cannot_change_past_fit():
    data = pd.DataFrame(dict(Year=[2008, 2008, 2012, 2012, 2016, 2016],
                             NOC_code=["A", "B"]*3, Total=[6, 4, 4, 6, 6, 4],
                             pred_anscombe=[7, 3]*3, pred_nb=[3, 7]*3,
                             pred_gbdt=[5, 5]*3, pred_naive=[8, 2]*3, pred_ensemble=[3, 7]*3))
    pool = pd.DataFrame(dict(Year=[2004, 2008, 2012, 2016], games_total_medals=[10]*4))
    before = forecast(data, pool, "Total")
    data.loc[data.Year == 2016, "Total"] += 200
    data.loc[data.Year == 2012, ["pred_anscombe", "pred_nb", "pred_gbdt"]] *= 7
    after = forecast(data, pool, "Total")
    assert before["folds"][0]["radius"] is None
    assert before["folds"][1]["rmse"][1] != after["folds"][1]["rmse"][1]
    assert before["folds"][1]["rmse"][4:] == after["folds"][1]["rmse"][4:]
    assert before["folds"][-1]["weights"] == after["folds"][-1]["weights"]
    assert before["folds"][-1]["radius"] == after["folds"][-1]["radius"]


def test_empty_draws_and_full_family():
    arr = np.zeros((2, 6, 3))
    stats = null_replay([arr], draws=13, seed=1, rotate=False)
    assert stats["observed"] == [0, 0, 0] and stats["min_q"] == 1
    assert stats["upper_tail"] == [1, 1, 1]
    p = np.array([.01, .04, 1., 1.])
    np.testing.assert_allclose(bh(p, 2), [.02, .04, 1, 1])
    np.testing.assert_allclose(bh(p, 4), [.04, .08, 1, 1])


def test_search_checks_raw_and_host_and_permutation_is_repeatable():
    arr = np.zeros((3, 6, 3))
    arr[:, 4:, 1] = [8, 9]
    arr[:2, 4:, 0] = [8, 9]
    arr[1, 4, 2] = 1
    best, totals = scan([arr])
    assert totals[0, 0] == 1
    assert np.isfinite(best[0, 0]) and np.isneginf(best[0, 1:]).all()
    for rotate in [False, True]:
        a = null_replay([arr], 33, seed=21, rotate=rotate)
        assert a == null_replay([arr], 33, seed=21, rotate=rotate)
        assert a["family"] == 3 and a["min_p"] >= 1 / 34
