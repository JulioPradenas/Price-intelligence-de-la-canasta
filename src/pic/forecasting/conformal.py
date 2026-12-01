"""Intervalos conformales split sobre el log del precio, calibrados con residuales de orígenes anteriores.

Para cada origen se calibra solo con pronósticos cuyo precio objetivo ya era conocido en ese cutoff (`ds <= cutoff`),
agrupados por horizonte (y opcionalmente por un atributo de la serie).
El intervalo es `yhat * exp(+-q)`, con q el cuantil con corrección de muestra finita del |log(y / yhat)|.
"""

import numpy as np
import pandas as pd

MIN_CALIBRATION = 200


def finite_sample_quantile(scores: np.ndarray, level: int) -> float:
    n = len(scores)
    rank = min(int(np.ceil((n + 1) * level / 100)), n)
    return float(np.partition(scores, rank - 1)[rank - 1])


def conformal_intervals(
    forecasts: pd.DataFrame,
    model: str,
    levels: tuple[int, ...] = (80, 90),
    by: list[str] | None = None,
    min_calibration: int = MIN_CALIBRATION,
) -> pd.DataFrame:
    """Pronósticos con columnas `{model}-lo-{L}` y `{model}-hi-{L}`.

    Los orígenes sin calibración suficiente quedan sin intervalo.
    """
    by = by or []
    data = forecasts.copy()
    data["h"] = (data["ds"] - data["cutoff"]).dt.days // 7
    data["score"] = np.abs(np.log(data["y"]) - np.log(data[model]))
    pieces = []
    for cutoff, current in data.groupby("cutoff", sort=True):
        known = data[(data["cutoff"] < cutoff) & (data["ds"] <= cutoff)]
        current = current.copy()
        for level in levels:
            current[f"{model}-lo-{level}"] = np.nan
            current[f"{model}-hi-{level}"] = np.nan
        for keys, part in current.groupby(["h", *by]):
            keys = keys if isinstance(keys, tuple) else (keys,)
            calibration = known
            for column, value in zip(["h", *by], keys, strict=True):
                calibration = calibration[calibration[column] == value]
            if len(calibration) < min_calibration:
                continue
            scores = calibration["score"].to_numpy()
            for level in levels:
                width = np.exp(finite_sample_quantile(scores, level))
                current.loc[part.index, f"{model}-lo-{level}"] = part[model] / width
                current.loc[part.index, f"{model}-hi-{level}"] = part[model] * width
        pieces.append(current)
    return pd.concat(pieces).drop(columns=["h", "score"]).sort_index()
