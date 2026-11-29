"""Backtest rolling-origin con statsforecast: 12 orígenes, horizonte 8 semanas, paso de 4 semanas.

Cada origen entrena solo con semanas <= cutoff y predice las 8 siguientes (docs/resultados.md, Fase 6).
"""

import pandas as pd
from statsforecast import StatsForecast

FREQ = "W-MON"
HORIZON = 8
N_WINDOWS = 12
STEP_SIZE = 4


def backtest(
    panel: pd.DataFrame,
    models: list,
    h: int = HORIZON,
    n_windows: int = N_WINDOWS,
    step_size: int = STEP_SIZE,
    level: list[int] | None = None,
    n_jobs: int = -1,
) -> pd.DataFrame:
    """Devuelve `unique_id`, `ds`, `cutoff`, `y` y una columna por modelo (más sus intervalos si se pide `level`)."""
    forecaster = StatsForecast(models=models, freq=FREQ, n_jobs=n_jobs)
    result = forecaster.cross_validation(
        df=panel[["unique_id", "ds", "y"]], h=h, n_windows=n_windows, step_size=step_size, level=level
    )
    return result.reset_index() if "unique_id" not in result.columns else result


def assert_no_leakage(forecasts: pd.DataFrame, panel: pd.DataFrame, h: int = HORIZON) -> None:
    """Cada pronóstico es posterior a su cutoff, a lo más h semanas, y el `y` observado coincide con el panel."""
    horizon = (forecasts["ds"] - forecasts["cutoff"]).dt.days // 7
    if not ((horizon >= 1) & (horizon <= h)).all():
        raise AssertionError("hay pronósticos fuera de 1..h semanas después del cutoff")
    truth = panel.set_index(["unique_id", "ds"])["y"]
    observed = truth.reindex(pd.MultiIndex.from_frame(forecasts[["unique_id", "ds"]])).to_numpy()
    if not (abs(observed - forecasts["y"].to_numpy()) < 1e-9).all():
        raise AssertionError("el y del backtest no coincide con el panel")
