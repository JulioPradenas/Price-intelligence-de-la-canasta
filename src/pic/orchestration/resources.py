from pathlib import Path

import duckdb
from dagster import ConfigurableResource

from pic.ingest.ckan import CKAN_BASE


class WarehouseResource(ConfigurableResource):
    path: str = "data/warehouse/pic.duckdb"

    def connect(self) -> duckdb.DuckDBPyConnection:
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        return duckdb.connect(self.path)


class OdepaCkanResource(ConfigurableResource):
    base_url: str = CKAN_BASE
    raw_dir: str = "data/raw"
    package_id: str = "precios-consumidor"
