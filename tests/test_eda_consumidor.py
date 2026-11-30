from datetime import UTC, datetime

import duckdb

from pic.ingest.eda_consumidor import (
    cardinality_by_year,
    column_changes,
    columns_whose_fill_changes,
    logical_dtypes,
    nulls_by_year,
    read_csv_headers,
    schema_by_year,
)


def _csv(directory, year: int, header: str, body: str) -> None:
    path = directory / f"precio_consumidor_{year}.csv"
    path.write_text(header + "\n" + body, encoding="utf-8-sig")


def _warehouse(path, rows: list[tuple]) -> None:
    with duckdb.connect(str(path)) as con:
        con.execute("CREATE SCHEMA bronze")
        con.execute(
            """
            CREATE TABLE bronze.odepa_consumidor (
                _source_year INTEGER,
                _ingested_at TIMESTAMPTZ,
                Anio VARCHAR,
                Producto VARCHAR,
                Region VARCHAR,
                "Tipo de punto monitoreo" VARCHAR,
                "Precio minimo" VARCHAR,
                "Precio promedio" VARCHAR
            )
            """
        )
        con.executemany(
            """
            INSERT INTO bronze.odepa_consumidor VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )


def test_column_changes_detects_added_removed_and_reorder():
    headers = {
        2008: ("Anio", "Producto"),
        2009: ("Anio", "Producto", "Region"),
        2010: ("Anio", "Producto"),
        2011: ("Producto", "Anio"),
    }

    changes = column_changes(headers)

    assert [(change.year, change.added, change.removed, change.reordered) for change in changes] == [
        (2009, ("Region",), (), False),
        (2010, (), ("Region",), False),
        (2011, (), (), True),
    ]


def test_identical_headers_have_no_column_changes(tmp_path):
    header = "Anio,Producto,Region"
    _csv(tmp_path, 2008, header, "2008,Papa,Metropolitana")
    _csv(tmp_path, 2009, header, "2009,Limon,Valparaíso")

    headers = read_csv_headers(tmp_path)

    assert headers == {2008: ("Anio", "Producto", "Region"), 2009: ("Anio", "Producto", "Region")}
    assert column_changes(headers) == []


def test_schema_nulls_and_cardinality(tmp_path):
    header = '"Anio","Producto","Region","Tipo de punto monitoreo","Precio minimo","Precio promedio"'
    _csv(tmp_path, 2008, header, "2008,Papa,Coquimbo,Feria,,100,000000")
    _csv(tmp_path, 2009, header, "2009,Limon,Valparaíso,Supermercado,200,300,000000")
    warehouse = tmp_path / "pic.duckdb"
    stamp = datetime(2026, 11, 30, tzinfo=UTC)
    _warehouse(
        warehouse,
        [
            (2008, stamp, "2008", "Papa", "Coquimbo", "Feria", None, "100,000000"),
            (2008, stamp, "2008", "Limon", "Coquimbo", "Feria", None, "120,000000"),
            (2009, stamp, "2009", "Papa", "Valparaíso", "Supermercado", "200", "300,000000"),
        ],
    )

    schema = schema_by_year(warehouse, tmp_path)
    assert schema["anio"].tolist() == [2008, 2009]
    assert schema.loc[schema["anio"] == 2008, "columnas_todo_nulo"].item() == "Precio minimo"
    assert schema.loc[schema["anio"] == 2009, "columnas_todo_nulo"].item() == ""
    assert schema["n_columnas"].tolist() == [6, 6]

    nulls = nulls_by_year(warehouse)
    precio = nulls[nulls["columna"] == "Precio minimo"]
    assert columns_whose_fill_changes(nulls) == ["Precio minimo"]
    assert precio.loc[precio["anio"] == 2008, "nulos"].item() == 2
    assert precio.loc[precio["anio"] == 2009, "nulos"].item() == 0

    cards = cardinality_by_year(warehouse)
    assert cards.loc[cards["anio"] == 2008, "productos"].item() == 2
    assert cards.loc[cards["anio"] == 2008, "regiones"].item() == 1
    assert cards.loc[cards["anio"] == 2009, "tipos_punto"].item() == 1

    logical = logical_dtypes(warehouse).set_index("columna")
    assert logical.loc["Anio", "dtype_logico"] == "entero"
    assert logical.loc["Precio promedio", "dtype_logico"] == "decimal_coma"
    assert logical.loc["Producto", "dtype_logico"] == "texto"
    assert logical.loc["Precio minimo", "dtype_almacenado"] == "VARCHAR"
