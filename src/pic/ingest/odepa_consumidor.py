import hashlib
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import requests

from pic.ingest.ckan import ckan_session, package_show

PACKAGE_ID = "precios-consumidor"
RAW_DIR = Path("data/raw")
YEAR_IN_NAME = re.compile(r"año\s+(\d{4})")
CHUNK_BYTES = 1024 * 1024


@dataclass(frozen=True)
class ConsumidorResource:
    year: int
    resource_id: str
    name: str
    url: str
    format: str


@dataclass(frozen=True)
class DownloadResult:
    year: int
    path: Path
    checksum_path: Path
    sha256: str
    nbytes: int


def list_consumidor_resources(
    *,
    session: requests.Session | None = None,
    base_url: str | None = None,
) -> list[ConsumidorResource]:
    kwargs = {"session": session}
    if base_url is not None:
        kwargs["base_url"] = base_url
    package = package_show(PACKAGE_ID, **kwargs)
    by_year: dict[int, ConsumidorResource] = {}
    for raw in package.get("resources") or []:
        resource = _resource_from_ckan(raw)
        if resource is None:
            continue
        if resource.year in by_year:
            raise ValueError(f"más de un recurso para el año {resource.year}")
        by_year[resource.year] = resource
    return [by_year[year] for year in sorted(by_year)]


def download_consumidor_year(
    year: int,
    *,
    dest_dir: Path = RAW_DIR,
    session: requests.Session | None = None,
    base_url: str | None = None,
    timeout: tuple[float, float] = (10, 120),
) -> DownloadResult:
    resources = list_consumidor_resources(session=session, base_url=base_url)
    match = next((resource for resource in resources if resource.year == year), None)
    if match is None:
        available = ", ".join(str(resource.year) for resource in resources) or "ninguno"
        raise LookupError(f"no hay recurso de precios al consumidor para {year} (hay: {available})")
    return download_resource(match, dest_dir=dest_dir, session=session, timeout=timeout)


def download_resource(
    resource: ConsumidorResource,
    *,
    dest_dir: Path = RAW_DIR,
    session: requests.Session | None = None,
    timeout: tuple[float, float] = (10, 120),
) -> DownloadResult:
    dest_dir.mkdir(parents=True, exist_ok=True)
    filename = Path(urlparse(resource.url).path).name or f"precio_consumidor_{resource.year}.csv"
    dest = dest_dir / filename
    partial = dest.with_name(dest.name + ".partial")
    http = session or ckan_session()
    digest = hashlib.sha256()
    nbytes = 0
    with http.get(resource.url, stream=True, timeout=timeout) as response:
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
    return DownloadResult(
        year=resource.year,
        path=dest,
        checksum_path=checksum_path,
        sha256=sha256,
        nbytes=nbytes,
    )


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _resource_from_ckan(raw: dict) -> ConsumidorResource | None:
    name = str(raw.get("name") or "")
    match = YEAR_IN_NAME.search(name)
    if match is None:
        return None
    url = str(raw.get("url") or "")
    if not url:
        raise ValueError(f"recurso {name} no trae url")
    return ConsumidorResource(
        year=int(match.group(1)),
        resource_id=str(raw.get("id") or ""),
        name=name,
        url=url,
        format=str(raw.get("format") or ""),
    )


def _iter_chunks(response: requests.Response) -> Iterator[bytes]:
    for chunk in response.iter_content(chunk_size=CHUNK_BYTES):
        if chunk:
            yield chunk


def main() -> None:
    resources = list_consumidor_resources()
    years = [resource.year for resource in resources]
    span = f"{years[0]}–{years[-1]}" if years else "sin años"
    print(f"{len(resources)} recursos ({span})")
    for resource in resources:
        print(f"{resource.year}\t{resource.format}\t{resource.name}")
    result = download_consumidor_year(2026)
    print(f"csv {result.path} bytes {result.nbytes} sha256 {result.sha256}")


if __name__ == "__main__":
    main()
