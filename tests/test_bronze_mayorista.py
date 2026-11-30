from datetime import UTC, datetime
from pathlib import Path

import duckdb
import pytest
from dagster import materialize

from pic.ingest.odepa_mayorista import DownloadResult
from pic.orchestration.assets.odepa_mayorista import MAYORISTA_YEARS, counts_by_year, load_mayorista_year, odepa_mayorista

HEADER = '"Fecha","Producto","Variedad / Tipo","Precio promedio"\n'


def _csv(path: Path, body: str) -> Path:
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def test_partitions_are_one_per_year_from_1994_through_2026():
    assert odepa_mayorista.partitions_def.get_partition_keys() == MAYORISTA_YEARS
    assert MAYORISTA_YEARS == [str(year) for year in range(1994, 2027)]
    assert len(MAYORISTA_YEARS) == 33


def test_load_replaces_a_year_and_keeps_the_other(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    first = _csv(tmp_path / "a.csv", "1994-01-03,Tomate,Larga vida,100\n1994-01-04,Limon,Sutil,200\n")
    second = _csv(tmp_path / "b.csv", "1995-01-02,Papa,Sin especificar,300\n")
    again = _csv(tmp_path / "a2.csv", "1994-01-03,Tomate,Larga vida,150\n")
    first_stamp = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)
    second_stamp = datetime(2026, 11, 30, 13, 0, tzinfo=UTC)

    assert load_mayorista_year(first, 1994, warehouse, ingested_at=first_stamp) == 2
    assert load_mayorista_year(second, 1995, warehouse, ingested_at=first_stamp) == 1
    assert load_mayorista_year(again, 1994, warehouse, ingested_at=second_stamp) == 1

    assert counts_by_year(warehouse) == {1994: 1, 1995: 1}
    with duckdb.connect(str(warehouse), read_only=True) as con:
        rows = con.execute(
            """
            SELECT _source_year, Producto, "Variedad / Tipo", "Precio promedio", _ingested_at
            FROM bronze.odepa_mayorista
            ORDER BY _source_year, Producto
            """
        ).fetchall()
    assert rows[0][0:4] == (1994, "Tomate", "Larga vida", "150")
    assert rows[0][4] == second_stamp
    assert rows[1][0:4] == (1995, "Papa", "Sin especificar", "300")
    with duckdb.connect(str(warehouse), read_only=True) as con:
        leftover = con.execute("SELECT view_name FROM duckdb_views() WHERE view_name = '_csv'").fetchall()
    assert leftover == []


def test_load_adds_a_column_that_only_one_year_has(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    base = tmp_path / "1994.csv"
    base.write_text('"Fecha","Producto"\n1994-01-03,Tomate\n', encoding="utf-8")
    wider = tmp_path / "1995.csv"
    wider.write_text('"Fecha","Producto","Origen"\n1995-01-02,Limon,Quillota\n', encoding="utf-8")

    load_mayorista_year(base, 1994, warehouse)
    load_mayorista_year(wider, 1995, warehouse)

    with duckdb.connect(str(warehouse), read_only=True) as con:
        rows = con.execute("SELECT _source_year, Producto, Origen FROM bronze.odepa_mayorista ORDER BY 1").fetchall()
    assert rows == [(1994, "Tomate", None), (1995, "Limon", "Quillota")]


def test_load_rejects_an_empty_csv_without_wiping_the_year(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    good = _csv(tmp_path / "good.csv", "1994-01-03,Tomate,Larga vida,100\n")
    empty = _csv(tmp_path / "empty.csv", "")
    load_mayorista_year(good, 1994, warehouse)

    with pytest.raises(RuntimeError, match="no trae filas"):
        load_mayorista_year(empty, 1994, warehouse)

    assert counts_by_year(warehouse) == {1994: 1}


def test_load_rejects_unsafe_column_names(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    bad = tmp_path / "bad.csv"
    bad.write_text('"Fecha","Producto""; DROP"\n1994-01-03,Tomate\n', encoding="utf-8")

    with pytest.raises(ValueError, match="columna no permitida"):
        load_mayorista_year(bad, 1994, warehouse)

    assert not warehouse.exists() or counts_by_year(warehouse) == {}


def test_asset_materializes_one_partition_from_a_local_csv(tmp_path, monkeypatch):
    csv_path = _csv(tmp_path / "precio_mayorista_fruta-hortaliza_2010.csv", "2010-03-01,Palta,Hass,900\n2010-03-02,Tomate,Larga vida,500\n")
    warehouse = tmp_path / "warehouse" / "pic.duckdb"
    monkeypatch.setenv("WAREHOUSE_PATH", str(warehouse))

    def fake_download(year, **kwargs):
        assert year == 2010
        return DownloadResult(
            year=year,
            path=csv_path,
            checksum_path=csv_path.with_name(csv_path.name + ".sha256"),
            sha256="abc",
            nbytes=csv_path.stat().st_size,
        )

    monkeypatch.setattr("pic.orchestration.assets.odepa_mayorista.download_mayorista_year", fake_download)

    result = materialize([odepa_mayorista], partition_key="2010")

    assert result.success
    assert counts_by_year(warehouse) == {2010: 2}
    materialization = result.asset_materializations_for_node("odepa_mayorista")[0]
    assert materialization.metadata["rows"].value == 2
    assert materialization.metadata["year"].value == 2010
