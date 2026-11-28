import re
from dataclasses import dataclass

KG, UNIT = "kg", "unidad"

_NUMBER = r"\d+(?:,\d+)?"
_KG_PRICE = re.compile(r"^\$/(?:kilo|kg)\b", re.IGNORECASE)
_RANGE = re.compile(rf"({_NUMBER}) a ({_NUMBER}) (kilos?|gramos)", re.IGNORECASE)
_WEIGHT = re.compile(rf"({_NUMBER}) (kilos?|gramos)\b", re.IGNORECASE)
_COUNT = re.compile(rf"^\$/[a-záéíóúñ ]+? ({_NUMBER}) unidades\b", re.IGNORECASE)
_CANASTILLOS = re.compile(rf"({_NUMBER}) canastillos ({_NUMBER}) gramos", re.IGNORECASE)
_SUFFIX = re.compile(r"\s*\(volumen en unidades\)|\s+en rama")
_PER_PACK = {
    "$/unidad": 1,
    "$/cien": 100,
    "$/cien unidades": 100,
    "$/mil": 1000,
    "$/docena": 12,
}


@dataclass(frozen=True)
class UnitFactor:
    """`factor` unidades base (kg o unidades) por unidad de precio. precio_base = precio / factor."""

    base: str | None
    factor: float | None
    exact: bool = True

    @property
    def convertible(self) -> bool:
        return self.base is not None and self.factor is not None and self.factor > 0


UNKNOWN = UnitFactor(None, None)


def _num(text: str) -> float:
    return float(text.replace(",", "."))


def _to_kg(value: float, unit: str) -> float:
    return value / 1000 if unit.lower().startswith("gramo") else value


def parse_unit(text: str) -> UnitFactor:
    """Interpreta la unidad de precio de ODEPA (consumidor o mayorista).

    Solo convierte lo que el texto de la unidad declara (`$/caja 20 kilos` -> 20 kg). Si el texto no trae cantidad (`$/atado`, `$/paquete`),
    devuelve UNKNOWN: no se inventan pesos. Los rangos (`$/atado 0,5 a 1 kilo`) usan el punto medio y se marcan `exact=False`.
    """
    unit = " ".join(text.replace("\xa0", " ").split()).lower()
    if not unit:
        return UNKNOWN
    pack_key = _SUFFIX.sub("", unit).strip()
    if pack_key in _PER_PACK:
        return UnitFactor(UNIT, float(_PER_PACK[pack_key]))
    if _KG_PRICE.match(unit):
        return UnitFactor(KG, 1.0)
    if match := _CANASTILLOS.search(unit):
        return UnitFactor(KG, _num(match[1]) * _num(match[2]) / 1000, exact=False)
    if match := _RANGE.search(unit):
        low, high = _to_kg(_num(match[1]), match[3]), _to_kg(_num(match[2]), match[3])
        return UnitFactor(KG, (low + high) / 2, exact=False)
    if match := _WEIGHT.search(unit):
        return UnitFactor(KG, _to_kg(_num(match[1]), match[2]))
    if match := _COUNT.match(unit):
        return UnitFactor(UNIT, _num(match[1]))
    return UNKNOWN


def to_base_price(price: float, unit: str) -> tuple[float, str] | None:
    """Precio por kg o por unidad, o None si la unidad no se puede normalizar."""
    parsed = parse_unit(unit)
    if not parsed.convertible:
        return None
    return price / parsed.factor, parsed.base
