import pandas as pd

from pic.forecasting.features import EXOG_LAG, build_model_frame, shift_weeks


def _weekly(values, start="2026-01-05"):
    return pd.DataFrame({"ds": pd.date_range(start, periods=len(values), freq="W-MON"), "valor": values})


def test_shifted_covariate_at_week_t_is_the_value_observed_eight_weeks_earlier():
    original = _weekly(range(20))

    shifted = shift_weeks(original, "valor", []).set_index("ds")["valor"]
    lookup = original.set_index("ds")["valor"]

    for ds in shifted.index:
        assert shifted[ds] == lookup[ds - pd.Timedelta(weeks=EXOG_LAG)]


def test_shift_covers_the_forecast_horizon_without_future_data():
    """Con rezago igual al horizonte, la última semana a pronosticar (last + 8) usa el valor de la última semana observada."""
    original = _weekly(range(10))
    last_observed = original["ds"].max()

    shifted = shift_weeks(original, "valor", [])

    assert shifted["ds"].max() == last_observed + pd.Timedelta(weeks=EXOG_LAG)
    assert shifted.loc[shifted["ds"] == last_observed + pd.Timedelta(weeks=EXOG_LAG), "valor"].iloc[0] == 9


def test_model_frame_uses_log_target_and_categorical_statics():
    panel = pd.DataFrame(
        {"unique_id": ["a", "a"], "ds": pd.date_range("2026-01-05", periods=2, freq="W-MON"), "y": [100.0, 110.0], "es_imputado": False}
    )
    meta = pd.DataFrame(
        {
            "unique_id": ["a"],
            "region_id": [13],
            "tipo_punto": ["Feria libre"],
            "grupo": ["Frutas"],
            "producto_base": ["Palta"],
            "unidad_base": ["kg"],
        }
    )
    exog = panel[["unique_id", "ds"]].assign(dias_feriado=0)

    frame = build_model_frame(panel, meta, exog)

    assert frame["y"].round(6).tolist() == [4.60517, 4.70048]
    assert str(frame["tipo_punto"].dtype) == "category"
