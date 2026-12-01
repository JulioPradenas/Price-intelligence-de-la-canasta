from datetime import UTC, datetime

import duckdb
import pytest

from pic.ingest.bronze import CONSUMIDOR_TABLE, load_year


@pytest.fixture
def con():
    connection = duckdb.connect(":memory:")
    yield connection
    connection.close()


def _write_csv(path, header: str, rows: list[str]):
    path.write_text("\n".join([header, *rows]) + "\n", encoding="utf-8-sig")
    return path


def test_load_year_adds_lineage_columns_and_keeps_everything_as_text(con, tmp_path):
    csv = _write_csv(
        tmp_path / "2026.csv",
        '"Anio","Producto","Precio promedio"',
        ['"2026","Tomate","1500,000000"', '"2026","Palta","4200,500000"'],
    )
    at = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)

    loaded = load_year(con, csv, 2026, ingested_at=at)

    assert loaded == 2
    columns = dict(con.execute(f"DESCRIBE {CONSUMIDOR_TABLE}").fetchall()[i][:2] for i in range(5))
    assert columns["Precio promedio"] == "VARCHAR"
    assert columns["_source_year"] == "INTEGER"
    row = con.execute(f'SELECT "Producto", "Precio promedio", _source_year, _ingested_at FROM {CONSUMIDOR_TABLE} ORDER BY 1').fetchone()
    assert row[:3] == ("Palta", "4200,500000", 2026)
    assert row[3] == at


def test_reloading_a_year_replaces_its_rows_without_duplicates_or_touching_other_years(con, tmp_path):
    header = '"Anio","Producto"'
    load_year(con, _write_csv(tmp_path / "a.csv", header, ['"2025","Tomate"']), 2025)
    first = _write_csv(tmp_path / "b.csv", header, ['"2026","Tomate"', '"2026","Palta"'])
    load_year(con, first, 2026)

    loaded = load_year(con, first, 2026)

    assert loaded == 2
    counts = dict(con.execute(f"SELECT _source_year, count(*) FROM {CONSUMIDOR_TABLE} GROUP BY 1").fetchall())
    assert counts == {2025: 1, 2026: 2}


def test_reloading_with_fewer_rows_drops_rows_no_longer_published(con, tmp_path):
    header = '"Anio","Producto"'
    load_year(con, _write_csv(tmp_path / "a.csv", header, ['"2026","Tomate"', '"2026","Palta"']), 2026)

    load_year(con, _write_csv(tmp_path / "b.csv", header, ['"2026","Tomate"']), 2026)

    assert con.execute(f"SELECT count(*) FROM {CONSUMIDOR_TABLE}").fetchone()[0] == 1


def test_schema_change_between_years_adds_missing_columns_and_leaves_nulls(con, tmp_path):
    load_year(con, _write_csv(tmp_path / "old.csv", '"Anio","Producto"', ['"2008","Tomate"']), 2008)

    load_year(con, _write_csv(tmp_path / "new.csv", '"Anio","Producto","Sector"', ['"2026","Palta","La Serena"']), 2026)

    rows = dict(con.execute(f'SELECT _source_year, "Sector" FROM {CONSUMIDOR_TABLE}').fetchall())
    assert rows == {2008: None, 2026: "La Serena"}


def test_failed_load_rolls_back_and_keeps_previous_data(con, tmp_path):
    header = '"Anio","Producto"'
    good = _write_csv(tmp_path / "a.csv", header, ['"2026","Tomate"'])
    load_year(con, good, 2026)

    with pytest.raises(duckdb.Error):
        load_year(con, tmp_path / "no-existe.csv", 2026)

    assert con.execute(f"SELECT count(*) FROM {CONSUMIDOR_TABLE}").fetchone()[0] == 1
