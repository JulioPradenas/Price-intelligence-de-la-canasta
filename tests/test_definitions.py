from dagster import Definitions


def test_definitions_module_loads():
    from pic.orchestration.definitions import defs

    assert isinstance(defs, Definitions)
