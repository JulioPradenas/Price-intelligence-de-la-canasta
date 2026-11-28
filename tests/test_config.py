from pathlib import Path

import pytest

from pic.config import Settings, load_settings


def test_load_settings_defaults_to_local_duckdb_without_gcp(monkeypatch):
    monkeypatch.delenv("GCP_PROJECT", raising=False)
    monkeypatch.delenv("WAREHOUSE_PATH", raising=False)
    monkeypatch.delenv("BQ_LOCATION", raising=False)

    settings = load_settings(dotenv=False)

    assert settings == Settings(
        warehouse_path=Path("data/warehouse/pic.duckdb"),
        gcp_project=None,
        bq_location="US",
        schemas=("bronze", "silver", "gold"),
    )


def test_load_settings_respects_overrides(monkeypatch):
    monkeypatch.setenv("WAREHOUSE_PATH", "/tmp/otro.duckdb")
    monkeypatch.setenv("GCP_PROJECT", "pic-canasta-sandbox")
    monkeypatch.setenv("BQ_LOCATION", "southamerica-west1")

    settings = load_settings(dotenv=False)

    assert settings.warehouse_path == Path("/tmp/otro.duckdb")
    assert settings.gcp_project == "pic-canasta-sandbox"
    assert settings.bq_location == "southamerica-west1"


def test_publish_dataset_id_requires_gcp_project(monkeypatch):
    monkeypatch.delenv("GCP_PROJECT", raising=False)

    with pytest.raises(RuntimeError, match="GCP_PROJECT"):
        load_settings(dotenv=False).publish_dataset_id()


def test_publish_dataset_id_is_fully_qualified_gold(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT", "pic-canasta-sandbox")

    assert load_settings(dotenv=False).publish_dataset_id() == "pic-canasta-sandbox.gold"
