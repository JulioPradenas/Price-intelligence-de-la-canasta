from decimal import Decimal
from pathlib import Path

from pic.reference.ponderadores import food_coverage, load_rows

FUENTES = Path(__file__).parents[1] / "docs" / "fuentes.md"


def test_food_coverage_counts_each_ipc_product_once():
    rows = [
        _row("1.1.1.1.1", "0.20000", "Arroz a"),
        _row("1.1.1.1.1", "0.20000", "Arroz b"),
        _row("1.1.1.1.2", "0.30000", ""),
    ]

    coverage = food_coverage(rows)

    assert coverage["alimentos"] == Decimal("0.50000")
    assert coverage["cubierto"] == Decimal("0.20000")
    assert coverage["pct_alimentos"] == Decimal("40.00")


def test_seed_covers_65_percent_of_the_food_group():
    rows = load_rows()
    coverage = food_coverage(rows)

    assert coverage["division"] == Decimal("22.15348")
    assert coverage["alimentos"] == Decimal("19.91270")
    assert coverage["cubierto"] == Decimal("12.96538")
    assert coverage["pct_alimentos"] == Decimal("65.11")

    odepa = [row for row in rows if row["producto_odepa"]]
    assert len(odepa) == 161
    assert len({(row["grupo_odepa"], row["producto_odepa"]) for row in odepa}) == 161
    mapped = [row for row in odepa if row["codigo_subclase"]]
    assert len(mapped) == 146
    assert {row["codigo_grupo"] for row in mapped} == {"1.1"}
    unmapped = {row["producto_odepa"] for row in odepa if not row["codigo_subclase"]}
    assert {"Miel", "Quinoa", "Cordero"} <= unmapped
    assert sum(name.startswith("Aceituna") for name in unmapped) == 12

    text = FUENTES.read_text()
    assert "ponderadores_ipc.csv" in text
    assert "65.11" in text
    assert "12.96538" in text
    assert "19.91270" in text


def _row(code: str, weight: str, producto: str) -> dict[str, str]:
    return {
        "codigo_producto": code,
        "codigo_grupo": "1.1",
        "ponderacion_producto": weight,
        "ponderacion_division": "22.15348",
        "producto_odepa": producto,
    }
