import re
from decimal import Decimal

_KILOS = re.compile(r"(\d+(?:,\d+)?)\s*kilos", re.IGNORECASE)
_RANGE = re.compile(r"\d+(?:,\d+)?\s*a\s*\d", re.IGNORECASE)


def factor_from_unit(unit: str) -> Decimal | None:
    lowered = unit.lower()
    if "volumen en unidades" in lowered or _RANGE.search(lowered):
        return None
    if lowered.startswith("$/kilo"):
        return Decimal("1")
    found = _KILOS.findall(unit)
    if len(found) != 1:
        return None
    return Decimal(found[0].replace(",", "."))
