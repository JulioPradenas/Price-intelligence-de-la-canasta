"""Corre los baselines (Naive, SeasonalNaive(52), AutoETS, AutoARIMA) sobre el universo y guarda data/interim/baselines_cv.parquet.

    uv run python scripts/run_baselines.py

AutoETS y AutoARIMA van sin estacionalidad (season_length=1): con periodo 52 AutoETS tarda ~45 min y AutoARIMA es inviable en CPU local.
La estacionalidad anual la cubre SeasonalNaive(52).
"""

import time
from pathlib import Path

import pandas as pd
from statsforecast.models import AutoARIMA, AutoETS, Naive, SeasonalNaive

from pic.forecasting.backtest import assert_no_leakage, backtest

ROOT = Path(__file__).resolve().parents[1]
LEVELS = [80, 90]


def main() -> None:
    panel = pd.read_parquet(ROOT / "data/interim/panel_nixtla.parquet")
    models = [Naive(), SeasonalNaive(season_length=52), AutoETS(season_length=1), AutoARIMA(season_length=1)]
    started = time.time()
    forecasts = backtest(panel, models, level=LEVELS)
    assert_no_leakage(forecasts, panel)
    forecasts.to_parquet(ROOT / "data/interim/baselines_cv.parquet", index=False)
    print(f"{forecasts.shape} en {(time.time() - started) / 60:.1f} min; columnas: {list(forecasts.columns)}")


if __name__ == "__main__":
    main()
