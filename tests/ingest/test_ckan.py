import hashlib

import pytest
import requests

from pic.ingest.ckan import CkanError, Resource, download_resource, list_year_resources, package_show


def test_list_year_resources_parses_real_names_and_sorts_by_year(real_package):
    resources = list_year_resources(real_package)

    assert [r.year for r in resources] == [2008, 2025, 2026]
    assert resources[-1].resource_id == "9f885df4-afeb-4b75-8bab-9334f79db00f"
    assert resources[-1].size == 54401903


def test_list_year_resources_rejects_resource_without_year_in_name(real_package):
    real_package["result"]["resources"][0]["name"] = "Diccionario de datos"

    with pytest.raises(ValueError, match="Diccionario de datos"):
        list_year_resources(real_package)


def test_list_year_resources_rejects_duplicate_years(real_package):
    real_package["result"]["resources"].append(dict(real_package["result"]["resources"][0]))

    with pytest.raises(ValueError, match="duplicad"):
        list_year_resources(real_package)


def test_package_show_returns_ckan_payload_over_http(ckan_server):
    base, _ = ckan_server

    package = package_show("precios-consumidor", base_url=base)

    assert package["success"] is True
    assert len(package["result"]["resources"]) == 3


def test_package_show_raises_when_ckan_reports_failure(ckan_server):
    base, state = ckan_server
    state["package"] = {"success": False, "error": {"message": "Not found"}}

    with pytest.raises(CkanError, match="precios-consumidor"):
        package_show("precios-consumidor", base_url=base)


def test_download_resource_writes_file_and_matching_checksum(ckan_server, tmp_path):
    base, _ = ckan_server
    resource = Resource(year=2026, resource_id="abc", url=f"{base}/resource/ok.csv", size=None, last_modified="2026-11-27")

    result = download_resource(resource, tmp_path)

    assert result.path == tmp_path / "odepa_consumidor_2026.csv"
    assert result.sha256 == hashlib.sha256(result.path.read_bytes()).hexdigest()
    assert (tmp_path / "odepa_consumidor_2026.csv.sha256").read_text().split()[0] == result.sha256
    assert result.bytes == result.path.stat().st_size


def test_download_resource_leaves_no_partial_file_on_http_error(ckan_server, tmp_path):
    base, _ = ckan_server
    resource = Resource(year=2025, resource_id="abc", url=f"{base}/resource/broken.csv", size=None, last_modified="2026-11-27")

    with pytest.raises(CkanError, match="500"):
        download_resource(resource, tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_download_resource_removes_partial_file_when_stream_is_cut(ckan_server, tmp_path):
    base, _ = ckan_server
    resource = Resource(year=2024, resource_id="abc", url=f"{base}/resource/truncated.csv", size=None, last_modified="2026-11-27")

    with pytest.raises(requests.RequestException):
        download_resource(resource, tmp_path)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.network
def test_live_odepa_lists_one_resource_per_year_2008_to_current():
    years = [r.year for r in list_year_resources(package_show("precios-consumidor"))]

    assert years[0] == 2008
    assert years == list(range(2008, years[-1] + 1))
