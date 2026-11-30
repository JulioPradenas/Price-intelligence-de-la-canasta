import json
from pathlib import Path

import pytest
import requests

from pic.ingest.ckan import CkanError
from pic.ingest.odepa_consumidor import (
    download_consumidor_year,
    file_sha256,
    list_consumidor_resources,
)

FIXTURE = Path(__file__).parent / "fixtures" / "precios_consumidor_package.json"


class FakeResponse:
    def __init__(self, *, payload: dict | None = None, body: bytes = b"", status: int = 200):
        self._payload = payload
        self._body = body
        self.status_code = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(self.status_code)

    def json(self):
        return self._payload

    def iter_content(self, chunk_size=None):
        yield self._body[:3]
        rest = self._body[3:]
        if rest:
            yield rest
        yield b""


class FakeSession:
    def __init__(self, payload: dict, body: bytes = b"producto;precio\nmanzana;100\n"):
        self.payload = payload
        self.body = body
        self.calls: list[tuple[str, dict | None, bool]] = []

    def get(self, url, params=None, timeout=None, stream=False):
        self.calls.append((url, params, stream))
        if "package_show" in url:
            return FakeResponse(payload=self.payload)
        return FakeResponse(body=self.body)


def _package() -> dict:
    return json.loads(FIXTURE.read_text())


def test_list_consumidor_resources_covers_2008_through_2026():
    session = FakeSession(_package())

    resources = list_consumidor_resources(session=session)

    assert [resource.year for resource in resources] == list(range(2008, 2027))
    assert len(resources) == 19
    resource_2026 = resources[-1]
    assert resource_2026.name == "Detalle de Precios Consumidor año 2026"
    assert resource_2026.url.endswith("precio_consumidor_2026.csv")
    assert session.calls[0][1] == {"id": "precios-consumidor"}


def test_list_consumidor_resources_rejects_duplicate_year():
    payload = _package()
    payload["result"]["resources"].append(dict(payload["result"]["resources"][0]))
    session = FakeSession(payload)

    with pytest.raises(ValueError, match="2026"):
        list_consumidor_resources(session=session)


def test_package_show_rejects_unsuccessful_ckan_payload():
    session = FakeSession({"success": False, "error": {"message": "no existe"}})

    with pytest.raises(CkanError, match="no existe"):
        list_consumidor_resources(session=session)


def test_list_ignores_resources_without_a_year():
    payload = _package()
    payload["result"]["resources"].append(
        {"id": "diccionario", "name": "Diccionario de campos", "format": "XLSX", "url": "https://example.test/diccionario.xlsx"}
    )
    session = FakeSession(payload)

    resources = list_consumidor_resources(session=session)

    assert len(resources) == 19


def test_download_consumidor_year_writes_csv_and_sha256(tmp_path):
    body = b"producto;precio\nmanzana;100\n"
    session = FakeSession(_package(), body=body)

    result = download_consumidor_year(2026, dest_dir=tmp_path, session=session)

    assert result.path == tmp_path / "precio_consumidor_2026.csv"
    assert result.path.read_bytes() == body
    assert result.nbytes == len(body)
    assert result.sha256 == file_sha256(result.path)
    assert result.checksum_path.read_text() == f"{result.sha256}  precio_consumidor_2026.csv\n"
    assert not (tmp_path / "precio_consumidor_2026.csv.partial").exists()


def test_download_missing_year_names_the_catalog(tmp_path):
    session = FakeSession(_package())

    with pytest.raises(LookupError, match=r"1999.*2008"):
        download_consumidor_year(1999, dest_dir=tmp_path, session=session)
