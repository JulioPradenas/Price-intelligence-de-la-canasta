from pathlib import Path

import pytest

from pic.ingest.ckan import CkanError, package_search
from pic.ingest.odepa_mayorista import (
    COLUMNS,
    DISCARDED_PACKAGE_ID,
    PACKAGE_ID,
    PACKAGE_UUID,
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


def test_fuentes_documents_the_chosen_package_and_columns():
    text = FUENTES.read_text()

    assert PACKAGE_ID in text
    assert PACKAGE_UUID in text
    assert DISCARDED_PACKAGE_ID in text
    for column in COLUMNS:
        assert column in text
