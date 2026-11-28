import csv
from pathlib import Path

import requests

MINDICADOR_BASE = "https://mindicador.cl/api"
INDICATORS = ("dolar", "uf", "ipc")
COLUMNS = ("codigo", "fecha", "valor")


class MindicadorError(RuntimeError):
    pass


def fetch_year(
    indicator: str,
    year: int,
    base_url: str = MINDICADOR_BASE,
    session: requests.Session | None = None,
    timeout: int = 60,
) -> list[dict[str, str]]:
    http = session or requests
    response = http.get(f"{base_url}/{indicator}/{year}", timeout=timeout)
    if not response.ok:
        raise MindicadorError(f"HTTP {response.status_code} en {indicator}/{year}")
    payload = response.json()
    if "serie" not in payload:
        raise MindicadorError(f"Respuesta sin 'serie' para {indicator}/{year}: {str(payload)[:200]}")
    return [{"codigo": indicator, "fecha": row["fecha"][:10], "valor": str(row["valor"])} for row in payload["serie"]]


def write_year_csv(
    year: int,
    dest_dir: Path,
    indicators: tuple[str, ...] = INDICATORS,
    base_url: str = MINDICADOR_BASE,
    session: requests.Session | None = None,
) -> Path:
    rows = [row for indicator in indicators for row in fetch_year(indicator, year, base_url, session)]
    dest_dir.mkdir(parents=True, exist_ok=True)
    path = dest_dir / f"mindicador_{year}.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return path
