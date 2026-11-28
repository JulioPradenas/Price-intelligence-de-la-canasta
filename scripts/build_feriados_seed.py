"""Genera dbt/pic_dbt/seeds/feriados_chile.csv con los feriados de Chile 2008-2027 desde la librería `holidays`.

    uv run python scripts/build_feriados_seed.py
"""

from pathlib import Path

import holidays
import pandas as pd

SEED = Path(__file__).resolve().parents[1] / "dbt/pic_dbt/seeds/feriados_chile.csv"
YEARS = range(2008, 2028)


def build() -> pd.DataFrame:
    calendar = holidays.Chile(years=YEARS)
    frame = pd.DataFrame(sorted(calendar.items()), columns=["fecha", "nombre"])
    frame["fecha"] = pd.to_datetime(frame["fecha"])
    frame["es_dia_semana"] = frame["fecha"].dt.dayofweek < 5
    frame["fecha"] = frame["fecha"].dt.strftime("%Y-%m-%d")
    return frame


if __name__ == "__main__":
    seed = build()
    seed.to_csv(SEED, index=False)
    print(f"feriados: {len(seed)} ({seed['fecha'].min()} a {seed['fecha'].max()}), en día de semana: {seed['es_dia_semana'].sum()}")
