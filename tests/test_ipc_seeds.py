from pathlib import Path

import pandas as pd
import pytest

SEEDS = Path(__file__).parents[1] / "dbt/pic_dbt/seeds"
FOOD_DIVISION_WEIGHT = 22.15348  # INE, Manual Metodológico IPC base 2023, Anexo 2


@pytest.fixture(scope="module")
def weights() -> pd.DataFrame:
    return pd.read_csv(SEEDS / "ponderadores_ipc.csv", dtype={"codigo_producto": str})


@pytest.fixture(scope="module")
def mapping() -> pd.DataFrame:
    return pd.read_csv(SEEDS / "mapa_odepa_ipc.csv", dtype={"codigo_producto_ipc": str}).fillna("")


def test_product_weights_add_up_to_the_food_division(weights):
    assert weights["ponderacion_pct"].sum() == pytest.approx(FOOD_DIVISION_WEIGHT, abs=0.01)
    assert weights["ponderacion_pct_alimentos"].sum() == pytest.approx(100, abs=0.01)


def test_product_codes_are_unique_and_all_in_division_one(weights):
    assert weights["codigo_producto"].is_unique
    assert weights["codigo_producto"].str.startswith("1.").all()


def test_every_mapped_code_exists_in_weights(weights, mapping):
    mapped = set(mapping["codigo_producto_ipc"]) - {""}

    assert mapped <= set(weights["codigo_producto"])


def test_each_odepa_product_maps_once(mapping):
    assert not mapping.duplicated(["grupo_odepa", "producto_odepa"]).any()


def test_food_weight_coverage_is_documented_value(weights, mapping):
    mapped = set(mapping["codigo_producto_ipc"]) - {""}

    covered = weights.loc[weights["codigo_producto"].isin(mapped), "ponderacion_pct_alimentos"].sum()

    assert covered == pytest.approx(58.8, abs=0.1)
