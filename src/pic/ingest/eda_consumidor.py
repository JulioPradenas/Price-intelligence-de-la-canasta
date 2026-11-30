import csv
import itertools
import re
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

TABLE = "bronze.odepa_consumidor"
AUDIT_COLUMNS = ("_source_year", "_ingested_at")
CARDINALITY_COLUMNS = ("Producto", "Region", "Tipo de punto monitoreo")
YEAR_FILE = re.compile(r"precio_consumidor_(\d{4})\.csv$")
_COLUMN_NAME = re.compile(r"^[\w .]+$", re.UNICODE)


@dataclass(frozen=True)
class ColumnChange:
    year: int
    previous_year: int
    added: tuple[str, ...]
    removed: tuple[str, ...]
    reordered: bool


def read_csv_headers(raw_dir: Path) -> dict[int, tuple[str, ...]]:
    headers: dict[int, tuple[str, ...]] = {}
    for path in sorted(raw_dir.glob("precio_consumidor_*.csv")):
        match = YEAR_FILE.fullmatch(path.name)
        if match is None:
            continue
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            header = tuple(next(csv.reader(handle)))
        year = int(match.group(1))
        if year in headers:
            raise ValueError(f"más de un CSV para el año {year}")
        headers[year] = header
    if not headers:
        raise FileNotFoundError(f"no hay CSV de precios al consumidor en {raw_dir}")
    return dict(sorted(headers.items()))


def column_changes(headers: dict[int, tuple[str, ...]]) -> list[ColumnChange]:
    years = sorted(headers)
    changes: list[ColumnChange] = []
    for previous, year in itertools.pairwise(years):
        before = headers[previous]
        after = headers[year]
        added = tuple(column for column in after if column not in before)
        removed = tuple(column for column in before if column not in after)
        reordered = before != after and not added and not removed
        if added or removed or reordered:
            changes.append(ColumnChange(year, previous, added, removed, reordered))
    return changes


def columns_whose_fill_changes(nulls_by_year: pd.DataFrame) -> list[str]:
    changed: list[str] = []
    for column, group in nulls_by_year.groupby("columna", sort=True):
        fully_null = group["nulos"] == group["filas"]
        if fully_null.any() and not fully_null.all():
            changed.append(str(column))
    return changed


def shape(warehouse: Path) -> pd.DataFrame:
    with duckdb.connect(str(warehouse), read_only=True) as con:
        frame = con.execute(
            f"""
            SELECT _source_year AS anio, count(*) AS filas
            FROM {TABLE}
            GROUP BY 1
            ORDER BY 1
            """
        ).fetchdf()
    return frame


def storage_dtypes(warehouse: Path) -> pd.DataFrame:
    with duckdb.connect(str(warehouse), read_only=True) as con:
        described = con.execute(f"DESCRIBE {TABLE}").fetchdf()
    return described.rename(columns={"column_name": "columna", "column_type": "dtype_almacenado"})[
        ["columna", "dtype_almacenado"]
    ]


def logical_dtypes(warehouse: Path) -> pd.DataFrame:
    stored = storage_dtypes(warehouse)
    columns = [column for column in stored["columna"] if column not in AUDIT_COLUMNS]
    select_list = []
    for column in columns:
        quoted = _quote_ident(column)
        select_list.append(
            f"""
            count({quoted}) AS "{column}__n",
            count({quoted}) FILTER (WHERE regexp_full_match({quoted}, '^-?\\d+$')) AS "{column}__int",
            count({quoted}) FILTER (WHERE regexp_full_match({quoted}, '^\\d{{4}}-\\d{{2}}-\\d{{2}}$')) AS "{column}__date",
            count({quoted}) FILTER (WHERE regexp_full_match({quoted}, '^-?\\d+,\\d+$')) AS "{column}__decimal"
            """
        )
    with duckdb.connect(str(warehouse), read_only=True) as con:
        row = con.execute(f"SELECT {', '.join(select_list)} FROM {TABLE}").fetchone()
    labels = []
    index = 0
    for column in columns:
        present, as_int, as_date, as_decimal = row[index : index + 4]
        index += 4
        labels.append({"columna": column, "dtype_logico": _label(present, as_int, as_date, as_decimal)})
    logical = pd.DataFrame(labels)
    return stored.merge(logical, on="columna", how="left")


def nulls_by_year(warehouse: Path) -> pd.DataFrame:
    stored = storage_dtypes(warehouse)
    columns = [column for column in stored["columna"] if column not in AUDIT_COLUMNS]
    null_exprs = ", ".join(
        f'count(*) - count({_quote_ident(column)}) AS "{column}"' for column in columns
    )
    with duckdb.connect(str(warehouse), read_only=True) as con:
        wide = con.execute(
            f"""
            SELECT _source_year AS anio, count(*) AS filas, {null_exprs}
            FROM {TABLE}
            GROUP BY 1
            ORDER BY 1
            """
        ).fetchdf()
    long = wide.melt(id_vars=["anio", "filas"], var_name="columna", value_name="nulos")
    long["nulos_pct"] = (long["nulos"] / long["filas"] * 100).round(1)
    return long.sort_values(["anio", "columna"]).reset_index(drop=True)


def schema_by_year(warehouse: Path, raw_dir: Path) -> pd.DataFrame:
    headers = read_csv_headers(raw_dir)
    nulls = nulls_by_year(warehouse)
    rows = []
    for year, header in headers.items():
        year_nulls = nulls[nulls["anio"] == year]
        if year_nulls.empty:
            raise ValueError(f"el warehouse no tiene filas para {year}")
        fully_null = tuple(year_nulls.loc[year_nulls["nulos"] == year_nulls["filas"], "columna"])
        rows.append(
            {
                "anio": year,
                "filas": int(year_nulls["filas"].iloc[0]),
                "n_columnas": len(header),
                "columnas": ", ".join(header),
                "columnas_todo_nulo": ", ".join(fully_null),
            }
        )
    return pd.DataFrame(rows)


def cardinality_by_year(warehouse: Path) -> pd.DataFrame:
    exprs = ", ".join(
        f'count(DISTINCT {_quote_ident(column)}) AS "{_cardinality_name(column)}"'
        for column in CARDINALITY_COLUMNS
    )
    with duckdb.connect(str(warehouse), read_only=True) as con:
        return con.execute(
            f"""
            SELECT _source_year AS anio, {exprs}
            FROM {TABLE}
            GROUP BY 1
            ORDER BY 1
            """
        ).fetchdf()


def value_counts(warehouse: Path, column: str) -> pd.DataFrame:
    quoted = _quote_ident(column)
    with duckdb.connect(str(warehouse), read_only=True) as con:
        frame = con.execute(
            f"""
            SELECT {quoted} AS valor, count(*) AS filas
            FROM {TABLE}
            GROUP BY 1
            ORDER BY filas DESC, valor
            """
        ).fetchdf()
    frame.insert(0, "columna", column)
    return frame


def _label(present: int, as_int: int, as_date: int, as_decimal: int) -> str:
    if present == 0:
        return "vacio"
    if as_int == present:
        return "entero"
    if as_date == present:
        return "fecha"
    if as_decimal == present:
        return "decimal_coma"
    return "texto"


def _cardinality_name(column: str) -> str:
    return {
        "Producto": "productos",
        "Region": "regiones",
        "Tipo de punto monitoreo": "tipos_punto",
    }[column]


def _quote_ident(name: str) -> str:
    if _COLUMN_NAME.fullmatch(name) is None:
        raise ValueError(f"columna no permitida: {name!r}")
    return '"' + name.replace('"', '""') + '"'
