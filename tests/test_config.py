import pytest

from pic.config import Settings, load_settings


def test_load_settings_reads_project_and_default_datasets(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT", "pic-canasta-dev")
    monkeypatch.delenv("BQ_LOCATION", raising=False)

    settings = load_settings(dotenv=False)

    assert settings == Settings(
        gcp_project="pic-canasta-dev",
        bq_location="southamerica-west1",
        datasets=("bronze", "silver", "gold"),
    )


def test_load_settings_respects_location_override(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT", "pic-canasta-dev")
    monkeypatch.setenv("BQ_LOCATION", "US")

    assert load_settings(dotenv=False).bq_location == "US"


def test_load_settings_fails_fast_without_project(monkeypatch):
    monkeypatch.delenv("GCP_PROJECT", raising=False)

    with pytest.raises(RuntimeError, match="GCP_PROJECT"):
        load_settings(dotenv=False)


def test_dataset_ids_are_fully_qualified(monkeypatch):
    monkeypatch.setenv("GCP_PROJECT", "pic-canasta-dev")

    assert load_settings(dotenv=False).dataset_id("bronze") == "pic-canasta-dev.bronze"
