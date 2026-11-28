from dagster import Definitions, materialize

from pic.orchestration.assets.hello import ckan_ping


def test_definitions_module_loads():
    from pic.orchestration.definitions import defs

    assert isinstance(defs, Definitions)


def test_definitions_register_hello_asset():
    from pic.orchestration.definitions import defs

    assert defs.resolve_asset_graph().get_all_asset_keys() >= {ckan_ping.key}


def test_hello_asset_materializes_with_metadata():
    result = materialize([ckan_ping])

    assert result.success
    materialization = result.asset_materializations_for_node("ckan_ping")[0]
    assert materialization.metadata["portal"].value == "https://datos.odepa.gob.cl"
