import pytest

from pic.crosswalk.units import KG, UNIT, UnitFactor, parse_unit, to_base_price


@pytest.mark.parametrize(
    ("text", "base", "factor"),
    [
        ("$/kilo", KG, 1),
        ("$/kilo (en caja de 15 kilos)", KG, 1),
        ("$/kilo (volumen en unidades)", KG, 1),
        ("$/kg caja 18 Kgs. Importado", KG, 1),
        ("$/unidad", UNIT, 1),
        ("$/caja 20 kilos", KG, 20),
        ("$/bins (400 kilos)", KG, 400),
        ("$/caja 16 kilos empedrada", KG, 16),
        ("$/docena de atados (6 kilos)", KG, 6),
        ("$/bandeja 2,5 kilos", KG, 2.5),
        ("$/envase 1 kilo", KG, 1),
        ("$/caja 15 unidades", UNIT, 15),
        ("$/malla 70 unidades", UNIT, 70),
        ("$/cien", UNIT, 100),
        ("$/cien unidades (volumen en unidades)", UNIT, 100),
        ("$/mil (volumen en unidades)", UNIT, 1000),
        ("$/docena", UNIT, 12),
    ],
)
def test_parse_unit_converts_what_the_text_declares(text, base, factor):
    assert parse_unit(text) == UnitFactor(base, factor, exact=True)


@pytest.mark.parametrize(
    ("text", "factor"),
    [
        ("$/atado 0,5 a 1 kilo", 0.75),
        ("$/atado 1,5 a 2 kilos", 1.75),
        ("$/atado 300 a 500 gramos", 0.4),
        ("$/bandeja 12 canastillos 125 gramos", 1.5),
    ],
)
def test_ranges_and_composites_use_midpoint_and_are_not_exact(text, factor):
    parsed = parse_unit(text)

    assert parsed.base == KG
    assert parsed.factor == pytest.approx(factor)
    assert parsed.exact is False


@pytest.mark.parametrize(
    "text", ["$/atado", "$/paquete", "$/docena de atados", "$/docena de matas", "$/caja 36 atados", "$/media docena de atados", ""]
)
def test_units_without_a_declared_quantity_are_not_converted(text):
    assert parse_unit(text).convertible is False


def test_to_base_price_divides_by_factor():
    assert to_base_price(18000, "$/caja 18 kilos") == (1000, KG)
    assert to_base_price(30000, "$/cien") == (300, UNIT)
    assert to_base_price(500, "$/kilo") == (500, KG)


def test_to_base_price_returns_none_when_not_convertible():
    assert to_base_price(1200, "$/atado") is None
