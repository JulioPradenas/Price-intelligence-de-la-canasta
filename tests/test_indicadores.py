from datetime import UTC, datetime

import pytest
import requests
from dagster import materialize

from pic.ingest.mindicador import IndicatorPoint, MindicadorError, fetch_history
from pic.orchestration.assets.indicadores import indicadores, latest_by_indicator, load_indicadores


class FakeResponse:
    def __init__(self, payload: dict, status: int = 200):
        self._payload = payload
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(self.status_code)

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, routes: dict[str, dict | list]):
        self.routes = {url: list(payload) if isinstance(payload, list) else payload for url, payload in routes.items()}
        self.calls: list[str] = []

    def get(self, url, timeout=None):
        self.calls.append(url)
        payload = self.routes[url]
        if isinstance(payload, list):
            return FakeResponse(payload.pop(0))
        return FakeResponse(payload)


def _snapshot() -> dict:
    return {
        "dolar": {
            "codigo": "dolar",
            "nombre": "Dólar observado",
            "unidad_medida": "Pesos",
            "fecha": "2026-11-30T03:00:00.000Z",
            "valor": 1033.62,
        },
        "uf": {
            "codigo": "uf",
            "nombre": "Unidad de fomento (UF)",
            "unidad_medida": "Pesos",
            "fecha": "2026-11-30T03:00:00.000Z",
            "valor": 41439.89,
        },
        "ipc": {
            "codigo": "ipc",
            "nombre": "Indice de Precios al Consumidor (IPC)",
            "unidad_medida": "Porcentaje",
            "fecha": "2025-12-01T03:00:00.000Z",
            "valor": -0.2,
        },
    }


def _year(codigo: str, points: list[tuple[str, float]]) -> dict:
    serie = [{"fecha": fecha, "valor": valor} for fecha, valor in points]
    return {"codigo": codigo, "nombre": codigo, "unidad_medida": "Pesos", "serie": serie}


def _routes() -> dict:
    return {
        "https://mindicador.cl/api": _snapshot(),
        "https://mindicador.cl/api/dolar/2025": _year("dolar", [("2025-12-30T03:00:00.000Z", 950.0)]),
        "https://mindicador.cl/api/dolar/2026": _year("dolar", [("2026-11-27T03:00:00.000Z", 900.0)]),
        "https://mindicador.cl/api/uf/2025": _year("uf", [("2025-12-31T03:00:00.000Z", 39000.0)]),
        "https://mindicador.cl/api/uf/2026": _year("uf", [("2026-11-30T03:00:00.000Z", 41439.89)]),
        "https://mindicador.cl/api/ipc/2025": _year("ipc", [("2025-11-01T03:00:00.000Z", 0.1)]),
    }


def test_fetch_history_appends_the_published_point_missing_from_the_year():
    session = FakeSession(_routes())

    points = fetch_history(session=session, start_year=2025, attempts=1)

    by_code = {}
    for point in points:
        by_code.setdefault(point.codigo, []).append(point)
    assert by_code["dolar"][-1] == IndicatorPoint("dolar", "Dólar observado", "Pesos", datetime(2026, 11, 30).date(), 1033.62)
    assert by_code["ipc"][-1].fecha.isoformat() == "2025-12-01"
    assert by_code["ipc"][-1].valor == -0.2
    assert by_code["uf"][-1].fecha.isoformat() == "2026-11-30"


def test_fetch_history_rejects_an_empty_year_of_the_latest_point():
    routes = _routes()
    routes["https://mindicador.cl/api/ipc/2025"] = _year("ipc", [])
    session = FakeSession(routes)

    with pytest.raises(MindicadorError, match="ipc 2025"):
        fetch_history(session=session, start_year=2025, attempts=1)

    assert all(url.rsplit("/", 1)[-1].isdigit() or url.endswith("/api") for url in session.calls)


def test_fetch_history_collapses_a_repeated_day_with_the_same_value():
    routes = _routes()
    routes["https://mindicador.cl/api/dolar/2026"] = _year(
        "dolar",
        [("2026-11-27T03:00:00.000Z", 900.0), ("2026-11-27T04:00:00.000Z", 900.0)],
    )

    points = fetch_history(session=FakeSession(routes), start_year=2026, codes=("dolar",), attempts=1)

    assert [point.fecha.isoformat() for point in points].count("2026-11-27") == 1


