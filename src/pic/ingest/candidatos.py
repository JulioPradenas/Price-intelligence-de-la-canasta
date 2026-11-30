from pathlib import Path

import duckdb
import pandas as pd

CONSUMER = "bronze.odepa_consumidor"
WHOLESALE = "bronze.odepa_mayorista"
CONSUMER_GROUPS = ("Frutas", "Hortalizas")


def candidate_name(producto: str) -> str:
    stem = producto.replace("|", " | ").split(" | ", 1)[0].strip()
    if stem.startswith("Aceituna "):
        return "Aceituna"
    return stem


def candidates(warehouse: Path) -> pd.DataFrame:
    with duckdb.connect(str(warehouse), read_only=True) as con:
        consumer = con.execute(
            f"""
            SELECT Grupo AS grupo,
                   trim(split_part(replace(Producto, '|', ' | '), ' | ', 1)) AS producto,
                   Unidad AS unidad,
                   count(*) AS filas
            FROM {CONSUMER}
            WHERE Grupo IN ('Frutas', 'Hortalizas')
            GROUP BY 1, 2, 3
            """
        ).fetchdf()
        wholesale = con.execute(
            f"""
            SELECT CASE Subsector
                       WHEN 'Frutas' THEN 'Frutas'
                       WHEN 'Hortalizas y tubérculos' THEN 'Hortalizas'
                   END AS grupo,
                   Producto AS producto,
                   "Unidad de comercializacion" AS unidad,
                   count(*) AS filas
            FROM {WHOLESALE}
            WHERE Subsector IN ('Frutas', 'Hortalizas y tubérculos')
            GROUP BY 1, 2, 3
            """
        ).fetchdf()
    consumer["producto"] = consumer["producto"].map(candidate_name)
    consumer.insert(0, "lado", "consumidor")
    wholesale.insert(0, "lado", "mayorista")
    return _collapse(pd.concat([consumer, wholesale], ignore_index=True))


def _collapse(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    grouped = frame.groupby(["lado", "grupo", "producto"], sort=True)
    for (lado, grupo, producto), part in grouped:
        by_unit = part.groupby("unidad", as_index=False)["filas"].sum()
        ordered = by_unit.sort_values(["filas", "unidad"], ascending=[False, True])
        units = ordered["unidad"].tolist()
        rows.append(
            {
                "lado": lado,
                "grupo": grupo,
                "producto": producto,
                "unidad_modal": units[0],
                "n_unidades": len(units),
                "unidades": " | ".join(units),
                "filas": int(ordered["filas"].sum()),
            }
        )
    return pd.DataFrame(rows)
