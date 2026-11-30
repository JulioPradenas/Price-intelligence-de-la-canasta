from pathlib import Path

import duckdb
import pandas as pd

TABLE = "bronze.odepa_consumidor"
WEEKS_PER_YEAR = 52
TRAINING_START_YEAR = 2015
TRAINING_END_YEAR = 2025


def product_stem(name: str) -> str:
    return name.replace("|", " | ").split(" | ", 1)[0].strip()


def coverage(warehouse: Path) -> pd.DataFrame:
    with duckdb.connect(str(warehouse), read_only=True) as con:
        frame = con.execute(
            f"""
            SELECT try_cast(Anio AS INTEGER) AS anio,
                   Region AS region,
                   "Tipo de punto monitoreo" AS tipo_punto,
                   count(DISTINCT try_cast(Semana AS INTEGER)) AS semanas
            FROM {TABLE}
            WHERE try_cast(Anio AS INTEGER) IS NOT NULL
              AND try_cast(Semana AS INTEGER) IS NOT NULL
            GROUP BY 1, 2, 3
            ORDER BY 1, 2, 3
            """
        ).fetchdf()
    frame["cobertura"] = frame["semanas"] / WEEKS_PER_YEAR
    return frame


def stem_continuity(warehouse: Path) -> pd.DataFrame:
    with duckdb.connect(str(warehouse), read_only=True) as con:
        names = con.execute(
            f"""
            SELECT try_cast(Anio AS INTEGER) AS anio, Producto AS producto
            FROM {TABLE}
            WHERE try_cast(Anio AS INTEGER) IS NOT NULL
            GROUP BY 1, 2
            ORDER BY 1, 2
            """
        ).fetchdf()
    names["base"] = names["producto"].map(product_stem)
    rows = []
    previous: set[str] | None = None
    for year, group in names.groupby("anio", sort=True):
        current = set(group["base"])
        if previous is None:
            jaccard = pd.NA
            entered = 0
            left = 0
        else:
            union = current | previous
            jaccard = len(current & previous) / len(union) if union else pd.NA
            entered = len(current - previous)
            left = len(previous - current)
        rows.append(
            {
                "anio": int(year),
                "bases": len(current),
                "jaccard": jaccard,
                "entran": entered,
                "salen": left,
            }
        )
        previous = current
    return pd.DataFrame(rows)
