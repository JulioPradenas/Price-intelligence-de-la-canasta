from pathlib import Path

from dagster import AssetExecutionContext, BackfillPolicy, MaterializeResult, StaticPartitionsDefinition, asset

from pic.ingest.bronze import CONSUMIDOR_TABLE, load_year
from pic.ingest.ckan import download_resource, list_year_resources, package_show
from pic.orchestration.resources import OdepaCkanResource, WarehouseResource

FIRST_YEAR = 2008
LAST_YEAR = 2026
YEARS = [str(year) for year in range(FIRST_YEAR, LAST_YEAR + 1)]
odepa_years = StaticPartitionsDefinition(YEARS)


@asset(
    group_name="bronze",
    key_prefix=["bronze"],
    partitions_def=odepa_years,
    # DuckDB admite un solo escritor: un backfill corre todas las particiones en una sola ejecución.
    backfill_policy=BackfillPolicy.single_run(),
    description="Precios al consumidor de ODEPA, un CSV por año, cargado como texto a bronze.odepa_consumidor.",
)
def odepa_consumidor(context: AssetExecutionContext, ckan: OdepaCkanResource, warehouse: WarehouseResource) -> MaterializeResult:
    by_year = {resource.year: resource for resource in list_year_resources(package_show(ckan.package_id, base_url=ckan.base_url))}
    rows_by_year: dict[str, int] = {}
    con = warehouse.connect()
    try:
        for partition in context.partition_keys:
            resource = by_year.get(int(partition))
            if resource is None:
                raise RuntimeError(f"ODEPA no publica un recurso para {partition}")
            download = download_resource(resource, Path(ckan.raw_dir))
            rows_by_year[partition] = load_year(con, download.path, int(partition))
            context.log.info(f"{partition}: {rows_by_year[partition]} filas (sha256 {download.sha256[:12]})")
    finally:
        con.close()
    return MaterializeResult(metadata={"table": CONSUMIDOR_TABLE, "rows_by_year": rows_by_year, "total_rows": sum(rows_by_year.values())})
