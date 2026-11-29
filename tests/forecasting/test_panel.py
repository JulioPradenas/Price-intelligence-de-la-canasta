import pandas as pd

from pic.forecasting.panel import complete_weekly_grid


def _observed(rows):
    return pd.DataFrame(rows, columns=["unique_id", "ds", "y"])


def test_gaps_are_interpolated_and_flagged():
    observed = _observed([("a", "2026-01-05", 100.0), ("a", "2026-01-19", 120.0), ("a", "2026-01-26", 130.0)])

    panel = complete_weekly_grid(observed)

    assert panel["ds"].dt.strftime("%Y-%m-%d").tolist() == ["2026-01-05", "2026-01-12", "2026-01-19", "2026-01-26"]
    assert panel["y"].tolist() == [100.0, 110.0, 120.0, 130.0]
    assert panel["es_imputado"].tolist() == [False, True, False, False]


def test_every_series_extends_to_the_last_week_of_the_panel():
    observed = _observed([("a", "2026-01-05", 1.0), ("a", "2026-01-12", 2.0), ("b", "2026-01-05", 5.0)])

    panel = complete_weekly_grid(observed)

    assert panel.groupby("unique_id")["ds"].max().dt.strftime("%Y-%m-%d").to_dict() == {"a": "2026-01-12", "b": "2026-01-12"}
    assert panel[panel["unique_id"] == "b"]["y"].tolist() == [5.0, 5.0]


def test_grid_is_weekly_without_duplicates():
    observed = _observed([("a", "2026-01-05", 1.0), ("a", "2026-01-12", 2.0), ("a", "2026-02-02", 5.0)])

    panel = complete_weekly_grid(observed)

    assert not panel.duplicated(["unique_id", "ds"]).any()
    assert panel["ds"].diff().dropna().eq(pd.Timedelta(days=7)).all()
