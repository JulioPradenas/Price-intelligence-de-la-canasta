"""Comparación por segmento del LightGBM global contra los baselines, y criterio de champion.

    uv run python scripts/compare_segments.py [--tag tuned]

Lee data/interim/conformal_<tag>_cv.parquet (5 modelos sobre los mismos orígenes) y escribe tablas CSV en data/interim/.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from pic.forecasting.metrics import attach_observed_flag, mase_scale

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data/interim"
MODELS = ["Naive", "SeasonalNaive", "AutoETS", "AutoARIMA", "LGBM"]


def scaled_errors(forecasts: pd.DataFrame, panel: pd.DataFrame) -> pd.DataFrame:
    data = attach_observed_flag(forecasts, panel)
    data = data.merge(mase_scale(panel, data[["unique_id", "cutoff"]].drop_duplicates()), on=["unique_id", "cutoff"], how="left")
    for model in MODELS:
        data[f"e_{model}"] = np.abs(data["y"] - data[model]) / data["scale"]
    data["h"] = (data["ds"] - data["cutoff"]).dt.days // 7
    return data


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", default="tuned")
    args = parser.parse_args()
    panel = pd.read_parquet(INTERIM / "panel_nixtla.parquet")
    meta = pd.read_parquet(INTERIM / "series_meta.parquet")
    forecasts = pd.read_parquet(INTERIM / f"conformal_{args.tag}_cv.parquet")
    data = scaled_errors(forecasts, panel).merge(meta[["unique_id", "grupo", "tipo_punto"]], on="unique_id")
    error_columns = [f"e_{m}" for m in MODELS]

    by_group = data.groupby("grupo")[error_columns].mean().rename(columns=lambda c: c[2:]).round(3)
    by_group["series"] = data.groupby("grupo")["unique_id"].nunique()
    by_channel = data.groupby("tipo_punto")[error_columns].mean().rename(columns=lambda c: c[2:]).round(3)
    by_horizon = data.groupby("h")[error_columns].mean().rename(columns=lambda c: c[2:]).round(3)

    per_series = data.groupby("unique_id")[error_columns].mean()
    wins = pd.Series({f"LGBM vs {m}": float((per_series["e_LGBM"] < per_series[f"e_{m}"]).mean()) for m in MODELS[:-1]})
    wins_group = (
        per_series.join(meta.set_index("unique_id")["grupo"])
        .assign(vs_seasonal=lambda f: f["e_LGBM"] < f["e_SeasonalNaive"], vs_arima=lambda f: f["e_LGBM"] < f["e_AutoARIMA"])
        .groupby("grupo")[["vs_seasonal", "vs_arima"]]
        .mean()
        .round(3)
    )
    for name, table in [("grupo", by_group), ("canal", by_channel), ("horizonte", by_horizon), ("victorias_grupo", wins_group)]:
        table.to_csv(INTERIM / f"segmentos_{name}.csv")
    wins.to_csv(INTERIM / "segmentos_victorias.csv")
    print(
        "MASE por grupo\n",
        by_group.to_string(),
        "\n\nMASE por canal\n",
        by_channel.to_string(),
        "\n\nMASE por horizonte\n",
        by_horizon.to_string(),
    )
    print("\n% de series donde LGBM gana\n", wins.round(3).to_string(), "\n\nPor grupo\n", wins_group.to_string())


if __name__ == "__main__":
    main()
