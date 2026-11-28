"""Genera dbt/pic_dbt/seeds/unidades.csv: unidad ODEPA (consumidor y mayorista) -> unidad base y factor, con `pic.crosswalk.units.parse_unit`.

    uv run python scripts/build_unidades_seed.py

El SQL de dbt solo hace el join con este seed; la lógica de parseo vive en Python con tests (docs/adr/002-cruce-productos.md).
"""

from pathlib import Path

import duckdb
import pandas as pd

from pic.crosswalk.units import parse_unit

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "dbt/pic_dbt/seeds/unidades.csv"

QUERY = """
    SELECT trim(replace("Unidad", chr(160), ' ')) AS unidad, 'consumidor' AS fuente, count(*) AS filas
    FROM bronze.odepa_consumidor GROUP BY 1
    UNION ALL
    SELECT trim(replace("Unidad de comercializacion", chr(160), ' ')), 'mayorista', count(*) FROM bronze.odepa_mayorista GROUP BY 1
"""


def build(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    seen = con.execute(QUERY).df()
    rows = []
    for unit, group in seen.groupby("unidad"):
        parsed = parse_unit(unit)
        rows.append(
            {
                "unidad": unit,
                "unidad_base": parsed.base or "",
                "factor_a_base": parsed.factor if parsed.convertible else None,
                "factor_exacto": parsed.exact if parsed.convertible else None,
                "en_consumidor": "consumidor" in set(group["fuente"]),
                "en_mayorista": "mayorista" in set(group["fuente"]),
            }
        )
    return pd.DataFrame(rows).sort_values("unidad").reset_index(drop=True)


def main() -> None:
    con = duckdb.connect(str(ROOT / "data/warehouse/pic.duckdb"), read_only=True)
    try:
        seed = build(con)
    finally:
        con.close()
    seed.to_csv(SEED, index=False)
    convertible = seed["unidad_base"] != ""
    print(f"unidades: {len(seed)}  convertibles: {convertible.sum()}  sin conversión: {(~convertible).sum()}")
    print(seed.loc[~convertible, "unidad"].to_string(index=False))


if __name__ == "__main__":
    main()
