"""Modelo global LightGBM con mlforecast: una sola regresión para todas las series, sobre el log del precio y con diferencia de 1 semana.

El backtest usa el mismo esquema que los baselines (12 orígenes, h = 8, paso 4) para que las métricas sean comparables.
"""

import lightgbm as lgb
import numpy as np
import pandas as pd
from mlforecast import MLForecast
from mlforecast.lag_transforms import RollingMean
from mlforecast.target_transforms import Differences

from pic.forecasting.backtest import FREQ, HORIZON, N_WINDOWS, STEP_SIZE
from pic.forecasting.features import EXOG_COLUMNS, STATIC_COLUMNS

MODEL_NAME = "LGBM"
LAGS = [1, 2, 4, 52]
DEFAULT_PARAMS = {
    "n_estimators": 400,
    "learning_rate": 0.05,
    "num_leaves": 63,
    "min_child_samples": 50,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "random_state": 0,
    "verbose": -1,
}


def make_forecaster(params: dict | None = None, num_threads: int = 8) -> MLForecast:
    model = lgb.LGBMRegressor(**{**DEFAULT_PARAMS, **(params or {})}, n_jobs=num_threads)
    return MLForecast(
        models={MODEL_NAME: model},
        freq=FREQ,
        lags=LAGS,
        lag_transforms={1: [RollingMean(window_size=4), RollingMean(window_size=13)]},
        date_features=["month", "week"],
        target_transforms=[Differences([1])],
        num_threads=1,
    )


def backtest_global(
    frame: pd.DataFrame,
    params: dict | None = None,
    h: int = HORIZON,
    n_windows: int = N_WINDOWS,
    step_size: int = STEP_SIZE,
    prediction_intervals=None,
    level: list[int] | None = None,
    refit: bool | int = True,
) -> pd.DataFrame:
    """Backtest rolling-origin del modelo global. `frame` trae y en log; la salida vuelve a la escala de precio (CLP)."""
    columns = ["unique_id", "ds", "y", *[c for c in EXOG_COLUMNS if c in frame.columns], *[c for c in STATIC_COLUMNS if c in frame.columns]]
    static = [c for c in STATIC_COLUMNS if c in frame.columns]
    result = make_forecaster(params).cross_validation(
        df=frame[columns],
        n_windows=n_windows,
        h=h,
        step_size=step_size,
        static_features=static,
        refit=refit,
        prediction_intervals=prediction_intervals,
        level=level,
    )
    price_columns = [c for c in result.columns if c == "y" or c.startswith(MODEL_NAME)]
    result[price_columns] = np.exp(result[price_columns])
    return result
