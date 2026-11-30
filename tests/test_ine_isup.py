from datetime import UTC, datetime
from pathlib import Path

import duckdb
import pytest
import requests
from dagster import materialize
from openpyxl import Workbook

from pic.ingest.ine import ISUP_URL, DownloadResult, download_isup, parse_isup
from pic.orchestration.assets.ine_isup import ine_isup, latest_month, load_isup

HEADER = (" ", "Mes y año", "empalmado", "vm", "v12", "va", "des", "vm2", "v12b", "va2", "tc", "vma")
FUENTES = Path(__file__).parents[1] / "docs" / "fuentes.md"


def test_fuentes_documents_isup_and_mindicador():
    text = FUENTES.read_text()

    assert "bronze.ine_isup" in text
    assert "Octubre 2026" in text
    assert "430" in text
    assert ISUP_URL in text
    assert "bronze.indicadores" in text
    for code in ("dolar", "uf", "ipc"):
        assert code in text


def _book(path: Path, months: list[tuple], *, label: str = "Octubre 2026") -> Path:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["ÍNDICE DE VENTAS DE SUPERMERCADOS"])
    sheet.append(["SERIE EMPALMADA"])
    sheet.append(["BASE PROMEDIO AÑO 2018=100"])
    sheet.append([label])
    sheet.append([None])
    sheet.append(HEADER)
    for month in months:
        sheet.append(month)
    sheet.append(["Nota al pie", None])
    workbook.save(path)
    return path


def _month(year: int, month: int, index: float) -> tuple:
    return (None, datetime(year, month, 1), index, 1.0, 2.0, 3.0, index + 1, 0.1, 0.2, 0.3, index + 2, -0.4)


def test_parse_isup_reads_through_the_published_month(tmp_path):
    path = _book(tmp_path / "isup.xlsx", [_month(2026, 9, 100), _month(2026, 10, 105)])

    series = parse_isup(path)

    assert series.published_label == "Octubre 2026"
    assert series.published_month.isoformat() == "2026-10-01"
    assert [row.mes.isoformat() for row in series.rows] == ["2026-09-01", "2026-10-01"]
    assert series.rows[-1].indice_empalmado == 105
    assert series.rows[0].var_mensual == 1


def test_parse_isup_rejects_a_series_that_stops_before_the_label(tmp_path):
    path = _book(tmp_path / "isup.xlsx", [_month(2026, 9, 100)])

    with pytest.raises(ValueError, match="Octubre 2026"):
        parse_isup(path)


def test_parse_isup_rejects_a_workbook_without_the_month_column(tmp_path):
    workbook = Workbook()
    workbook.active.append(["sin encabezado"])
    path = tmp_path / "malo.xlsx"
    workbook.save(path)

    with pytest.raises(ValueError, match="Mes y año"):
        parse_isup(path)


def test_load_replaces_the_series(tmp_path):
    warehouse = tmp_path / "pic.duckdb"
    first = parse_isup(_book(tmp_path / "a.xlsx", [_month(2026, 9, 100), _month(2026, 10, 105)]))
    second = parse_isup(_book(tmp_path / "b.xlsx", [_month(2026, 10, 110)], label="Octubre 2026"))
    first_stamp = datetime(2026, 11, 30, 12, tzinfo=UTC)
    second_stamp = datetime(2026, 11, 30, 13, tzinfo=UTC)

    assert load_isup(first, warehouse, ingested_at=first_stamp) == 2
    assert load_isup(second, warehouse, ingested_at=second_stamp) == 1

    assert latest_month(warehouse).isoformat() == "2026-10-01"
    with duckdb.connect(str(warehouse), read_only=True) as con:
        rows = con.execute("SELECT mes, indice_empalmado, _ingested_at FROM bronze.ine_isup").fetchall()
    assert rows == [(datetime(2026, 10, 1).date(), 110, second_stamp)]


def test_download_isup_writes_the_workbook_and_checksum(tmp_path):
    body = b"PK\x03\x04libro"

    class Response:
        status_code = 200

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def raise_for_status(self):
            return None

        def iter_content(self, chunk_size=None):
            yield body[:2]
            yield body[2:]
            yield b""

    class Session:
        def get(self, url, stream=False, timeout=None):
            assert url.endswith(".xlsx")
            assert stream is True
            return Response()

    result = download_isup(dest_dir=tmp_path, session=Session(), url="https://example.test/isup.xlsx")

    assert result.path.read_bytes() == body
    assert result.sha256
    assert result.checksum_path.read_text().endswith("ine_isup_serie_empalmada.xlsx\n")
    assert not (tmp_path / "ine_isup_serie_empalmada.xlsx.partial").exists()


def test_download_isup_raises_on_http_error(tmp_path):
    class Response:
        status_code = 404

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def raise_for_status(self):
            raise requests.HTTPError(self.status_code)

        def iter_content(self, chunk_size=None):
            yield b""

    class Session:
        def get(self, url, stream=False, timeout=None):
            return Response()

    with pytest.raises(requests.HTTPError):
        download_isup(dest_dir=tmp_path, session=Session(), url="https://example.test/isup.xlsx")


def test_asset_materializes_from_a_local_workbook(tmp_path, monkeypatch):
    path = _book(tmp_path / "isup.xlsx", [_month(2026, 10, 105)])
    warehouse = tmp_path / "warehouse" / "pic.duckdb"
    monkeypatch.setenv("WAREHOUSE_PATH", str(warehouse))

    def fake_download(**kwargs):
        return DownloadResult(path=path, checksum_path=path.with_name(path.name + ".sha256"), sha256="abc", nbytes=20)

    monkeypatch.setattr("pic.orchestration.assets.ine_isup.download_isup", fake_download)

    result = materialize([ine_isup])

    assert result.success
    assert latest_month(warehouse).isoformat() == "2026-10-01"
    materialization = result.asset_materializations_for_node("ine_isup")[0]
    assert materialization.metadata["rows"].value == 1
    assert materialization.metadata["ultimo_mes"].value == "2026-10-01"
    assert materialization.metadata["publicado"].value == "Octubre 2026"
