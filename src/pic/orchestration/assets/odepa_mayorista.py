import fcntl
import re
from datetime import UTC, datetime
from pathlib import Path

import duckdb
from dagster import AssetExecutionContext, MaterializeResult, StaticPartitionsDefinition, asset

from pic.config import load_settings
from pic.ingest.odepa_mayorista import download_mayorista_year

MAYORISTA_YEARS = [str(year) for year in range(1994, 2027)]
TABLE = "bronze.odepa_mayorista"
_COLUMN_NAME = re.compile(r"^[\w ./]+$", re.UNICODE)


def load_mayorista_year(csv_path: Path, year: int, warehouse_path: Path, *, ingested_at: datetime | None = None) -> int:
    when = ingested_at or datetime.now(UTC)
    warehouse_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = warehouse_path.with_name(warehouse_path.name + ".lock")
    with lock_path.open("a") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            return _load_locked(csv_path, year, warehouse_path, when)
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def counts_by_year(warehouse_path: Path) -> dict[int, int]:
    if not warehouse_path.exists():
        return {}
    with duckdb.connect(str(warehouse_path), read_only=True) as con:
        rows = con.execute(f"SELECT _source_year, count(*) FROM {TABLE} GROUP BY 1 ORDER BY 1").fetchall()
    return {int(year): int(count) for year, count in rows}


def _load_locked(csv_path: Path, year: int, warehouse_path: Path, ingested_at: datetime) -> int:
    with duckdb.connect(str(warehouse_path)) as con:
        con.execute("CREATE SCHEMA IF NOT EXISTS bronze")
        con.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {TABLE} (
                _source_year INTEGER,
                _ingested_at TIMESTAMPTZ
            )
            """
        )
        con.read_csv(str(csv_path), header=True, all_varchar=True).create_view("_csv", replace=True)
        try:
            incoming = [name for (name,) in con.execute("SELECT column_name FROM (DESCRIBE _csv)").fetchall()]
            if not incoming:
                raise RuntimeError(f"el CSV de {year} no trae columnas")
            quoted_incoming = [_quote_ident(name) for name in incoming]
            existing = {name for (name,) in con.execute(f"SELECT column_name FROM (DESCRIBE {TABLE})").fetchall()}
            for name, quoted in zip(incoming, quoted_incoming, strict=True):
                if name not in existing:
                    con.execute(f"ALTER TABLE {TABLE} ADD COLUMN {quoted} VARCHAR")
            n_csv = con.execute("SELECT count(*) FROM _csv").fetchone()[0]
            if n_csv == 0:
                raise RuntimeError(f"el CSV de {year} no trae filas")
            column_list = ", ".join(quoted_incoming)
            con.execute("BEGIN")
            try:
                con.execute(f"DELETE FROM {TABLE} WHERE _source_year = ?", [year])
                con.execute(
                    f"""
                    INSERT INTO {TABLE} (_source_year, _ingested_at, {column_list})
                    SELECT ?, ?, {column_list}
                    FROM _csv
                    """,
                    [year, ingested_at],
                )
                loaded = con.execute(f"SELECT count(*) FROM {TABLE} WHERE _source_year = ?", [year]).fetchone()[0]
                con.execute("COMMIT")
            except Exception:
                con.execute("ROLLBACK")
                raise
        finally:
            con.execute("DROP VIEW IF EXISTS _csv")
    if loaded != n_csv:
        raise RuntimeError(f"se leyeron {n_csv} filas del CSV {year} y quedaron {loaded} en {TABLE}")
    return int(loaded)


def _quote_ident(name: str) -> str:
    if _COLUMN_NAME.fullmatch(name) is None:
        raise ValueError(f"columna no permitida en el CSV: {name!r}")
    return '"' + name.replace('"', '""') + '"'


@asset(
    partitions_def=StaticPartitionsDefinition(MAYORISTA_YEARS),
    group_name="bronze",
    description="Precios mayoristas ODEPA de frutas y hortalizas, una partición por año, en bronze.odepa_mayorista.",
)
def odepa_mayorista(context: AssetExecutionContext) -> MaterializeResult:
    year = int(context.partition_key)
    downloaded = download_mayorista_year(year)
    rows = load_mayorista_year(downloaded.path, year, load_settings().warehouse_path)
    context.log.info("bronze.odepa_mayorista año %s: %s filas", year, rows)
    return MaterializeResult(
        metadata={
            "year": year,
            "rows": rows,
            "csv": str(downloaded.path),
            "sha256": downloaded.sha256,
            "nbytes": downloaded.nbytes,
        }
    )
