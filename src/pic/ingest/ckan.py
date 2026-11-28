import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path

import requests

CKAN_BASE = "https://datos.odepa.gob.cl"
CHUNK_BYTES = 1 << 20
_YEAR = re.compile(r"\b((?:19|20)\d{2})\b")


class CkanError(RuntimeError):
    pass


@dataclass(frozen=True)
class Resource:
    year: int
    resource_id: str
    url: str
    size: int | None
    last_modified: str


@dataclass(frozen=True)
class Download:
    path: Path
    sha256: str
    bytes: int


def package_show(package_id: str, base_url: str = CKAN_BASE, session: requests.Session | None = None, timeout: int = 60) -> dict:
    http = session or requests
    response = http.get(f"{base_url}/api/3/action/package_show", params={"id": package_id}, timeout=timeout)
    if not response.ok:
        raise CkanError(f"HTTP {response.status_code} en package_show de '{package_id}'")
    payload = response.json()
    if not payload.get("success"):
        raise CkanError(f"CKAN rechazó package_show para '{package_id}': {payload.get('error')}")
    return payload


def list_year_resources(package: dict) -> list[Resource]:
    resources = []
    for raw in package["result"]["resources"]:
        match = _YEAR.search(raw["name"])
        if not match:
            raise ValueError(f"Recurso sin año en el nombre: {raw['name']!r}")
        resources.append(
            Resource(
                year=int(match.group(1)),
                resource_id=raw["id"],
                url=raw["url"],
                size=int(raw["size"]) if raw.get("size") else None,
                last_modified=raw.get("last_modified") or "",
            )
        )
    years = [r.year for r in resources]
    duplicated = sorted({y for y in years if years.count(y) > 1})
    if duplicated:
        raise ValueError(f"Años duplicados en el paquete: {duplicated}")
    return sorted(resources, key=lambda r: r.year)


def download_resource(
    resource: Resource,
    dest_dir: Path,
    session: requests.Session | None = None,
    timeout: int = 300,
    prefix: str = "odepa_consumidor",
) -> Download:
    http = session or requests
    dest_dir.mkdir(parents=True, exist_ok=True)
    final = dest_dir / f"{prefix}_{resource.year}.csv"
    partial = final.with_name(final.name + ".part")
    digest = hashlib.sha256()
    total = 0
    try:
        with http.get(resource.url, stream=True, timeout=timeout) as response:
            if not response.ok:
                raise CkanError(f"HTTP {response.status_code} al descargar {resource.url}")
            with partial.open("wb") as handle:
                for chunk in response.iter_content(CHUNK_BYTES):
                    handle.write(chunk)
                    digest.update(chunk)
                    total += len(chunk)
        os.replace(partial, final)
    finally:
        partial.unlink(missing_ok=True)
    sha256 = digest.hexdigest()
    final.with_name(final.name + ".sha256").write_text(f"{sha256}  {final.name}\n")
    return Download(path=final, sha256=sha256, bytes=total)
