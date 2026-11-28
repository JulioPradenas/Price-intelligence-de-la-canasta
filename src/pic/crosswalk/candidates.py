import duckdb
import pandas as pd

TRAIN_START = "2014-07-21"  # docs/adr/001-ventana-entrenamiento.md

_CONSUMER = f"""
    SELECT trim(replace(split_part("Producto", '|', 1), chr(160), ' ')) AS base,
           trim(split_part("Producto", '|', 2)) AS variety,
           trim(split_part("Producto", '|', 3)) AS quality,
           "Unidad" AS unit
    FROM bronze.odepa_consumidor
    WHERE "Grupo" IN ('Frutas', 'Hortalizas') AND CAST("Fecha inicio" AS DATE) >= DATE '{TRAIN_START}'
"""
_WHOLESALE = f"""
    SELECT trim("Producto") AS base,
           trim("Variedad / Tipo") AS variety,
           trim("Calidad") AS quality,
           trim("Unidad de comercializacion") AS unit
    FROM bronze.odepa_mayorista
    WHERE CAST("Fecha" AS DATE) >= DATE '{TRAIN_START}'
"""


def _side(con: duckdb.DuckDBPyConnection, query: str, prefix: str) -> pd.DataFrame:
    return con.execute(
        f"""
        SELECT lower(strip_accents(base)) AS key,
               any_value(base) AS {prefix}_product,
               count(*) AS {prefix}_rows,
               count(DISTINCT variety) AS {prefix}_varieties,
               count(DISTINCT quality) AS {prefix}_qualities,
               string_agg(DISTINCT unit, ' ; ' ORDER BY unit) AS {prefix}_units
        FROM ({query})
        GROUP BY 1
        """
    ).df()


def build_candidates(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Productos de frutas y hortalizas de ambos lados, unidos por nombre base normalizado (sin tildes ni mayúsculas)."""
    consumer, wholesale = _side(con, _CONSUMER, "consumer"), _side(con, _WHOLESALE, "wholesale")
    merged = consumer.merge(wholesale, on="key", how="outer", indicator=True)
    merged["match"] = merged["_merge"].map({"both": "both", "left_only": "consumer_only", "right_only": "wholesale_only"})
    return merged.drop(columns="_merge").sort_values(["match", "consumer_rows"], ascending=[True, False]).reset_index(drop=True)
