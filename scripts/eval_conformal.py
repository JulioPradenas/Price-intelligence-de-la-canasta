"""Aplica conformal con calibración pooled a los 4 baselines y al LightGBM global, y compara con las mismas semanas evaluadas.

    uv run python scripts/eval_conformal.py [--by grupo]

Los primeros orígenes sirven solo para calibrar: todos los modelos se evalúan sobre los mismos orígenes con intervalo.
"""

import argparse
from pathlib import Path

import mlflow
import pandas as pd

from pic.forecasting.conformal import conformal_intervals
from pic.forecasting.metrics import evaluate

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data/interim"
BASELINES = ["Naive", "SeasonalNaive", "AutoETS", "AutoARIMA"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--by", nargs="*", default=[])
    parser.add_argument("--tag", default="pooled_h")
    parser.add_argument("--global-run", default="global_default", dest="global_run")
    args = parser.parse_args()

    panel = pd.read_parquet(INTERIM / "panel_nixtla.parquet")
    meta = pd.read_parquet(INTERIM / "series_meta.parquet")[["unique_id", *args.by]]
    base = pd.read_parquet(INTERIM / "baselines_cv.parquet")[["unique_id", "ds", "cutoff", "y", *BASELINES]]
    glob = pd.read_parquet(INTERIM / f"{args.global_run}_cv.parquet")[["unique_id", "ds", "cutoff", "LGBM"]]
    forecasts = base.merge(glob, on=["unique_id", "ds", "cutoff"]).merge(meta, on="unique_id")
    models = [*BASELINES, "LGBM"]
    for model in models:
        forecasts = conformal_intervals(forecasts, model, by=args.by)
    evaluated = forecasts.dropna(subset=[f"{m}-lo-80" for m in models])
    print(f"orígenes evaluados: {evaluated['cutoff'].nunique()} de {forecasts['cutoff'].nunique()}  filas: {len(evaluated)}")
    results = evaluate(evaluated, panel, models)
    results.to_csv(INTERIM / f"conformal_{args.tag}_metricas.csv", index=False)
    evaluated.to_parquet(INTERIM / f"conformal_{args.tag}_cv.parquet", index=False)

    mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
    mlflow.set_experiment("conformal")
    for model in models:
        row = results[(results["modelo"] == model) & (results["h"] == "todos")].iloc[0]
        with mlflow.start_run(run_name=f"{model}_{args.tag}"):
            mlflow.log_params({"modelo": model, "calibracion": f"h {' '.join(args.by)}".strip(), "origenes": evaluated["cutoff"].nunique()})
            mlflow.log_metrics({k: float(v) for k, v in row.items() if k not in ("modelo", "h")})
    print(
        results[results["h"] == "todos"][["modelo", "mase", "crps_aprox", "cobertura_80", "cobertura_90"]].round(3).to_string(index=False)
    )


if __name__ == "__main__":
    main()
