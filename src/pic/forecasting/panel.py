"""Panel de series elegibles en el formato Nixtla (`unique_id`, `ds`, `y`) sobre una grilla semanal completa.

Las semanas sin observación se rellenan por interpolación lineal y quedan marcadas en `es_imputado`.
Los modelos necesitan una grilla regular, pero las métricas se calculan solo sobre semanas observadas.
"""

from pathlib import Path

import duckdb
import pandas as pd

PANEL_QUERY = """
    SELECT serie_id AS unique_id, semana_inicio AS ds, precio_promedio_base AS y
    FROM gold.fct_precio_semanal
    WHERE es_elegible
"""
SERIES_QUERY = """
    SELECT DISTINCT serie_id AS unique_id, region_id, region, tipo_punto, grupo, producto_base, unidad, unidad_base
    FROM gold.fct_precio_semanal
    WHERE es_elegible
"""


def complete_weekly_grid(observed: pd.DataFrame) -> pd.DataFrame:
    """Reindexa cada serie a todas las semanas entre su primera y la última del panel, e interpola los huecos."""
    observed = observed.assign(ds=pd.to_datetime(observed["ds"])).sort_values(["unique_id", "ds"])
    last_week = observed["ds"].max()
    pieces = []
    for unique_id, group in observed.groupby("unique_id", sort=True):
        grid = pd.date_range(group["ds"].min(), last_week, freq="7D")
        series = group.set_index("ds")["y"].reindex(grid)
        pieces.append(
            pd.DataFrame(
                {
                    "unique_id": unique_id,
                    "ds": grid,
                    "y": series.interpolate(method="linear", limit_direction="both").to_numpy(),
                    "es_imputado": series.isna().to_numpy(),
                }
            )
        )
    return pd.concat(pieces, ignore_index=True)


def build_panel(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return complete_weekly_grid(con.execute(PANEL_QUERY).df())


def series_metadata(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute(SERIES_QUERY).df().sort_values("unique_id").reset_index(drop=True)


def save_panel(panel: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    panel.to_parquet(path, index=False)
