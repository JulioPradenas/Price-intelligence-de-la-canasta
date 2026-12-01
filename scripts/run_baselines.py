"""Corre los baselines (Naive, SeasonalNaive(52), AutoETS, AutoARIMA) sobre el universo y guarda data/interim/baselines_cv.parquet.

    uv run python scripts/run_baselines.py

AutoETS y AutoARIMA van sin estacionalidad (season_length=1): con periodo 52 AutoETS tarda ~45 min y AutoARIMA es inviable en CPU local.
La estacionalidad anual la cubre SeasonalNaive(52).
"""

import os
import time
from pathlib import Path

# Un hilo de BLAS por worker: con 8 procesos y varios hilos cada uno la máquina se satura (load average 37 en 8 núcleos).
for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ[variable] = "1"

import pandas as pd  # noqa: E402
from statsforecast.models import AutoARIMA, AutoETS, Naive, SeasonalNaive  # noqa: E402

from pic.forecasting.backtest import assert_no_leakage, backtest  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LEVELS = [80, 90]


def main() -> None:
    panel = pd.read_parquet(ROOT / "data/interim/panel_nixtla.parquet")
    models = {
        "Naive": Naive(),
        "SeasonalNaive": SeasonalNaive(season_length=52),
        "AutoETS": AutoETS(season_length=1),
        "AutoARIMA": AutoARIMA(season_length=1),
    }
    parts = []
    for name, model in models.items():
        started = time.time()
        part = backtest(panel, [model], level=LEVELS)
        assert_no_leakage(part, panel)
        part.to_parquet(ROOT / f"data/interim/baseline_{name}.parquet", index=False)
        print(f"{name}: {part.shape} en {(time.time() - started) / 60:.1f} min", flush=True)
        parts.append(part)
    keys = ["unique_id", "ds", "cutoff", "y"]
    merged = parts[0]
    for part in parts[1:]:
        merged = merged.merge(part, on=keys, how="inner")
    merged.to_parquet(ROOT / "data/interim/baselines_cv.parquet", index=False)
    print(f"total: {merged.shape}", flush=True)


if __name__ == "__main__":
    main()
