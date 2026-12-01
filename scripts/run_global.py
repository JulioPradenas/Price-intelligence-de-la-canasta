"""Backtest del modelo global LightGBM y registro en MLflow.

uv run python scripts/run_global.py            # sin intervalos
uv run python scripts/run_global.py --conformal  # con intervalos conformales 80/90
"""

import argparse
import json
import os
import time
from pathlib import Path

for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(variable, "1")

import mlflow  # noqa: E402
import pandas as pd  # noqa: E402
from mlforecast.utils import PredictionIntervals  # noqa: E402

from pic.forecasting.backtest import assert_no_leakage  # noqa: E402
from pic.forecasting.global_model import DEFAULT_PARAMS, MODEL_NAME, backtest_global  # noqa: E402
from pic.forecasting.metrics import evaluate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data/interim"
LEVELS = [80, 90]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--conformal", action="store_true")
    parser.add_argument("--tag", default="default")
    parser.add_argument("--params", type=Path, help="JSON con hiperparámetros (p. ej. data/interim/best_params.json)")
    args = parser.parse_args()
    params = json.loads(args.params.read_text()) if args.params else None

    frame = pd.read_parquet(INTERIM / "model_frame.parquet")
    panel = pd.read_parquet(INTERIM / "panel_nixtla.parquet")
    intervals = PredictionIntervals(n_windows=3, h=8) if args.conformal else None
    started = time.time()
    forecasts = backtest_global(frame, params=params, prediction_intervals=intervals, level=LEVELS if args.conformal else None)
    minutes = (time.time() - started) / 60
    assert_no_leakage(forecasts, panel)
    name = f"global_{args.tag}"
    forecasts.to_parquet(INTERIM / f"{name}_cv.parquet", index=False)

    levels = tuple(LEVELS) if args.conformal else ()
    results = evaluate(forecasts, panel, [MODEL_NAME], levels)
    results.to_csv(INTERIM / f"{name}_metricas.csv", index=False)
    overall = results[results["h"] == "todos"].iloc[0]

    mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
    mlflow.set_experiment("global_lgbm")
    with mlflow.start_run(run_name=name):
        mlflow.log_params({**DEFAULT_PARAMS, **(params or {}), "conformal": args.conformal, "tag": args.tag, "minutos": round(minutes, 1)})
        mlflow.log_metrics({k: float(v) for k, v in overall.items() if k not in ("modelo", "h")})
        for _, row in results[results["h"] != "todos"].iterrows():
            mlflow.log_metric(f"mase_h{int(row['h'])}", float(row["mase"]))
        mlflow.log_artifact(str(INTERIM / f"{name}_metricas.csv"))
    print(f"{name}: {len(forecasts)} filas en {minutes:.1f} min")
    print(results.filter(regex="^(modelo|h|mase|crps|cobertura)").round(3).to_string(index=False))


if __name__ == "__main__":
    main()
