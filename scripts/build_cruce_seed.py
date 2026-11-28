"""Genera dbt/pic_dbt/seeds/cruce_productos.csv: pares producto consumidor <-> producto mayorista con factor de conversión de unidades.

    uv run python scripts/build_cruce_seed.py

Reglas (docs/adr/002-cruce-productos.md):
- Solo frutas y hortalizas con el mismo nombre base en ambos lados (sin tildes ni mayúsculas) y calidad "Primera".
- El factor sale únicamente de lo que declara el texto de la unidad mayorista (`pic.crosswalk.units`); no se asumen pesos.
- Se mantienen las unidades mayoristas con al menos MIN_SHARE de las filas del producto y la misma unidad base que el consumidor.
"""

from pathlib import Path

import duckdb
import pandas as pd

from pic.crosswalk.candidates import TRAIN_START
from pic.crosswalk.units import parse_unit

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "dbt/pic_dbt/seeds/cruce_productos.csv"
MIN_SHARE = 0.02
QUALITY = "Primera"

CONSUMER_UNITS = f"""
    SELECT lower(strip_accents(trim(replace(split_part("Producto", '|', 1), chr(160), ' ')))) AS key,
           any_value(trim(replace(split_part("Producto", '|', 1), chr(160), ' '))) AS product,
           "Unidad" AS unit, count(*) AS rows
    FROM bronze.odepa_consumidor
    WHERE "Grupo" IN ('Frutas', 'Hortalizas') AND CAST("Fecha inicio" AS DATE) >= DATE '{TRAIN_START}'
      AND trim(split_part("Producto", '|', 3)) = '{QUALITY}'
    GROUP BY 1, 3
"""
WHOLESALE_UNITS = f"""
    SELECT lower(strip_accents(trim("Producto"))) AS key, any_value(trim("Producto")) AS product,
           trim("Unidad de comercializacion") AS unit, count(*) AS rows
    FROM bronze.odepa_mayorista
    WHERE CAST("Fecha" AS DATE) >= DATE '{TRAIN_START}' AND trim("Calidad") = '{QUALITY}'
    GROUP BY 1, 3
"""


def build(con: duckdb.DuckDBPyConnection, min_share: float = MIN_SHARE) -> pd.DataFrame:
    consumer = con.execute(CONSUMER_UNITS).df()
    wholesale = con.execute(WHOLESALE_UNITS).df()
    wholesale["share"] = wholesale["rows"] / wholesale.groupby("key")["rows"].transform("sum")
    records = []
    for c in consumer.itertuples():
        consumer_unit = parse_unit(c.unit)
        for w in wholesale[(wholesale["key"] == c.key) & (wholesale["share"] >= min_share)].itertuples():
            wholesale_unit = parse_unit(w.unit)
            if not wholesale_unit.convertible or wholesale_unit.base != consumer_unit.base:
                continue
            records.append(
                {
                    "producto_consumidor": c.product,
                    "unidad_consumidor": c.unit,
                    "producto_mayorista": w.product,
                    "variedad": "*",
                    "calidad": QUALITY,
                    "unidad_mayorista": w.unit,
                    "unidad_base": wholesale_unit.base,
                    "factor_a_base": round(wholesale_unit.factor, 6),
                    "fuente_factor": "texto de la unidad ODEPA"
                    if wholesale_unit.exact
                    else "punto medio del rango del texto de la unidad ODEPA",
                    "confianza": "alta" if wholesale_unit.exact else "media",
                    "filas_mayorista": int(w.rows),
                    "participacion_mayorista": round(float(w.share), 4),
                }
            )
    columns = list(records[0])
    return pd.DataFrame(records, columns=columns).sort_values(
        ["producto_consumidor", "unidad_consumidor", "filas_mayorista"], ascending=[True, True, False]
    )


def main() -> None:
    con = duckdb.connect(str(ROOT / "data/warehouse/pic.duckdb"), read_only=True)
    try:
        seed = build(con)
    finally:
        con.close()
    SEED.parent.mkdir(parents=True, exist_ok=True)
    seed.to_csv(SEED, index=False)
    print(f"pares: {len(seed)}  productos consumidor: {seed['producto_consumidor'].nunique()}")
    print(seed["confianza"].value_counts().to_string())
    print(seed.groupby("unidad_base").size().to_string())


if __name__ == "__main__":
    main()
