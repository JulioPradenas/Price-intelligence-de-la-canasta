import fcntl
from datetime import UTC, date, datetime
from pathlib import Path

import duckdb
from dagster import MaterializeResult, asset

from pic.config import load_settings
from pic.ingest.ine import MEASURES, IsupSeries, download_isup, parse_isup

TABLE = "bronze.ine_isup"


def load_isup(series: IsupSeries, warehouse_path: Path, *, ingested_at: datetime | None = None) -> int:
    if not series.rows:
        raise RuntimeError("la serie ISUP no trae meses")
    when = ingested_at or datetime.now(UTC)
    return _replace(warehouse_path, series, when)


def latest_month(warehouse_path: Path) -> date | None:
    if not warehouse_path.exists():
        return None
    with duckdb.connect(str(warehouse_path), read_only=True) as con:
        row = con.execute(f"SELECT max(mes) FROM {TABLE}").fetchone()
    if row is None or row[0] is None:
        return None
    value = row[0]
    return value if isinstance(value, date) else value.date()


def _replace(warehouse_path: Path, series: IsupSeries, ingested_at: datetime) -> int:
    warehouse_path.parent.mkdir(parents=True, exist_ok=True)
    columns = ", ".join(MEASURES)
    placeholders = ", ".join("?" for _ in MEASURES)
    lock_path = warehouse_path.with_name(warehouse_path.name + ".lock")
    with lock_path.open("a") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            with duckdb.connect(str(warehouse_path)) as con:
                con.execute("CREATE SCHEMA IF NOT EXISTS bronze")
                con.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS {TABLE} (
                        mes DATE,
                        indice_empalmado DOUBLE,
                        var_mensual DOUBLE,
                        var_12_meses DOUBLE,
                        var_acumulada DOUBLE,
                        indice_desestacionalizado DOUBLE,
                        var_mensual_desestacionalizada DOUBLE,
                        var_12_meses_desestacionalizada DOUBLE,
                        var_acumulada_desestacionalizada DOUBLE,
                        tendencia_ciclo DOUBLE,
                        var_mensual_anualizada_tendencia DOUBLE,
                        _ingested_at TIMESTAMPTZ
                    )
                    """
                )
                payload = [(row.mes, *row.measures(), ingested_at) for row in series.rows]
                con.execute("BEGIN")
                try:
                    con.execute(f"DELETE FROM {TABLE}")
                    con.executemany(
                        f"INSERT INTO {TABLE} (mes, {columns}, _ingested_at) VALUES (?, {placeholders}, ?)",
                        payload,
                    )
                    loaded = con.execute(f"SELECT count(*) FROM {TABLE}").fetchone()[0]
                    con.execute("COMMIT")
                except Exception:
                    con.execute("ROLLBACK")
                    raise
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
    if loaded != len(series.rows):
        raise RuntimeError(f"se leyeron {len(series.rows)} meses y quedaron {loaded} en {TABLE}")
    return int(loaded)


@asset(
    group_name="bronze",
    description="Serie nacional empalmada del ISUP (INE, base 2018=100) en bronze.ine_isup.",
)
def ine_isup() -> MaterializeResult:
    downloaded = download_isup()
    series = parse_isup(downloaded.path)
    rows = load_isup(series, load_settings().warehouse_path)
    return MaterializeResult(
        metadata={
            "rows": rows,
            "ultimo_mes": series.published_month.isoformat(),
            "publicado": series.published_label,
            "sha256": downloaded.sha256,
            "nbytes": downloaded.nbytes,
        }
    )
