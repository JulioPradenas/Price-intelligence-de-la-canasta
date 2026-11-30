import time
from dataclasses import dataclass
from datetime import date

import requests

API_BASE = "https://mindicador.cl/api"
CODES = ("dolar", "uf", "ipc")
START_YEAR = 2008
USER_AGENT = "pic-canasta/0.1 (+https://github.com/juliopradenas/price-intelligence-de-la-canasta)"


class MindicadorError(RuntimeError):
    pass


@dataclass(frozen=True)
class IndicatorPoint:
    codigo: str
    nombre: str
    unidad_medida: str
    fecha: date
    valor: float


def fetch_history(
    *,
    session: requests.Session | None = None,
    start_year: int = START_YEAR,
    codes: tuple[str, ...] = CODES,
    attempts: int = 6,
) -> tuple[IndicatorPoint, ...]:
    http = session or _session()
    snapshot = fetch_snapshot(http, codes=codes, attempts=attempts)
    pending = [(code, year) for code in codes for year in range(start_year, snapshot[code].fecha.year + 1)]
    gathered: dict[str, dict[date, IndicatorPoint]] = {code: {} for code in codes}
    for pass_number in range(attempts):
        failed: list[tuple[str, int]] = []
        for code, year in pending:
            try:
                batch = fetch_year(http, code, year, attempts=1)
            except MindicadorError:
                failed.append((code, year))
                continue
            if not batch:
                failed.append((code, year))
                continue
            _store(gathered, code, batch)
        pending = failed
        if pending and pass_number + 1 < attempts:
            time.sleep(1)
    if pending:
        missing = ", ".join(f"{code} {year}" for code, year in pending)
        raise MindicadorError(f"no se pudo leer: {missing}")
    points: list[IndicatorPoint] = []
    for code in codes:
        latest = snapshot[code]
        series = gathered[code]
        current = series.get(latest.fecha)
        if current is None or current.valor != latest.valor:
            series[latest.fecha] = latest
        points.extend(series[fecha] for fecha in sorted(series))
    return tuple(points)


def fetch_snapshot(
    session: requests.Session,
    *,
    codes: tuple[str, ...] = CODES,
    attempts: int = 4,
) -> dict[str, IndicatorPoint]:
    payload = _get_json(session, API_BASE, attempts=attempts)
    snapshot: dict[str, IndicatorPoint] = {}
    for code in codes:
        item = payload.get(code)
        if not isinstance(item, dict) or "fecha" not in item or "valor" not in item:
            raise MindicadorError(f"el snapshot no trae {code}")
        snapshot[code] = _point(code, item, nombre=item.get("nombre"), unidad=item.get("unidad_medida"))
    return snapshot


def fetch_year(
    session: requests.Session,
    codigo: str,
    year: int,
    *,
    attempts: int = 4,
) -> list[IndicatorPoint]:
    payload = _get_json(session, f"{API_BASE}/{codigo}/{year}", attempts=attempts)
    return _serie(codigo, payload, label=str(year))


def _store(gathered: dict[str, dict[date, IndicatorPoint]], code: str, batch: list[IndicatorPoint]) -> None:
    for point in batch:
        current = gathered[code].get(point.fecha)
        if current is not None and current.valor != point.valor:
            raise MindicadorError(f"fecha duplicada en {code}: {point.fecha.isoformat()}")
        gathered[code][point.fecha] = point


def _serie(codigo: str, payload: dict, *, label: str) -> list[IndicatorPoint]:
    if payload.get("codigo") not in {None, codigo}:
        raise MindicadorError(f"la serie {label} de {codigo} vino como {payload.get('codigo')}")
    serie = payload.get("serie")
    if not isinstance(serie, list):
        raise MindicadorError(f"{codigo} {label} no trae serie")
    nombre = payload.get("nombre")
    unidad = payload.get("unidad_medida")
    return [_point(codigo, item, nombre=nombre, unidad=unidad) for item in serie]


def _point(codigo: str, item: dict, *, nombre: object, unidad: object) -> IndicatorPoint:
    if "fecha" not in item or "valor" not in item:
        raise MindicadorError(f"observación incompleta de {codigo}")
    valor = item["valor"]
    if isinstance(valor, bool) or not isinstance(valor, int | float):
        raise MindicadorError(f"valor no numérico de {codigo}: {valor!r}")
    return IndicatorPoint(
        codigo=codigo,
        nombre=str(nombre or ""),
        unidad_medida=str(unidad or ""),
        fecha=_fecha(item["fecha"]),
        valor=float(valor),
    )


def _fecha(value: object) -> date:
    return date.fromisoformat(str(value)[:10])


def _get_json(session: requests.Session, url: str, *, attempts: int) -> dict:
    last: Exception | None = None
    for attempt in range(attempts):
        try:
            response = session.get(url, timeout=(5, 10))
            if response.status_code == 429 or response.status_code >= 500:
                last = MindicadorError(f"{url} respondió {response.status_code}")
            else:
                response.raise_for_status()
                payload = response.json()
                if not isinstance(payload, dict):
                    raise MindicadorError(f"{url} no trajo un objeto")
                if payload.get("error"):
                    last = MindicadorError(f"{url} respondió {payload.get('message') or payload.get('error')}")
                else:
                    return payload
        except (requests.Timeout, requests.ConnectionError, requests.HTTPError) as exc:
            last = exc
        if attempt + 1 < attempts:
            time.sleep(min(8, 2**attempt))
    raise MindicadorError(str(last))


def _session() -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    session.headers["Connection"] = "close"
    return session
