from datetime import UTC, datetime
from pathlib import Path

import duckdb
import pytest
from dagster import materialize

from pic.ingest.odepa_consumidor import DownloadResult
from pic.orchestration.assets.odepa_consumidor import CONSUMIDOR_YEARS, counts_by_year, load_consumidor_year, odepa_consumidor

HEADER = '"Anio","Producto","Precio promedio"\n'


def _csv(path: Path, body: str) -> Path:
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def test_partitions_are_one_per_year_from_2008_through_2026():
    assert odepa_consumidor.partitions_def.get_partition_keys() == CONSUMIDOR_YEARS
    assert CONSUMIDOR_YEARS == [str(year) for year in range(2008, 2027)]
    assert len(CONSUMIDOR_YEARS) == 19


def test_load_replaces_a_year_and_keeps_the_other(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    first = _csv(tmp_path / "a.csv", "2008,Papa,100\n2008,Limon,200\n")
    second = _csv(tmp_path / "b.csv", "2009,Papa,300\n")
    again = _csv(tmp_path / "a2.csv", "2008,Papa,150\n")
    first_stamp = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)
    second_stamp = datetime(2026, 11, 30, 13, 0, tzinfo=UTC)

    assert load_consumidor_year(first, 2008, warehouse, ingested_at=first_stamp) == 2
    assert load_consumidor_year(second, 2009, warehouse, ingested_at=first_stamp) == 1
    assert load_consumidor_year(again, 2008, warehouse, ingested_at=second_stamp) == 1

    assert counts_by_year(warehouse) == {2008: 1, 2009: 1}
    with duckdb.connect(str(warehouse), read_only=True) as con:
        rows = con.execute(
            """
            SELECT _source_year, Producto, "Precio promedio", _ingested_at
            FROM bronze.odepa_consumidor
            ORDER BY _source_year, Producto
            """
        ).fetchall()
    assert rows[0][0:3] == (2008, "Papa", "150")
    assert rows[0][3] == second_stamp
    assert rows[1][0:3] == (2009, "Papa", "300")


def test_load_adds_a_column_that_only_one_year_has(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    base = tmp_path / "2008.csv"
    base.write_text('"Anio","Producto"\n2008,Papa\n', encoding="utf-8")
    wider = tmp_path / "2009.csv"
    wider.write_text('"Anio","Producto","Sector"\n2009,Limon,La Serena\n', encoding="utf-8")

    load_consumidor_year(base, 2008, warehouse)
    load_consumidor_year(wider, 2009, warehouse)

    with duckdb.connect(str(warehouse), read_only=True) as con:
        rows = con.execute('SELECT _source_year, Producto, Sector FROM bronze.odepa_consumidor ORDER BY 1').fetchall()
    assert rows == [(2008, "Papa", None), (2009, "Limon", "La Serena")]


def test_load_rejects_an_empty_csv_without_wiping_the_year(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    good = _csv(tmp_path / "good.csv", "2008,Papa,100\n")
    empty = _csv(tmp_path / "empty.csv", "")
    load_consumidor_year(good, 2008, warehouse)

    with pytest.raises(RuntimeError, match="no trae filas"):
        load_consumidor_year(empty, 2008, warehouse)

    assert counts_by_year(warehouse) == {2008: 1}


def test_load_rejects_unsafe_column_names(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    bad = tmp_path / "bad.csv"
    bad.write_text('"Anio","Producto""; DROP"\n2008,Papa\n', encoding="utf-8")

    with pytest.raises(ValueError, match="columna no permitida"):
        load_consumidor_year(bad, 2008, warehouse)

    assert not warehouse.exists() or counts_by_year(warehouse) == {}


def test_asset_materializes_one_partition_from_a_local_csv(tmp_path, monkeypatch):
    csv_path = _csv(tmp_path / "precio_consumidor_2010.csv", "2010,Tomate,500\n2010,Palta,900\n")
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

    monkeypatch.setattr("pic.orchestration.assets.odepa_consumidor.download_consumidor_year", fake_download)

    result = materialize([odepa_consumidor], partition_key="2010")

    assert result.success
    assert counts_by_year(warehouse) == {2010: 2}
    materialization = result.asset_materializations_for_node("odepa_consumidor")[0]
    assert materialization.metadata["rows"].value == 2
    assert materialization.metadata["year"].value == 2010
