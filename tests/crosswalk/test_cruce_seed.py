from pathlib import Path

import pandas as pd
import pytest

from pic.crosswalk.units import parse_unit

SEED = Path(__file__).parents[2] / "dbt/pic_dbt/seeds/cruce_productos.csv"


@pytest.fixture(scope="module")
def seed() -> pd.DataFrame:
    return pd.read_csv(SEED)


def test_seed_meets_phase_three_minimums(seed):
    assert len(seed) >= 25
    assert (seed["confianza"] == "alta").sum() >= 10
    assert seed["producto_consumidor"].nunique() >= 15


def test_every_factor_is_reproducible_from_the_unit_text(seed):
    for row in seed.itertuples():
        parsed = parse_unit(row.unidad_mayorista)
        assert parsed.base == row.unidad_base, row
        assert parsed.factor == pytest.approx(row.factor_a_base), row


def test_wholesale_unit_base_matches_consumer_unit(seed):
    consumer_base = seed["unidad_consumidor"].map(lambda unit: parse_unit(unit).base)

    assert (consumer_base == seed["unidad_base"]).all()


def test_pairs_are_unique_and_confidence_is_valid(seed):
    assert not seed.duplicated(["producto_consumidor", "unidad_consumidor", "producto_mayorista", "unidad_mayorista"]).any()
    assert set(seed["confianza"]) <= {"alta", "media", "baja"}
    assert (seed["factor_a_base"] > 0).all()


def test_no_pair_outside_plausible_ratio_without_a_note(seed):
    out_of_range = (seed["ratio_p50"] < 1) | (seed["ratio_p50"] > 8)

    assert seed.loc[out_of_range, "nota"].notna().all()
    assert (seed.loc[out_of_range, "confianza"] == "baja").all()


def test_validated_pairs_have_plausible_retail_wholesale_ratio(seed):
    trusted = seed[seed["confianza"].isin(["alta", "media"])]

    assert trusted["ratio_p50"].between(1, 5).all()
    assert (trusted["semanas_validadas"] > 0).all()
