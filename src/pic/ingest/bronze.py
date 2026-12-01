from datetime import UTC, datetime
from pathlib import Path

import duckdb

BRONZE_SCHEMA = "bronze"
CONSUMIDOR_TABLE = f"{BRONZE_SCHEMA}.odepa_consumidor"
MAYORISTA_TABLE = f"{BRONZE_SCHEMA}.odepa_mayorista"


INDICADORES_TABLE = f"{BRONZE_SCHEMA}.indicadores"
INE_ISUP_TABLE = f"{BRONZE_SCHEMA}.ine_isup"
INE_ISUP_REGIONES_TABLE = f"{BRONZE_SCHEMA}.ine_isup_regiones"


def replace_table(con: duckdb.DuckDBPyConnection, frame, table: str, ingested_at: datetime | None = None) -> int:
    """Reemplaza `table` completa con `frame` (fuentes sin particiones por año) y agrega `_ingested_at`."""
    ingested_at = ingested_at or datetime.now(UTC)
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {BRONZE_SCHEMA}")
    con.register("_frame", frame)
    try:
        con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT *, CAST(? AS TIMESTAMPTZ) AS _ingested_at FROM _frame", [ingested_at])
    finally:
        con.unregister("_frame")
    return con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def _quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def load_year(
    con: duckdb.DuckDBPyConnection,
    csv_path: Path,
    year: int,
    ingested_at: datetime | None = None,
    table: str = CONSUMIDOR_TABLE,
) -> int:
    """Reemplaza las filas de `year` en `table` con el contenido del CSV. Todo como texto: bronze no interpreta tipos."""
    ingested_at = ingested_at or datetime.now(UTC)
    con.execute(f"CREATE SCHEMA IF NOT EXISTS {BRONZE_SCHEMA}")
    con.execute("CREATE OR REPLACE TEMP TABLE _stage AS SELECT * FROM read_csv(?, header = true, all_varchar = true)", [str(csv_path)])
    stage_columns = [row[0] for row in con.execute("DESCRIBE _stage").fetchall()]
    exists = con.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema || '.' || table_name = ?", [table]).fetchone()[
        0
    ]

    con.execute("BEGIN")
    try:
        if not exists:
            con.execute(
                f"CREATE TABLE {table} AS SELECT *, CAST(NULL AS INTEGER) AS _source_year, CAST(NULL AS TIMESTAMPTZ) AS _ingested_at "
                "FROM _stage WHERE false"
            )
        else:
            known = {row[0] for row in con.execute(f"DESCRIBE {table}").fetchall()}
            for column in stage_columns:
                if column not in known:
                    con.execute(f"ALTER TABLE {table} ADD COLUMN {_quote(column)} VARCHAR")
        con.execute(f"DELETE FROM {table} WHERE _source_year = ?", [year])
        con.execute(f"INSERT INTO {table} BY NAME SELECT *, ? AS _source_year, ? AS _ingested_at FROM _stage", [year, ingested_at])
        loaded = con.execute(f"SELECT count(*) FROM {table} WHERE _source_year = ?", [year]).fetchone()[0]
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    finally:
        con.execute("DROP TABLE IF EXISTS _stage")
    return loaded
