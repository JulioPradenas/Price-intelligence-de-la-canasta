"""Construye data/interim/model_frame.parquet (panel en log + features) y exog_futuro.parquet para el pronóstico fuera de muestra.

uv run python scripts/build_model_frame.py
"""

from pathlib import Path

import duckdb
import pandas as pd

from pic.forecasting.features import EXOG_COLUMNS, EXOG_LAG, build_exog, build_model_frame

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data/interim"


def main() -> None:
    panel = pd.read_parquet(INTERIM / "panel_nixtla.parquet")
    meta = pd.read_parquet(INTERIM / "series_meta.parquet")
    last_week = panel["ds"].max()
    con = duckdb.connect(str(ROOT / "data/warehouse/pic.duckdb"), read_only=True)
    try:
        exog = build_exog(con, meta, last_week)
    finally:
        con.close()
    frame = build_model_frame(panel, meta, exog)
    frame.to_parquet(INTERIM / "model_frame.parquet", index=False)
    exog[exog["ds"] > last_week].to_parquet(INTERIM / "exog_futuro.parquet", index=False)
    print(f"shape: {frame.shape}  series: {frame['unique_id'].nunique()}  semanas: {frame['ds'].min().date()} a {last_week.date()}")
    print("nulos por covariable (% de filas):")
    print((frame[EXOG_COLUMNS].isna().mean() * 100).round(2).to_string())
    future = exog[exog["ds"] > last_week]
    print(f"exog futuro: {future.shape}, nulos de calendario y dólar: {future[['dias_feriado', 'log_dolar_lag']].isna().sum().to_dict()}")
    print(f"rezago de covariables externas: {EXOG_LAG} semanas")


if __name__ == "__main__":
    main()
