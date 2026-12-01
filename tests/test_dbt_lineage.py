import shutil
from pathlib import Path

from dagster import AssetKey
from dagster_dbt import DbtProject

DBT_DIR = Path(__file__).parents[1] / "dbt" / "pic_dbt"


def test_dbt_seeds_are_in_the_dagster_graph():
    from pic.orchestration.definitions import defs

    keys = defs.resolve_asset_graph().get_all_asset_keys()

    assert {
        AssetKey(["silver", "cruce_productos"]),
        AssetKey(["silver", "ponderadores_ipc"]),
        AssetKey(["silver", "mapa_odepa_ipc"]),
        AssetKey(["silver", "kvi"]),
    } <= keys


def test_bronze_assets_are_still_registered_next_to_dbt():
    from pic.orchestration.definitions import defs

    keys = defs.resolve_asset_graph().get_all_asset_keys()

    assert {AssetKey(["bronze", "odepa_consumidor"]), AssetKey(["bronze", "odepa_mayorista"])} <= keys


def test_manifest_can_be_built_from_a_clean_copy_of_the_project(tmp_path):
    copy = tmp_path / "pic_dbt"
    shutil.copytree(DBT_DIR, copy, ignore=shutil.ignore_patterns("target", "logs", "dbt_packages", ".user.yml"))
    project = DbtProject(project_dir=copy, profiles_dir=copy)

    project.preparer.prepare(project)

    assert project.manifest_path.exists()
