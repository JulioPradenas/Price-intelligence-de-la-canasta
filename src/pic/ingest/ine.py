import hashlib
import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import requests
from openpyxl import load_workbook

RAW_DIR = Path("data/raw")
RAW_NAME = "ine_isup_serie_empalmada.xlsx"
ISUP_URL = (
    "https://www.ine.gob.cl/docs/default-source/ventas-de-supermercados/"
    "cuadros-estadisticos/base-promedio-año-2018-100/"
    "serie-mensual-empalmada-desestacionalizada-y-tendencia---ciclo-desde-1991-hasta-la-fecha.xlsx"
)
USER_AGENT = "pic-canasta/0.1 (+https://github.com/juliopradenas/price-intelligence-de-la-canasta)"
CHUNK_BYTES = 1024 * 1024
MEASURES = (
    "indice_empalmado",
    "var_mensual",
    "var_12_meses",
    "var_acumulada",
    "indice_desestacionalizado",
    "var_mensual_desestacionalizada",
    "var_12_meses_desestacionalizada",
    "var_acumulada_desestacionalizada",
    "tendencia_ciclo",
    "var_mensual_anualizada_tendencia",
)
_MONTHS = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}
_PUBLISHED = re.compile(
    r"^(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre)\s+(\d{4})$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class DownloadResult:
    path: Path
    checksum_path: Path
    sha256: str
    nbytes: int


@dataclass(frozen=True)
class IsupRow:
    mes: date
    indice_empalmado: float | None
    var_mensual: float | None
    var_12_meses: float | None
    var_acumulada: float | None
    indice_desestacionalizado: float | None
    var_mensual_desestacionalizada: float | None
    var_12_meses_desestacionalizada: float | None
    var_acumulada_desestacionalizada: float | None
    tendencia_ciclo: float | None
    var_mensual_anualizada_tendencia: float | None

    def measures(self) -> tuple[float | None, ...]:
        return tuple(getattr(self, name) for name in MEASURES)


@dataclass(frozen=True)
class IsupSeries:
    published_label: str
    published_month: date
    rows: tuple[IsupRow, ...]


def download_isup(
    *,
    dest_dir: Path = RAW_DIR,
    session: requests.Session | None = None,
    url: str = ISUP_URL,
    timeout: tuple[float, float] = (10, 120),
) -> DownloadResult:
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / RAW_NAME
    partial = dest.with_name(dest.name + ".partial")
    http = session or _session()
    digest = hashlib.sha256()
    nbytes = 0
    with http.get(url, stream=True, timeout=timeout) as response:
        response.raise_for_status()
        with partial.open("wb") as handle:
            for chunk in _iter_chunks(response):
                handle.write(chunk)
                digest.update(chunk)
                nbytes += len(chunk)
    partial.replace(dest)
    sha256 = digest.hexdigest()
    checksum_path = dest.with_name(dest.name + ".sha256")
    checksum_path.write_text(f"{sha256}  {dest.name}\n")
    return DownloadResult(path=dest, checksum_path=checksum_path, sha256=sha256, nbytes=nbytes)


def parse_isup(path: Path) -> IsupSeries:
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook[workbook.sheetnames[0]]
        grid = [tuple(row) for row in sheet.iter_rows(values_only=True)]
    finally:
        workbook.close()
    header_at = next((index for index, row in enumerate(grid) if _is_header(row)), None)
    if header_at is None:
        raise ValueError("el libro ISUP no trae la columna Mes y año")
    label = _published_label(grid[:header_at])
    published = _published_month(label)
    rows: list[IsupRow] = []
    previous: date | None = None
    for raw in grid[header_at + 1 :]:
        if not _has_month(raw):
            if rows:
                break
            continue
        mes = _as_date(raw[1])
        if previous is not None and mes <= previous:
            raise ValueError(f"mes fuera de orden: {mes.isoformat()}")
        measures = tuple(_number(raw[index]) for index in range(2, 2 + len(MEASURES)))
        rows.append(IsupRow(mes, *measures))
        previous = mes
    if not rows:
        raise ValueError("el libro ISUP no trae meses")
    if rows[-1].mes != published:
        raise ValueError(f"el libro dice {label} y el último mes es {rows[-1].mes.isoformat()}")
    return IsupSeries(published_label=label, published_month=published, rows=tuple(rows))


def _session() -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    return session


def _iter_chunks(response: requests.Response) -> Iterator[bytes]:
    for chunk in response.iter_content(chunk_size=CHUNK_BYTES):
        if chunk:
            yield chunk


def _is_header(row: tuple) -> bool:
    return any(str(cell).strip() == "Mes y año" for cell in row if cell is not None)


def _published_label(rows: list[tuple]) -> str:
    for row in rows:
        for cell in row:
            if isinstance(cell, str) and _PUBLISHED.match(cell.strip()):
                return cell.strip()
    raise ValueError("el libro ISUP no trae el mes publicado")


def _published_month(label: str) -> date:
    match = _PUBLISHED.match(label.strip())
    if match is None:
        raise ValueError(f"mes publicado ilegible: {label!r}")
    month = _MONTHS[match.group(1).casefold()]
    return date(int(match.group(2)), month, 1)


def _has_month(row: tuple) -> bool:
    return len(row) > 1 and isinstance(row[1], datetime | date)


def _as_date(value: datetime | date) -> date:
    if isinstance(value, datetime):
        return value.date()
    return value


def _number(value: object) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"valor ISUP no numérico: {value!r}")
    return float(value)
