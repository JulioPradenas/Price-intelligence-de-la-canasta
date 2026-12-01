from pathlib import Path

import pandas as pd
import pytest

SEED = Path(__file__).parents[1] / "dbt/pic_dbt/seeds/feriados_chile.csv"


@pytest.fixture(scope="module")
def feriados() -> pd.DataFrame:
    frame = pd.read_csv(SEED, parse_dates=["fecha"])
    frame["anio"] = frame["fecha"].dt.year
    return frame


def test_covers_2008_to_2027(feriados):
    assert feriados["anio"].min() == 2008
    assert feriados["anio"].max() == 2027


@pytest.mark.parametrize("name", ["Año Nuevo", "Navidad", "Día de la Independencia", "Viernes Santo"])
def test_every_year_has_the_core_holidays(feriados, name):
    years = set(feriados.loc[feriados["nombre"] == name, "anio"])

    assert years == set(range(2008, 2028))