def test_fetch_history_rejects_a_day_published_twice_with_different_values():
    routes = _routes()
    routes["https://mindicador.cl/api/dolar/2026"] = _year(
        "dolar",
        [("2026-11-27T03:00:00.000Z", 900.0), ("2026-11-27T04:00:00.000Z", 901.0)],
    )

    with pytest.raises(MindicadorError, match="fecha duplicada en dolar: 2026-11-27"):
        fetch_history(session=FakeSession(routes), start_year=2026, codes=("dolar",), attempts=1)


def test_fetch_history_retries_a_cursor_error_body():
    class Flaky:
        def __init__(self):
            self.calls = 0

        def get(self, url, timeout=None):
            if url.endswith("/dolar/2026"):
                self.calls += 1
                if self.calls == 1:
                    return FakeResponse({"error": "500 Internal Server Error", "message": "cursor id 1 not found"})
            return FakeResponse(_routes()[url])

    points = fetch_history(session=Flaky(), start_year=2026, codes=("dolar",), attempts=2)

    assert points[-1].fecha.isoformat() == "2026-11-30"
    assert points[-1].valor == 1033.62


def test_fetch_history_retries_a_year_after_a_timeout():
    class Flaky:
        def __init__(self):
            self.year_calls = 0

        def get(self, url, timeout=None):
            if url.endswith("/dolar/2026"):
                self.year_calls += 1
                if self.year_calls == 1:
                    raise requests.Timeout("lento")
            return FakeResponse(_routes()[url])

    points = fetch_history(session=Flaky(), start_year=2026, codes=("dolar",), attempts=2)

    assert points[-1].fecha.isoformat() == "2026-11-30"
    assert points[-1].valor == 1033.62


def test_fetch_history_retries_a_server_error():
    class Flaky:
        def __init__(self):
            self.calls = 0

        def get(self, url, timeout=None):
            self.calls += 1
            if url.endswith("/api") and self.calls == 1:
                return FakeResponse({}, status=500)
            return FakeResponse(_routes()[url])

    points = fetch_history(session=Flaky(), start_year=2026, codes=("dolar",), attempts=2)

    assert points[-1].fecha.isoformat() == "2026-11-30"
    assert points[-1].valor == 1033.62


def test_load_replaces_indicators_without_duplicating(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    first = (
        IndicatorPoint("dolar", "Dólar observado", "Pesos", datetime(2026, 11, 27).date(), 900.0),
        IndicatorPoint("dolar", "Dólar observado", "Pesos", datetime(2026, 11, 30).date(), 1000.0),
    )
    second = (IndicatorPoint("dolar", "Dólar observado", "Pesos", datetime(2026, 11, 30).date(), 1033.62),)
    first_stamp = datetime(2026, 11, 30, 12, tzinfo=UTC)
    second_stamp = datetime(2026, 11, 30, 13, tzinfo=UTC)

    assert load_indicadores(first, warehouse, ingested_at=first_stamp) == 2
    assert load_indicadores(second, warehouse, ingested_at=second_stamp) == 1

    assert latest_by_indicator(warehouse)["dolar"].isoformat() == "2026-11-30"
    import duckdb

    with duckdb.connect(str(warehouse), read_only=True) as con:
        rows = con.execute("SELECT indicador, valor, _ingested_at FROM bronze.indicadores").fetchall()
    assert rows == [("dolar", 1033.62, second_stamp)]


def test_asset_materializes_the_three_series(tmp_path, monkeypatch):
    warehouse = tmp_path / "warehouse" / "pic.duckdb"
    monkeypatch.setenv("WAREHOUSE_PATH", str(warehouse))
    points = fetch_history(session=FakeSession(_routes()), start_year=2025, attempts=1)

    monkeypatch.setattr("pic.orchestration.assets.indicadores.fetch_history", lambda: points)

    result = materialize([indicadores])

    assert result.success
    latest = latest_by_indicator(warehouse)
    assert latest["dolar"].isoformat() == "2026-11-30"
    assert latest["uf"].isoformat() == "2026-11-30"
    assert latest["ipc"].isoformat() == "2025-12-01"
    materialization = result.asset_materializations_for_node("indicadores")[0]
    assert materialization.metadata["ultimo_dolar"].value == "2026-11-30"
    assert materialization.metadata["ultimo_ipc"].value == "2025-12-01"
