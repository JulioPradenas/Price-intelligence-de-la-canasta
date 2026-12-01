"""Tuning acotado del LightGBM global con Optuna (30 trials), sobre ventanas anteriores a los orígenes de la comparación final.

    uv run python scripts/tune_global.py

Los datos se truncan en el primer cutoff del backtest final (2025-11-24): el tuning evalúa 4 orígenes con objetivos <= esa fecha,
así que no ve ningún objetivo de los 12 orígenes con los que se compara. Estudio persistido en sqlite (se puede reanudar).
"""

import json
import os
import time
from pathlib import Path

for variable in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(variable, "1")

import mlflow  # noqa: E402
import optuna  # noqa: E402
import pandas as pd  # noqa: E402

from pic.forecasting.global_model import DEFAULT_PARAMS, MODEL_NAME, backtest_global  # noqa: E402
from pic.forecasting.metrics import evaluate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data/interim"
N_TRIALS = 30
N_WINDOWS = 4


def suggest(trial: optuna.Trial) -> dict:
    return {
        "num_leaves": trial.suggest_int("num_leaves", 15, 255, log=True),
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.15, log=True),
        "n_estimators": trial.suggest_int("n_estimators", 200, 900, step=100),
        "min_child_samples": trial.suggest_int("min_child_samples", 10, 200, log=True),
        "subsample": trial.suggest_float("subsample", 0.5, 1.0),
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.5, 1.0),
        "reg_lambda": trial.suggest_float("reg_lambda", 1e-3, 10.0, log=True),
    }


def main() -> None:
    frame = pd.read_parquet(INTERIM / "model_frame.parquet")
    panel = pd.read_parquet(INTERIM / "panel_nixtla.parquet")
    first_final_cutoff = pd.read_parquet(INTERIM / "baselines_cv.parquet", columns=["cutoff"])["cutoff"].min()
    frame = frame[frame["ds"] <= first_final_cutoff]
    panel = panel[panel["ds"] <= first_final_cutoff]

    def objective(trial: optuna.Trial) -> float:
        forecasts = backtest_global(frame, params=suggest(trial), n_windows=N_WINDOWS)
        results = evaluate(forecasts, panel, [MODEL_NAME], ())
        return float(results[results["h"] == "todos"]["mase"].iloc[0])

    study = optuna.create_study(
        study_name="lgbm_global",
        storage=f"sqlite:///{INTERIM / 'optuna.db'}",
        load_if_exists=True,
        direction="minimize",
        sampler=optuna.samplers.TPESampler(seed=0),
    )
    default_forecasts = backtest_global(frame, params=None, n_windows=N_WINDOWS)
    default_results = evaluate(default_forecasts, panel, [MODEL_NAME], ())
    default_mase = float(default_results[default_results["h"] == "todos"]["mase"].iloc[0])
    started = time.time()
    study.optimize(objective, n_trials=max(0, N_TRIALS - len(study.trials)))
    best = {**DEFAULT_PARAMS, **study.best_params}
    (INTERIM / "best_params.json").write_text(json.dumps(best, indent=2))

    mlflow.set_tracking_uri(f"sqlite:///{ROOT / 'mlflow.db'}")
    mlflow.set_experiment("global_lgbm")
    with mlflow.start_run(run_name="tuning_optuna"):
        mlflow.log_params({**study.best_params, "n_trials": len(study.trials), "ventanas_tuning": N_WINDOWS})
        mlflow.log_metrics({"mase_default_tuning": default_mase, "mase_best_tuning": study.best_value})
        mlflow.log_artifact(str(INTERIM / "best_params.json"))
    print(f"truncado en {first_final_cutoff.date()}  trials: {len(study.trials)}  minutos: {(time.time() - started) / 60:.1f}")
    print(f"MASE default {default_mase:.4f}  mejor {study.best_value:.4f}  ({(1 - study.best_value / default_mase):.2%} mejor)")
    print(json.dumps(study.best_params, indent=2))


if __name__ == "__main__":
    main()
