from datetime import UTC, datetime
from pathlib import Path

import duckdb
import pandas as pd

from pic.ingest.cobertura import (
    TRAINING_END_YEAR,
    TRAINING_START_YEAR,
    WEEKS_PER_YEAR,
    coverage,
    product_stem,
    stem_continuity,
)


def test_product_stem_drops_the_variety():
    assert product_stem("Tomate|Larga vida|Primera") == "Tomate"
    assert product_stem("Tomate | Larga vida | Primera") == "Tomate"
    assert product_stem("Marraqueta") == "Marraqueta"


def test_coverage_counts_distinct_weeks_over_52(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    _warehouse(
        warehouse,
        [
            (2015, "1", "Metropolitana", "Feria libre"),
            (2015, "1", "Metropolitana", "Feria libre"),
            (2015, "2", "Metropolitana", "Feria libre"),
            (2015, "53", "Metropolitana", "Supermercado"),
            (2015, None, "Metropolitana", "Supermercado"),
        ],
    )

    frame = coverage(warehouse).sort_values("tipo_punto").reset_index(drop=True)

    assert frame["anio"].tolist() == [2015, 2015]
    feria = frame[frame["tipo_punto"] == "Feria libre"].iloc[0]
    assert feria["semanas"] == 2
    assert feria["cobertura"] == 2 / WEEKS_PER_YEAR
    super_row = frame[frame["tipo_punto"] == "Supermercado"].iloc[0]
    assert super_row["semanas"] == 1
    assert super_row["cobertura"] == 1 / WEEKS_PER_YEAR


def test_stem_continuity_compares_consecutive_years(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    _warehouse(
        warehouse,
        [
            (2015, "1", "Metropolitana", "Feria libre", "Tomate|Larga vida|Primera"),
            (2015, "2", "Metropolitana", "Feria libre", "Palta|Hass|Primera"),
            (2016, "1", "Metropolitana", "Feria libre", "Tomate | Larga vida | Segunda"),
            (2016, "2", "Metropolitana", "Feria libre", "Limón"),
        ],
    )

    frame = stem_continuity(warehouse)

    assert frame["anio"].tolist() == [2015, 2016]
    assert frame.loc[0, "bases"] == 2
    assert pd.isna(frame.loc[0, "jaccard"])
    assert frame.loc[1, "bases"] == 2
    assert frame.loc[1, "jaccard"] == 1 / 3
    assert frame.loc[1, "entran"] == 1
    assert frame.loc[1, "salen"] == 1


def test_training_window_is_the_documented_decision():
    assert (TRAINING_START_YEAR, TRAINING_END_YEAR) == (2015, 2025)
    text = (Path(__file__).parents[1] / "docs" / "adr" / "001-ventana-entrenamiento.md").read_text(encoding="utf-8")
    assert "2015" in text
    assert "2025" in text


def _warehouse(path, rows: list[tuple]) -> None:
    stamped = []
    for row in rows:
        year, week, region, tipo = row[:4]
        product = row[4] if len(row) > 4 else "Tomate"
        stamped.append((year, datetime(2026, 11, 30, tzinfo=UTC), str(year), week, product, region, tipo))
    with duckdb.connect(str(path)) as con:
        con.execute("CREATE SCHEMA bronze")
        con.execute(
            """
            CREATE TABLE bronze.odepa_consumidor (
                _source_year INTEGER,
                _ingested_at TIMESTAMPTZ,
                Anio VARCHAR,
                Semana VARCHAR,
                Producto VARCHAR,
                Region VARCHAR,
                "Tipo de punto monitoreo" VARCHAR
            )
            """
        )
        con.executemany(
            "INSERT INTO bronze.odepa_consumidor VALUES (?, ?, ?, ?, ?, ?, ?)",
            stamped,
        )
