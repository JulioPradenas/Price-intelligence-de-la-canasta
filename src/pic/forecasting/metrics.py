"""Métricas de evaluación del backtest: MASE, pinball por cuantil, CRPS aproximado y cobertura de intervalos.

Todas se calculan solo sobre semanas observadas (no imputadas). La escala del MASE de cada (serie, cutoff) usa solo datos hasta ese cutoff.
"""

import numpy as np
import pandas as pd

LEVELS = (80, 90)


def quantile_columns(model: str, levels: tuple[int, ...] = LEVELS) -> dict[float, str]:
    """Cuantil -> columna: la mediana es la predicción puntual y los intervalos de nivel L dan los cuantiles (1-L)/2 y 1-(1-L)/2."""
    columns = {0.5: model}
    for level in levels:
        tail = (1 - level / 100) / 2
        columns[round(tail, 4)] = f"{model}-lo-{level}"
        columns[round(1 - tail, 4)] = f"{model}-hi-{level}"
    return dict(sorted(columns.items()))


def mase_scale(panel: pd.DataFrame, cutoffs: pd.DataFrame) -> pd.DataFrame:
    """Media del |diferencia a 1 semana| de cada serie con datos hasta cada cutoff (escala del MASE, naive de 1 paso)."""
    ordered = panel.sort_values(["unique_id", "ds"]).copy()
    ordered["abs_diff"] = ordered.groupby("unique_id")["y"].diff().abs()
    ordered["cum_sum"] = ordered.groupby("unique_id")["abs_diff"].cumsum()
    ordered["cum_n"] = ordered.groupby("unique_id")["abs_diff"].cumcount()
    ordered["scale"] = ordered["cum_sum"] / ordered["cum_n"].replace(0, np.nan)
    scale = ordered[["unique_id", "ds", "scale"]].rename(columns={"ds": "cutoff"})
    return cutoffs.merge(scale, on=["unique_id", "cutoff"], how="left")


def attach_observed_flag(forecasts: pd.DataFrame, panel: pd.DataFrame) -> pd.DataFrame:
    flag = panel[["unique_id", "ds", "es_imputado"]]
    merged = forecasts.merge(flag, on=["unique_id", "ds"], how="left")
    return merged[~merged["es_imputado"].fillna(False)].drop(columns="es_imputado")


def pinball(y: np.ndarray, q_hat: np.ndarray, tau: float) -> np.ndarray:
    diff = y - q_hat
    return np.maximum(tau * diff, (tau - 1) * diff)


def evaluate(forecasts: pd.DataFrame, panel: pd.DataFrame, models: list[str], levels: tuple[int, ...] = LEVELS) -> pd.DataFrame:
    """Una fila por (modelo, horizonte): MASE, pinball medio por cuantil, CRPS aproximado y cobertura de cada nivel."""
    data = attach_observed_flag(forecasts, panel)
    data = data.merge(mase_scale(panel, data[["unique_id", "cutoff"]].drop_duplicates()), on=["unique_id", "cutoff"], how="left")
    data["h"] = (data["ds"] - data["cutoff"]).dt.days // 7
    rows = []
    for model in models:
        columns = quantile_columns(model, levels)
        for horizon, part in [*data.groupby("h"), ("todos", data)]:
            y = part["y"].to_numpy()
            row = {"modelo": model, "h": horizon, "n": len(part)}
            row["mase"] = float(np.nanmean(np.abs(y - part[model].to_numpy()) / part["scale"].to_numpy()))
            losses = {tau: pinball(y, part[column].to_numpy(), tau) for tau, column in columns.items()}
            for tau, loss in losses.items():
                row[f"pinball_{tau}"] = float(loss.mean())
            row["crps_aprox"] = float(2 * np.mean([loss.mean() for loss in losses.values()]))
            for level in levels:
                inside = (y >= part[f"{model}-lo-{level}"].to_numpy()) & (y <= part[f"{model}-hi-{level}"].to_numpy())
                row[f"cobertura_{level}"] = float(inside.mean())
            rows.append(row)
    return pd.DataFrame(rows)
