import re
from pathlib import Path
from urllib.parse import quote, unquote, urljoin

import openpyxl
import pandas as pd
import requests

ISUP_PAGE = "https://regiones.ine.cl/maule/estadisticas-regionales/economia/comercio-servicios-y-turismo/ventas-de-supermercados"
_XLSX_LINK = re.compile(r'href="([^"]+\.xlsx)[^"]*"', re.IGNORECASE)
_REGION_TITLE = re.compile(r"REGI[ÓO]N\s+(?:DE\s+|DEL\s+)?(.+?)\s*$", re.IGNORECASE)
_YEAR_LABEL = re.compile(r"^(\d{4})(?:/(\w+))?$")

SERIES_COLUMNS = [
    "region",
    "anio",
    "mes",
    "estado",
    "indice_corriente",
    "var_mensual_corriente",
    "var_12m_corriente",
    "var_acum_corriente",
    "indice_constante",
    "var_mensual_constante",
    "var_12m_constante",
    "var_acum_constante",
]
SNAPSHOT_COLUMNS = [
    "periodo",
    "region",
    "indice_corriente",
    "var_mensual_corriente",
    "var_12m_corriente",
    "indice_constante",
    "var_12m_constante",
]


class IneError(RuntimeError):
    pass


def find_tabulado_url(html: str, page_url: str = ISUP_PAGE) -> str:
    """Primer .xlsx de tabulados ISUP enlazado en la página (la del último mes publicado)."""
    for href in _XLSX_LINK.findall(html):
        if "supermercados" in unquote(href).lower():
            return urljoin(page_url, quote(unquote(href), safe="/:()%-"))
    raise IneError(f"La página {page_url} no enlaza ningún tabulado xlsx de supermercados")


def download_tabulado(
    dest: Path, page_url: str = ISUP_PAGE, session: requests.Session | None = None, timeout: int = 120
) -> tuple[Path, str]:
    http = session or requests
    headers = {"User-Agent": "Mozilla/5.0"}
    page = http.get(page_url, headers=headers, timeout=timeout)
    if not page.ok:
        raise IneError(f"HTTP {page.status_code} en {page_url}")
    url = find_tabulado_url(page.text, page_url)
    file = http.get(url, headers=headers, timeout=timeout)
    if not file.ok:
        raise IneError(f"HTTP {file.status_code} al descargar {url}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(file.content)
    return dest, url


def _rows(worksheet) -> list[tuple]:
    return list(worksheet.iter_rows(values_only=True))


def _find_header(rows: list[tuple], first_cell: str) -> int:
    for index, row in enumerate(rows):
        if row and isinstance(row[0], str) and row[0].strip().lower() == first_cell.lower():
            return index
    raise IneError(f"No se encontró la cabecera '{first_cell}'")


def _sheet(workbook, keyword: str):
    for worksheet in workbook.worksheets:
        if keyword in worksheet.title.lower():
            return worksheet
    raise IneError(f"El libro no tiene una hoja con '{keyword}' en el nombre: {workbook.sheetnames}")


def _text_cells(rows: list[tuple]) -> list[str]:
    return [cell.strip() for row in rows[:15] for cell in row if isinstance(cell, str) and cell.strip()]


def parse_series(workbook) -> pd.DataFrame:
    """Serie mensual del índice (corrientes y constantes) de la región del libro."""
    rows = _rows(workbook.worksheets[0])
    titles = _text_cells(rows)
    region = next((m.group(1).title() for t in titles if (m := _REGION_TITLE.search(t))), None)
    if region is None:
        raise IneError(f"No se pudo determinar la región del libro: {titles}")
    records = []
    for row in rows[_find_header(rows, "Año") + 1 :]:
        label = str(row[0]).strip() if row[0] is not None else ""
        match = _YEAR_LABEL.match(label)
        if not match or row[1] is None:
            continue
        records.append((region, int(match.group(1)), int(row[1]), match.group(2) or "", *row[2:10]))
    return pd.DataFrame(records, columns=SERIES_COLUMNS).astype({"anio": "int64", "mes": "int64"})


def parse_regions_snapshot(workbook) -> pd.DataFrame:
    """Índice del último mes por región, a precios corrientes y constantes."""
    current, constant = _sheet(workbook, "corrientes"), _sheet(workbook, "constantes")
    current_rows, constant_rows = _rows(current), _rows(constant)
    period = next((t for t in _text_cells(current_rows) if re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóú]+ \d{4}", t)), "")
    start_current, start_constant = _find_header(current_rows, "Región"), _find_header(constant_rows, "Región")
    constant_by_region = {
        str(r[0]).strip(): (r[1], r[3]) for r in constant_rows[start_constant + 1 :] if r[0] and isinstance(r[1], int | float)
    }
    records = []
    for row in current_rows[start_current + 1 :]:
        if not row[0] or not isinstance(row[1], int | float):
            continue
        region = str(row[0]).strip()
        index_constant, var_12m_constant = constant_by_region.get(region, (None, None))
        records.append((period, region, row[1], row[2], row[3], index_constant, var_12m_constant))
    return pd.DataFrame(records, columns=SNAPSHOT_COLUMNS)


def parse_tabulado(path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        return parse_series(workbook), parse_regions_snapshot(workbook)
    finally:
        workbook.close()
