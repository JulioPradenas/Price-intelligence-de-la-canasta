"""Correlación del índice de canasta (gold.fct_indice_canasta, nacional) con el IPC general de mindicador.

    uv run python scripts/corr_indice_ipc.py

mindicador solo trae la variación mensual del IPC general (no el subíndice de alimentos) y llega hasta dic-2025.
"""

from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def correlations(con: duckdb.DuckDBPyConnection) -> dict[str, float]:
    index = (
        con.execute(
            """
        SELECT CAST(date_trunc('month', semana_inicio + 3) AS DATE) AS month, avg(indice) AS value
        FROM (SELECT DISTINCT semana_inicio, indice FROM gold.fct_indice_canasta WHERE ambito = 'nacional') GROUP BY 1 ORDER BY 1
        """
        )
        .df()
        .set_index("month")["value"]
    )
    cpi = (
        con.execute(
            """
        SELECT CAST(date_trunc('month', CAST(fecha AS DATE)) AS DATE) AS month, CAST(valor AS DOUBLE) AS value
        FROM bronze.indicadores WHERE codigo = 'ipc'
        """
        )
        .df()
        .set_index("month")["value"]
        .sort_index()
    )
    frame = pd.DataFrame({"index": index}).join(cpi.rename("cpi_mom"), how="inner")
    cumulative = (1 + frame["cpi_mom"] / 100).cumprod()
    frame["index_mom"] = frame["index"].pct_change() * 100
    frame["index_yoy"] = (frame["index"] / frame["index"].shift(12) - 1) * 100
    frame["cpi_yoy"] = (cumulative / cumulative.shift(12) - 1) * 100
    clean = frame.dropna()
    recent = clean[clean.index >= "2022-01-01"]
    return {
        "meses": float(len(clean)),
        "mensual": clean["index_mom"].corr(clean["cpi_mom"]),
        "interanual": clean["index_yoy"].corr(clean["cpi_yoy"]),
        "mensual_2022_en_adelante": recent["index_mom"].corr(recent["cpi_mom"]),
        "interanual_2022_en_adelante": recent["index_yoy"].corr(recent["cpi_yoy"]),
        "interanual_medio_indice_pct": clean["index_yoy"].mean(),
        "interanual_medio_ipc_pct": clean["cpi_yoy"].mean(),
    }


if __name__ == "__main__":
    connection = duckdb.connect(str(ROOT / "data/warehouse/pic.duckdb"), read_only=True)
    try:
        for name, value in correlations(connection).items():
            print(f"{name}: {value:.3f}")
    finally:
        connection.close()
