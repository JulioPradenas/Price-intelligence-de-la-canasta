from decimal import Decimal
from pathlib import Path

import pandas as pd

from pic.ingest.cruce import factor_from_unit

SEED = Path(__file__).parents[1] / "dbt" / "pic_dbt" / "seeds" / "cruce_productos.csv"


def test_factor_from_unit_reads_kilos_in_the_text():
    assert factor_from_unit("$/caja 18 kilos") == Decimal("18")
    assert factor_from_unit("$/caja 18 kilos empedrada") == Decimal("18")
    assert factor_from_unit("$/bins (400 kilos)") == Decimal("400")
    assert factor_from_unit("$/kilo (en caja de 17 kilos)") == Decimal("1")
    assert factor_from_unit("$/kilo (volumen en unidades)") is None
    assert factor_from_unit("$/paquete 1,5 a 2 kilos") is None
    assert factor_from_unit("$/unidad") is None
    assert factor_from_unit("$/caja 18 kilos o 20 kilos") is None


def test_seed_covers_shared_names_and_marks_confidence():
    frame = pd.read_csv(SEED)
    assert len(frame) == 47
    assert frame["producto_consumidor"].is_unique
    assert (frame["confianza"] == "alta").sum() == 34
    assert (frame["confianza"] == "media").sum() == 1
    assert (frame["confianza"] == "baja").sum() == 12
    for row in frame.itertuples(index=False):
        assert row.producto_consumidor == row.producto_mayorista
        assert row.fuente_factor
        assert row.variedad
        assert row.calidad
        parsed = factor_from_unit(row.unidad_mayorista)
        if row.confianza == "alta":
            assert parsed == Decimal(str(row.factor_a_kg))
        elif row.confianza == "baja":
            assert parsed is None
            assert pd.isna(row.factor_a_kg)
        else:
            assert row.producto_consumidor == "Zapallo"
            assert Decimal(str(row.factor_a_kg)) == Decimal("1")
