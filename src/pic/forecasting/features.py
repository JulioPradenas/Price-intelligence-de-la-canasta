"""Features del modelo global (mlforecast).

Sin leakage por construcción: las covariables externas que no se conocen a futuro (precio mayorista, dólar) entran rezagadas `EXOG_LAG`
semanas, igual al horizonte máximo. Para pronosticar a h <= 8 semanas, el valor de la semana ds - 8 ya está observado en el origen.
Las covariables de calendario se conocen a futuro (dim_calendario llega a 2027-12).
"""

import duckdb
import numpy as np
import pandas as pd

EXOG_LAG = 8
CALENDAR_COLUMNS = ["dias_feriado", "semana_fiestas_patrias", "semana_navidad", "semana_ano_nuevo", "semana_santa"]
STATIC_COLUMNS = ["region_id", "tipo_punto", "grupo", "producto_base", "unidad_base"]
EXOG_COLUMNS = [*CALENDAR_COLUMNS, "log_mayorista_lag", "log_dolar_lag"]

CALENDAR_QUERY = """
    SELECT CAST(semana_inicio AS TIMESTAMP) AS ds, dias_feriado,
           CAST(semana_fiestas_patrias AS INT) AS semana_fiestas_patrias, CAST(semana_navidad AS INT) AS semana_navidad,
           CAST(semana_ano_nuevo AS INT) AS semana_ano_nuevo, CAST(semana_santa AS INT) AS semana_santa
    FROM silver.dim_calendario
"""
# precio mayorista nacional por producto y unidad, ponderado por volumen
WHOLESALE_QUERY = """
    SELECT CAST(semana_inicio AS TIMESTAMP) AS ds, producto_consumidor AS producto_base, unidad_consumidor AS unidad,
           sum(precio_mayorista_base * volumen_base) / sum(volumen_base) AS precio_mayorista
    FROM silver.int_mayorista_semanal
    WHERE volumen_base > 0 AND precio_mayorista_base > 0
    GROUP BY 1, 2, 3
"""
DOLLAR_QUERY = """
    SELECT CAST(date_trunc('week', CAST(fecha AS DATE)) AS TIMESTAMP) AS ds, avg(CAST(valor AS DOUBLE)) AS dolar
    FROM bronze.indicadores WHERE codigo = 'dolar' GROUP BY 1
"""


def shift_weeks(frame: pd.DataFrame, value: str, key: list[str], weeks: int = EXOG_LAG) -> pd.DataFrame:
    """Mueve `value` `weeks` semanas hacia adelante: el valor de ds queda disponible en ds + weeks."""
    shifted = frame.copy()
    shifted["ds"] = shifted["ds"] + pd.Timedelta(weeks=weeks)
    return shifted[[*key, "ds", value]]


def build_exog(con: duckdb.DuckDBPyConnection, meta: pd.DataFrame, last_week: pd.Timestamp, horizon: int = EXOG_LAG) -> pd.DataFrame:
    """Tabla (unique_id, ds) con covariables desde la primera semana del panel hasta `last_week + horizon` semanas."""
    calendar = con.execute(CALENDAR_QUERY).df()
    wholesale = shift_weeks(con.execute(WHOLESALE_QUERY).df(), "precio_mayorista", ["producto_base", "unidad"])
    dollar = shift_weeks(con.execute(DOLLAR_QUERY).df(), "dolar", [])
    weeks = pd.date_range(calendar["ds"].min(), last_week + pd.Timedelta(weeks=horizon), freq="7D")
    grid = pd.DataFrame({"ds": weeks}).merge(calendar, on="ds", how="left")
    grid = grid.merge(dollar, on="ds", how="left")
    grid["log_dolar_lag"] = np.log(grid["dolar"])
    grid = grid.drop(columns="dolar")
    series = meta[["unique_id", "producto_base", "unidad"]]
    exog = series.merge(grid, how="cross")
    exog = exog.merge(wholesale, on=["producto_base", "unidad", "ds"], how="left")
    exog["log_mayorista_lag"] = np.log(exog["precio_mayorista"])
    return exog[["unique_id", "ds", *EXOG_COLUMNS]]


def build_model_frame(panel: pd.DataFrame, meta: pd.DataFrame, exog: pd.DataFrame) -> pd.DataFrame:
    """Panel con y en log, covariables dinámicas y atributos estáticos como categóricas."""
    frame = panel[["unique_id", "ds", "y", "es_imputado"]].copy()
    frame["y"] = np.log(frame["y"])
    frame = frame.merge(exog, on=["unique_id", "ds"], how="left")
    frame = frame.merge(meta[["unique_id", *STATIC_COLUMNS]], on="unique_id", how="left")
    for column in STATIC_COLUMNS:
        frame[column] = frame[column].astype("category")
    return frame
