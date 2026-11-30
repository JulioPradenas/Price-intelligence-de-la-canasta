from datetime import UTC, datetime
from pathlib import Path

import duckdb

from pic.ingest.candidatos import candidate_name, candidates

TABLE = Path(__file__).parents[1] / "docs" / "cruce-candidatos.csv"
NOTE = Path(__file__).parents[1] / "docs" / "cruce-candidatos.md"


def test_candidate_name_drops_variety_and_olive_grade():
    assert candidate_name("Tomate|Larga vida|Primera") == "Tomate"
    assert candidate_name("Tomate | Larga vida | Primera") == "Tomate"
    assert candidate_name("Aceituna Amarga (extra)") == "Aceituna"
    assert candidate_name("Arándano (blue)") == "Arándano (blue)"


def test_candidates_collapse_units_and_olive_grades(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    _warehouse(warehouse)

    frame = candidates(warehouse)

    aceituna = frame[(frame["lado"] == "consumidor") & (frame["producto"] == "Aceituna")].iloc[0]
    assert aceituna["filas"] == 3
    assert aceituna["n_unidades"] == 1
    tomate = frame[(frame["lado"] == "mayorista") & (frame["producto"] == "Tomate")].iloc[0]
    assert tomate["unidad_modal"] == "$/caja 18 kilos"
    assert tomate["n_unidades"] == 2
    assert tomate["filas"] == 5
    assert set(frame["lado"]) == {"consumidor", "mayorista"}


def test_committed_candidate_table_matches_the_note():
    import pandas as pd

    frame = pd.read_csv(TABLE)
    consumer = frame[frame["lado"] == "consumidor"]
    wholesale = frame[frame["lado"] == "mayorista"]
    assert len(consumer) == 48
    assert len(wholesale) == 86
    assert (consumer["grupo"] == "Frutas").sum() == 22
    assert (consumer["grupo"] == "Hortalizas").sum() == 26
    assert (wholesale["grupo"] == "Frutas").sum() == 38
    assert (wholesale["grupo"] == "Hortalizas").sum() == 48
    both = set(consumer["producto"]) & set(wholesale["producto"])
    assert len(both) == 47
    assert set(consumer["producto"]) - set(wholesale["producto"]) == {"Aceituna"}
    text = NOTE.read_text(encoding="utf-8")
    assert "48" in text
    assert "86" in text
    assert "47" in text


def _warehouse(path) -> None:
    stamp = datetime(2026, 11, 30, tzinfo=UTC)
    with duckdb.connect(str(path)) as con:
        con.execute("CREATE SCHEMA bronze")
        con.execute(
            """
            CREATE TABLE bronze.odepa_consumidor (
                _ingested_at TIMESTAMPTZ,
                Grupo VARCHAR,
                Producto VARCHAR,
                Unidad VARCHAR
            )
            """
        )
        con.execute(
            """
            CREATE TABLE bronze.odepa_mayorista (
                _ingested_at TIMESTAMPTZ,
                Subsector VARCHAR,
                Producto VARCHAR,
                "Unidad de comercializacion" VARCHAR
            )
            """
        )
        con.executemany(
            "INSERT INTO bronze.odepa_consumidor VALUES (?, ?, ?, ?)",
            [
                (stamp, "Frutas", "Aceituna Amarga (extra)", "$/kilo"),
                (stamp, "Frutas", "Aceituna Negra (primera)", "$/kilo"),
                (stamp, "Frutas", "Aceituna | extra", "$/kilo"),
                (stamp, "Frutas", "Tomate|Larga vida|Primera", "$/kilo"),
                (stamp, "Pan", "Marraqueta", "$/unidad"),
            ],
        )
        con.executemany(
            'INSERT INTO bronze.odepa_mayorista VALUES (?, ?, ?, ?)',
            [
                (stamp, "Hortalizas y tubérculos", "Tomate", "$/caja 18 kilos"),
                (stamp, "Hortalizas y tubérculos", "Tomate", "$/caja 18 kilos"),
                (stamp, "Hortalizas y tubérculos", "Tomate", "$/caja 18 kilos"),
                (stamp, "Hortalizas y tubérculos", "Tomate", "$/kilo"),
                (stamp, "Hortalizas y tubérculos", "Tomate", "$/kilo"),
                (stamp, "Frutas", "Limón", "$/malla"),
            ],
        )
