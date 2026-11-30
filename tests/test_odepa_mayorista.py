import json
from pathlib import Path

import pytest
import requests

from pic.ingest.ckan import CkanError, package_search
from pic.ingest.odepa_mayorista import (
    COLUMNS,
    DISCARDED_PACKAGE_ID,
    PACKAGE_ID,
    PACKAGE_UUID,
    download_mayorista_year,
    file_sha256,
    list_mayorista_resources,
    select_fruta_hortaliza,
)

FUENTES = Path(__file__).parents[1] / "docs" / "fuentes.md"


class FakeResponse:
    def __init__(self, payload: dict, status: int = 200):
        self._payload = payload
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise AssertionError(self.status_code)

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, payload: dict):
        self.payload = payload
        self.calls: list[tuple[str, dict | None]] = []

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, params))
        return FakeResponse(self.payload)


class CatalogResponse:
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


class CatalogSession:
    def __init__(self, payload: dict, body: bytes = b"producto;precio\nmanzana;100\n"):
        self.payload = payload
        self.body = body
        self.calls: list[tuple[str, dict | None, bool]] = []

    def get(self, url, params=None, timeout=None, stream=False):
        self.calls.append((url, params, stream))
        if "package_show" in url:
            return CatalogResponse(payload=self.payload)
        return CatalogResponse(body=self.body)


def test_package_search_returns_results_for_the_query():
    session = FakeSession(
        {
            "success": True,
            "result": {"count": 1, "results": [{"name": PACKAGE_ID}]},
        }
    )

    result = package_search("mayorista", session=session, rows=5)

    assert result["count"] == 1
    assert session.calls[0][0].endswith("/api/3/action/package_search")
    assert session.calls[0][1]["q"] == "mayorista"
    assert session.calls[0][1]["rows"] == 5


def test_package_search_rejects_a_failed_payload():
    session = FakeSession({"success": False, "error": {"message": "caido"}})

    with pytest.raises(CkanError, match="caido"):
        package_search("mayorista", session=session)


def test_select_fruta_hortaliza_ignores_flores():
    chosen = select_fruta_hortaliza(
        {
            "results": [
                {"name": DISCARDED_PACKAGE_ID, "title": "Flores"},
                {"name": PACKAGE_ID, "title": "Frutas y hortalizas"},
            ]
        }
    )

    assert chosen["name"] == PACKAGE_ID


def test_select_fruta_hortaliza_requires_the_package():
    with pytest.raises(LookupError, match=PACKAGE_ID):
        select_fruta_hortaliza({"results": [{"name": DISCARDED_PACKAGE_ID}]})


RECORDED_ROWS = {
    1994: 66570,
    1995: 91011,
    1996: 90750,
    1997: 86189,
    1998: 93715,
    1999: 89687,
    2000: 90936,
    2001: 93135,
    2002: 95414,
    2003: 97755,
    2004: 98314,
    2005: 97865,
    2006: 94117,
    2007: 89037,
    2008: 91543,
    2009: 100234,
    2010: 95650,
    2011: 89566,
    2012: 61204,
    2013: 70578,
    2014: 122246,
    2015: 189379,
    2016: 195175,
    2017: 183733,
    2018: 188088,
    2019: 191133,
    2020: 192883,
    2021: 194776,
    2022: 188313,
    2023: 188192,
    2024: 189754,
    2025: 202029,
    2026: 171773,
}


def test_fuentes_records_one_row_count_per_year():
    text = FUENTES.read_text()
    recorded: dict[int, int] = {}
    for line in text.splitlines():
        if not line.startswith("| 19") and not line.startswith("| 20"):
            continue
        year_text, count_text = (part.strip() for part in line.strip("|").split("|"))
        recorded[int(year_text)] = int(count_text.replace(".", ""))

    assert recorded == RECORDED_ROWS
    assert sum(recorded.values()) == 4_180_744


def test_fuentes_documents_the_chosen_package_and_columns():
    text = FUENTES.read_text()

    assert PACKAGE_ID in text
    assert PACKAGE_UUID in text
    assert DISCARDED_PACKAGE_ID in text
    for column in COLUMNS:
        assert column in text


FIXTURE = Path(__file__).parent / "fixtures" / "precios_mayoristas_package.json"


def _package() -> dict:
    return json.loads(FIXTURE.read_text())


def test_list_mayorista_resources_covers_1994_through_2026():
    session = CatalogSession(_package())

    resources = list_mayorista_resources(session=session)

    assert [resource.year for resource in resources] == list(range(1994, 2027))
    assert len(resources) == 33
    resource_2026 = resources[-1]
    assert resource_2026.name == "Precios mayoristas de fruta y hortaliza año 2026"
    assert resource_2026.url.endswith("precio_mayorista_fruta-hortaliza_2026.csv")
    assert session.calls[0][1] == {"id": PACKAGE_ID}


def test_list_mayorista_resources_rejects_duplicate_year():
    payload = _package()
    payload["result"]["resources"].append(dict(payload["result"]["resources"][0]))
    session = CatalogSession(payload)

    with pytest.raises(ValueError, match="2026"):
        list_mayorista_resources(session=session)


def test_list_mayorista_resources_ignores_a_resource_without_a_year():
    payload = _package()
    payload["result"]["resources"].append(
        {"id": "diccionario", "name": "Diccionario de campos", "format": "XLSX", "url": "https://example.test/diccionario.xlsx"}
    )
    session = CatalogSession(payload)

    resources = list_mayorista_resources(session=session)

    assert len(resources) == 33


def test_download_mayorista_year_writes_csv_and_sha256(tmp_path):
    body = b"producto;precio\nmanzana;100\n"
    session = CatalogSession(_package(), body=body)

    result = download_mayorista_year(2026, dest_dir=tmp_path, session=session)

    assert result.path == tmp_path / "precio_mayorista_fruta-hortaliza_2026.csv"
    assert result.path.read_bytes() == body
    assert result.nbytes == len(body)
    assert result.sha256 == file_sha256(result.path)
    assert result.checksum_path.read_text() == f"{result.sha256}  precio_mayorista_fruta-hortaliza_2026.csv\n"
    assert not (tmp_path / "precio_mayorista_fruta-hortaliza_2026.csv.partial").exists()


def test_download_missing_year_names_the_catalog(tmp_path):
    session = CatalogSession(_package())

    with pytest.raises(LookupError, match=r"1993.*1994"):
        download_mayorista_year(1993, dest_dir=tmp_path, session=session)
