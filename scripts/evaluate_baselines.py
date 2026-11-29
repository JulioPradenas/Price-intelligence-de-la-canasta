"""Evalúa data/interim/baselines_cv.parquet, imprime las tablas de resultados y registra un run de MLflow por modelo.

    uv run python scripts/evaluate_baselines.py

MLflow usa sqlite local (mlflow.db, gitignored): `uv run mlflow ui --backend-store-uri sqlite:///mlflow.db`.
"""

from pathlib import Path

import mlflow
import pandas as pd

from pic.forecasting.metrics import LEVELS, evaluate

ROOT = Path(__file__).resolve().parents[1]
MODELS = ["Naive", "SeasonalNaive", "AutoETS", "AutoARIMA"]
EXPERIMENT = "baselines"


def main() -> None:
    forecasts = pd.read_parquet(ROOT / "data/interim/baselines_cv.parquet")
    panel = pd.read_parquet(ROOT / "data/interim/panel_nixtla.parquet")
    results = evaluate(forecasts, panel, MODELS, LEVELS)
    results.to_csv(ROOT / "data/interim/baselines_metricas.csv", index=False)

    mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
    mlflow.set_experiment(EXPERIMENT)
    n_series = forecasts["unique_id"].nunique()
    for model in MODELS:
        overall = results[(results["modelo"] == model) & (results["h"] == "todos")].iloc[0]
        by_horizon = results[(results["modelo"] == model) & (results["h"] != "todos")]
        with mlflow.start_run(run_name=model):
            mlflow.log_params({"modelo": model, "h": 8, "n_windows": 12, "step_size": 4, "n_series": n_series, "niveles": "80,90"})
            mlflow.log_metrics({k: float(v) for k, v in overall.items() if k not in ("modelo", "h")})
            for _, row in by_horizon.iterrows():
                mlflow.log_metric(f"mase_h{int(row['h'])}", float(row["mase"]))
            mlflow.log_artifact(str(ROOT / "data/interim/baselines_metricas.csv"))

    cols = ["modelo", "mase", "crps_aprox", "cobertura_80", "cobertura_90", "pinball_0.5"]
    print(results[results["h"] == "todos"][cols].to_string(index=False))
    print(results[results["h"] != "todos"].pivot(index="h", columns="modelo", values="mase").round(3).to_string())


if __name__ == "__main__":
    main()
