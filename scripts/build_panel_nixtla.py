"""Extrae el panel de series elegibles a data/interim/panel_nixtla.parquet y data/interim/series_meta.parquet.

    uv run python scripts/build_panel_nixtla.py
"""

from pathlib import Path

import duckdb

from pic.forecasting.panel import build_panel, save_panel, series_metadata

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/interim"


def main() -> None:
    con = duckdb.connect(str(ROOT / "data/warehouse/pic.duckdb"), read_only=True)
    try:
        panel = build_panel(con)
        meta = series_metadata(con)
    finally:
        con.close()
    save_panel(panel, OUT / "panel_nixtla.parquet")
    meta.to_parquet(OUT / "series_meta.parquet", index=False)
    print(f"shape: {panel.shape}")
    print(f"dtypes:\n{panel.dtypes}")
    print(f"nulls:\n{panel.isna().sum()}")
    print(f"series: {panel['unique_id'].nunique()}  semanas: {panel['ds'].min().date()} a {panel['ds'].max().date()}")
    print(f"imputado: {panel['es_imputado'].mean():.2%}  y <= 0: {(panel['y'] <= 0).sum()}")


if __name__ == "__main__":
    main()
