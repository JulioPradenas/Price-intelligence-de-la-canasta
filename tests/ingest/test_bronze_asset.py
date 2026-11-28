import duckdb
import pytest
from dagster import materialize

from pic.orchestration.assets.bronze import YEARS, odepa_consumidor, odepa_mayorista
from pic.orchestration.resources import OdepaCkanResource, WarehouseResource


@pytest.fixture
def resources(ckan_server, tmp_path):
    base, state = ckan_server
    for resource in state["package"]["result"]["resources"]:
        resource["url"] = f"{base}/resource/ok.csv"
    return {
        "ckan": OdepaCkanResource(base_url=base, raw_dir=str(tmp_path / "raw")),
        "warehouse": WarehouseResource(path=str(tmp_path / "wh" / "pic.duckdb")),
    }, tmp_path / "wh" / "pic.duckdb"


def _counts(db_path) -> dict[int, int]:
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        return dict(con.execute("SELECT _source_year, count(*) FROM bronze.odepa_consumidor GROUP BY 1").fetchall())
    finally:
        con.close()


def test_partitions_cover_2008_to_2026():
    assert YEARS == [str(y) for y in range(2008, 2027)]
    assert len(YEARS) == 19


def test_materializing_a_partition_loads_bronze_and_reports_rows(resources):
    res, db_path = resources

    result = materialize([odepa_consumidor], partition_key="2026", resources=res)

    assert result.success
    assert _counts(db_path) == {2026: 2}
    metadata = result.asset_materializations_for_node("bronze__odepa_consumidor")[0].metadata
    assert metadata["total_rows"].value == 2


def test_rematerializing_a_year_does_not_duplicate_rows(resources):
    res, db_path = resources

    materialize([odepa_consumidor], partition_key="2025", resources=res)
    materialize([odepa_consumidor], partition_key="2026", resources=res)
    materialize([odepa_consumidor], partition_key="2026", resources=res)

    assert _counts(db_path) == {2025: 2, 2026: 2}


def test_mayorista_asset_loads_its_own_table_and_raw_file(resources, tmp_path):
    res, db_path = resources

    result = materialize([odepa_mayorista], partition_key="2026", resources=res)

    assert result.success
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        assert con.execute("SELECT count(*) FROM bronze.odepa_mayorista WHERE _source_year = 2026").fetchone()[0] == 2
    finally:
        con.close()
    assert (tmp_path / "raw" / "odepa_mayorista_2026.csv").exists()


def test_year_not_published_by_odepa_fails_the_run(resources):
    res, _ = resources

    result = materialize([odepa_consumidor], partition_key="2010", resources=res, raise_on_error=False)

    assert not result.success
