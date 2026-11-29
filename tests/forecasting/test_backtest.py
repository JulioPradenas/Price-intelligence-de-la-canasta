import numpy as np
import pandas as pd
import pytest
from statsforecast.models import Naive

from pic.forecasting.backtest import assert_no_leakage, backtest


def _panel(n_series=3, n_weeks=80):
    dates = pd.date_range("2024-01-01", periods=n_weeks, freq="W-MON")
    rng = np.random.default_rng(0)
    series = [
        pd.DataFrame({"unique_id": f"s{i}", "ds": dates, "y": 100 + 50 * i + np.cumsum(rng.normal(0, 3, n_weeks))})
        for i in range(n_series)
    ]
    return pd.concat(series, ignore_index=True)


@pytest.fixture(scope="module")
def result():
    panel = _panel()
    return panel, backtest(panel, [Naive()], h=8, n_windows=12, step_size=4, n_jobs=1)


def test_twelve_origins_four_weeks_apart(result):
    _, forecasts = result
    cutoffs = np.sort(forecasts["cutoff"].unique())

    assert len(cutoffs) == 12
    assert set(np.diff(cutoffs).astype("timedelta64[D]").astype(int)) == {28}


def test_each_origin_forecasts_eight_weeks(result):
    _, forecasts = result

    assert (forecasts.groupby(["unique_id", "cutoff"]).size() == 8).all()


def test_training_data_never_goes_past_the_cutoff(result):
    """Naive repite el último valor visto: si su pronóstico es el y del cutoff, el modelo no vio nada posterior."""
    panel, forecasts = result
    truth = panel.set_index(["unique_id", "ds"])["y"]
    last_seen = truth.reindex(pd.MultiIndex.from_frame(forecasts[["unique_id", "cutoff"]])).to_numpy()

    assert np.allclose(forecasts["Naive"].to_numpy(), last_seen)


def test_leakage_guard_accepts_a_clean_backtest(result):
    panel, forecasts = result

    assert_no_leakage(forecasts, panel)


def test_leakage_guard_rejects_forecasts_at_or_before_the_cutoff(result):
    panel, forecasts = result
    broken = forecasts.assign(cutoff=forecasts["ds"])

    with pytest.raises(AssertionError):
        assert_no_leakage(broken, panel)
