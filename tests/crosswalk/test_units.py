import pytest

from pic.crosswalk.units import KG, LITER, UNIT, UnitFactor, parse_unit, to_base_price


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
        ("$/cien (a granel)", UNIT, 100),
        ("$/cien matas", UNIT, 100),
        ("$/docena de matas", UNIT, 12),
        ("$/media docena de matas", UNIT, 6),
        ("$/caja 20 docenas", UNIT, 240),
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
    "text", ["$/atado", "$/paquete", "$/docena de atados", "$/caja 36 atados", "$/media docena de atados", ""]
)
def test_units_without_a_declared_quantity_are_not_converted(text):
    assert parse_unit(text).convertible is False


def test_to_base_price_divides_by_factor():
    assert to_base_price(18000, "$/caja 18 kilos") == (1000, KG)
    assert to_base_price(30000, "$/cien") == (300, UNIT)
    assert to_base_price(500, "$/kilo") == (500, KG)


def test_to_base_price_returns_none_when_not_convertible():
    assert to_base_price(1200, "$/atado") is None


# Las 21 unidades distintas del consumidor (bronze.odepa_consumidor, 2008-2026) y su base esperada.
CONSUMER_UNITS = {
    "$/kilo": (KG, 1),
    "$/unidad": (UNIT, 1),
    "$/envase 1 kilo": (KG, 1),
    "$/bandeja 12 unidades": (UNIT, 12),
    "$/Caja de 1 Litro": (LITER, 1),
    "$/bolsa 800 grs": (KG, 0.8),
    "$/litro": (LITER, 1),
    "$/bandeja 30 unidades": (UNIT, 30),
    "$/pan de 250 gramos": (KG, 0.25),
    "$/envase 400 gramos": (KG, 0.4),
    "$/pote 500 gramos": (KG, 0.5),
    "$/envase 125 gramos": (KG, 0.125),
    "$/kilo (en envase de 1 kilo)": (KG, 1),
    "$/caja 180 unidades": (UNIT, 180),
    "$/botella 900 ml": (LITER, 0.9),
    "$/bandeja 20 unidades": (UNIT, 20),
    "$/kilo (en saco de 5 kilos)": (KG, 1),
    "$/kilo (en saco de 25 kilos)": (KG, 1),
    "$/bolsa 1 kilo": (KG, 1),
    "$/kilo (en saco de 50 kilos)": (KG, 1),
    "$/caja 100 unidades": (UNIT, 100),
}


@pytest.mark.parametrize(("text", "expected"), CONSUMER_UNITS.items())
def test_every_consumer_unit_is_normalized(text, expected):
    parsed = parse_unit(text)

    assert parsed.base == expected[0]
    assert parsed.factor == pytest.approx(expected[1])
    assert parsed.exact is True


def test_non_breaking_space_and_case_do_not_matter():
    assert parse_unit("$/Caja\xa0de 1 LITRO") == UnitFactor(LITER, 1.0)


def test_milliliters_become_liters():
    assert to_base_price(1800, "$/botella 900 ml") == (2000, LITER)
