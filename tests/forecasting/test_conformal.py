import numpy as np
import pandas as pd
import pytest

from pic.forecasting.conformal import conformal_intervals, finite_sample_quantile


def _forecasts(n_series=60, n_origins=8, sigma=0.05, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for origin in range(n_origins):
        cutoff = pd.Timestamp("2025-01-06") + pd.Timedelta(weeks=4 * origin)
        for series in range(n_series):
            for h in range(1, 9):
                truth = 100 * np.exp(rng.normal(0, sigma))
                rows.append((f"s{series}", cutoff + pd.Timedelta(weeks=h), cutoff, truth, 100.0))
    return pd.DataFrame(rows, columns=["unique_id", "ds", "cutoff", "y", "M"])


def test_finite_sample_quantile_is_conservative():
    scores = np.arange(1.0, 101.0)

    assert finite_sample_quantile(scores, 80) == 81.0
    assert finite_sample_quantile(scores, 90) == 91.0


def test_empirical_coverage_matches_the_nominal_level():
    result = conformal_intervals(_forecasts(), "M", (80, 90))
    evaluated = result.dropna(subset=["M-lo-80"])

    for level in (80, 90):
        inside = (evaluated["y"] >= evaluated[f"M-lo-{level}"]) & (evaluated["y"] <= evaluated[f"M-hi-{level}"])
        assert inside.mean() == pytest.approx(level / 100, abs=0.03)


def test_first_origin_has_no_interval_because_there_is_nothing_to_calibrate_with():
    result = conformal_intervals(_forecasts(), "M", (80,))

    assert result[result["cutoff"] == result["cutoff"].min()]["M-lo-80"].isna().all()


def test_calibration_never_uses_targets_after_the_origin():
    base = _forecasts()
    origin = sorted(base["cutoff"].unique())[4]
    tampered = base.copy()
    mask = tampered["ds"] > origin
    tampered.loc[mask & (tampered["cutoff"] < origin), "y"] *= 5

    clean = conformal_intervals(base, "M", (80,))
    changed = conformal_intervals(tampered, "M", (80,))
    at_origin = clean["cutoff"] == origin

    assert np.allclose(clean.loc[at_origin, "M-hi-80"], changed.loc[at_origin, "M-hi-80"], equal_nan=True)
