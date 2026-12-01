import numpy as np
import pandas as pd
import pytest

from pic.forecasting.metrics import evaluate, mase_scale, pinball, quantile_columns


def test_quantile_columns_map_levels_to_tails():
    assert quantile_columns("M") == {0.05: "M-lo-90", 0.1: "M-lo-80", 0.5: "M", 0.9: "M-hi-80", 0.95: "M-hi-90"}


def test_pinball_penalizes_under_and_over_prediction_asymmetrically():
    y = np.array([10.0])

    assert pinball(y, np.array([8.0]), 0.9)[0] == pytest.approx(1.8)
    assert pinball(y, np.array([12.0]), 0.9)[0] == pytest.approx(0.2)


def test_mase_scale_uses_only_data_up_to_the_cutoff():
    panel = pd.DataFrame(
        {"unique_id": "a", "ds": pd.date_range("2026-01-05", periods=5, freq="W-MON"), "y": [10.0, 12.0, 11.0, 100.0, 5.0]}
    )
    cutoffs = pd.DataFrame({"unique_id": ["a"], "cutoff": [pd.Timestamp("2026-01-19")]})

    scale = mase_scale(panel, cutoffs)

    assert scale["scale"].iloc[0] == pytest.approx((2 + 1) / 2)


def _toy():
    dates = pd.date_range("2026-01-05", periods=20, freq="W-MON")
    panel = pd.DataFrame({"unique_id": "a", "ds": dates, "y": np.arange(20.0) + 100, "es_imputado": False})
    cutoff = dates[9]
    future = dates[10:12]
    forecasts = pd.DataFrame(
        {
            "unique_id": "a",
            "ds": future,
            "cutoff": cutoff,
            "y": [110.0, 111.0],
            "M": [110.0, 111.0],
            "M-lo-80": [109.0, 110.0],
            "M-hi-80": [111.0, 112.0],
            "M-lo-90": [108.0, 109.0],
            "M-hi-90": [112.0, 113.0],
        }
    )
    return panel, forecasts


def test_perfect_forecast_has_zero_error_and_full_coverage():
    panel, forecasts = _toy()

    result = evaluate(forecasts, panel, ["M"]).set_index("h")

    assert result.loc["todos", "mase"] == 0
    assert result.loc["todos", "cobertura_80"] == 1
    assert result.loc["todos", "n"] == 2


def test_imputed_target_weeks_are_excluded():
    panel, forecasts = _toy()
    panel.loc[panel["ds"] == forecasts["ds"].iloc[0], "es_imputado"] = True

    result = evaluate(forecasts, panel, ["M"]).set_index("h")

    assert result.loc["todos", "n"] == 1
