import numpy as np
import pandas as pd
import pytest

from pic.forecasting.backtest import assert_no_leakage
from pic.forecasting.global_model import MODEL_NAME, backtest_global


def _frame(n_series=4, n_weeks=130):
    dates = pd.date_range("2022-01-03", periods=n_weeks, freq="W-MON")
    rng = np.random.default_rng(1)
    parts = []
    for i in range(n_series):
        parts.append(
            pd.DataFrame(
                {
                    "unique_id": f"s{i}",
                    "ds": dates,
                    "y": np.log(100 + 20 * i + np.cumsum(rng.normal(0, 1, n_weeks)) + 5 * np.sin(np.arange(n_weeks) / 8)),
                    "dias_feriado": 0,
                    "log_dolar_lag": 6.8,
                }
            )
        )
    frame = pd.concat(parts, ignore_index=True)
    frame["grupo"] = pd.Categorical(frame["unique_id"].map(lambda uid: "A" if uid in ("s0", "s1") else "B"))
    return frame


@pytest.fixture(scope="module")
def forecasts():
    frame = _frame()
    return frame, backtest_global(frame, params={"n_estimators": 20, "num_leaves": 7, "min_child_samples": 5}, n_windows=3, step_size=4)


def test_forecasts_come_back_on_the_price_scale(forecasts):
    _, result = forecasts

    assert result["y"].between(50, 400).all()
    assert result[MODEL_NAME].between(50, 400).all()
    assert len(result) == 4 * 3 * 8


def test_global_backtest_passes_the_leakage_guard(forecasts):
    frame, result = forecasts
    panel = frame.assign(y=np.exp(frame["y"]))

    assert_no_leakage(result, panel)


def test_changing_the_target_after_the_cutoff_does_not_change_the_forecast():
    frame = _frame()
    params = {"n_estimators": 20, "num_leaves": 7, "min_child_samples": 5}
    base = backtest_global(frame, params=params, n_windows=1, step_size=4)
    cutoff = base["cutoff"].iloc[0]
    tampered = frame.copy()
    tampered.loc[tampered["ds"] > cutoff, "y"] = tampered.loc[tampered["ds"] > cutoff, "y"] + 1.0

    changed = backtest_global(tampered, params=params, n_windows=1, step_size=4)

    assert np.allclose(base[MODEL_NAME].to_numpy(), changed[MODEL_NAME].to_numpy())
