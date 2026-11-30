import fcntl
from datetime import UTC, date, datetime
from pathlib import Path

import duckdb
from dagster import MaterializeResult, asset

from pic.config import load_settings
from pic.ingest.mindicador import CODES, IndicatorPoint, fetch_history

TABLE = "bronze.indicadores"


def load_indicadores(
    points: tuple[IndicatorPoint, ...] | list[IndicatorPoint],
    warehouse_path: Path,
    *,
    ingested_at: datetime | None = None,
) -> int:
    if not points:
        raise RuntimeError("mindicador no trajo observaciones")
    when = ingested_at or datetime.now(UTC)
    return _replace(warehouse_path, tuple(points), when)


def latest_by_indicator(warehouse_path: Path) -> dict[str, date]:
    if not warehouse_path.exists():
        return {}
    with duckdb.connect(str(warehouse_path), read_only=True) as con:
        rows = con.execute(f"SELECT indicador, max(fecha) FROM {TABLE} GROUP BY 1 ORDER BY 1").fetchall()
    latest: dict[str, date] = {}
    for code, value in rows:
        latest[str(code)] = value if isinstance(value, date) else value.date()
    return latest


def _replace(warehouse_path: Path, points: tuple[IndicatorPoint, ...], ingested_at: datetime) -> int:
    warehouse_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = warehouse_path.with_name(warehouse_path.name + ".lock")
    payload = [(point.codigo, point.nombre, point.unidad_medida, point.fecha, point.valor, ingested_at) for point in points]
    with lock_path.open("a") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            with duckdb.connect(str(warehouse_path)) as con:
                con.execute("CREATE SCHEMA IF NOT EXISTS bronze")
                con.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS {TABLE} (
                        indicador VARCHAR,
                        nombre VARCHAR,
                        unidad_medida VARCHAR,
                        fecha DATE,
                        valor DOUBLE,
                        _ingested_at TIMESTAMPTZ
                    )
                    """
                )
                con.execute("BEGIN")
                try:
                    con.execute(f"DELETE FROM {TABLE}")
                    con.executemany(
                        f"""
                        INSERT INTO {TABLE} (indicador, nombre, unidad_medida, fecha, valor, _ingested_at)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        payload,
                    )
                    loaded = con.execute(f"SELECT count(*) FROM {TABLE}").fetchone()[0]
                    con.execute("COMMIT")
                except Exception:
                    con.execute("ROLLBACK")
                    raise
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
    if loaded != len(points):
        raise RuntimeError(f"se leyeron {len(points)} observaciones y quedaron {loaded} en {TABLE}")
    return int(loaded)


@asset(
    group_name="bronze",
    description="Dólar observado, UF e IPC de mindicador.cl desde 2008 hasta el último dato publicado, en bronze.indicadores.",
)
def indicadores() -> MaterializeResult:
    points = fetch_history()
    rows = load_indicadores(points, load_settings().warehouse_path)
    latest = {}
    for point in points:
        current = latest.get(point.codigo)
        if current is None or point.fecha > current:
            latest[point.codigo] = point.fecha
    return MaterializeResult(
        metadata={
            "rows": rows,
            **{f"ultimo_{code}": latest[code].isoformat() for code in CODES},
        }
    )
