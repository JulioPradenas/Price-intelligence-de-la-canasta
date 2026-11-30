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


def test_seed_has_fifteen_pairs_with_a_sourced_factor():
    frame = pd.read_csv(SEED)
    assert len(frame) >= 15
    assert set(frame["confianza"]) == {"alta"}
    assert frame["producto_consumidor"].is_unique
    for row in frame.itertuples(index=False):
        assert row.producto_consumidor == row.producto_mayorista
        assert factor_from_unit(row.unidad_mayorista) == Decimal(str(row.factor_a_kg))
        assert row.fuente_factor
        assert row.variedad
        assert row.calidad
