import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from dagster import AssetExecutionContext, AssetKey
from dagster_dbt import DagsterDbtTranslator, DbtCliResource, DbtProject, dbt_assets

from pic.orchestration.resources import WarehouseResource

DBT_DIR = Path(__file__).resolve().parents[4] / "dbt" / "pic_dbt"

dbt_project = DbtProject(project_dir=DBT_DIR, profiles_dir=DBT_DIR)
dbt_project.prepare_if_dev()
if not dbt_project.manifest_path.exists():
    # Clon nuevo o CI: el manifest está en .gitignore, se genera con `dbt parse`.
    dbt_project.preparer.prepare(dbt_project)


class PicTranslator(DagsterDbtTranslator):
    """Las fuentes `bronze.<tabla>` de dbt son los assets de Dagster con clave [bronze, <tabla>]; modelos y seeds se agrupan por capa."""

    def get_asset_key(self, dbt_resource_props: Mapping[str, Any]) -> AssetKey:
        if dbt_resource_props["resource_type"] == "source":
            return AssetKey([dbt_resource_props["source_name"], dbt_resource_props["name"]])
        return AssetKey([dbt_resource_props["schema"], dbt_resource_props["name"]])

    def get_group_name(self, dbt_resource_props: Mapping[str, Any]) -> str | None:
        return dbt_resource_props.get("schema")


@dbt_assets(manifest=dbt_project.manifest_path, dagster_dbt_translator=PicTranslator())
def pic_dbt_assets(context: AssetExecutionContext, dbt: DbtCliResource, warehouse: WarehouseResource):
    # dbt corre con el directorio del proyecto como cwd: se le pasa el warehouse como ruta absoluta (profiles.yml lee WAREHOUSE_PATH).
    os.environ["WAREHOUSE_PATH"] = str(Path(warehouse.path).resolve())
    yield from dbt.cli(["build"], context=context).stream()


def dbt_resource() -> DbtCliResource:
    return DbtCliResource(project_dir=dbt_project)
