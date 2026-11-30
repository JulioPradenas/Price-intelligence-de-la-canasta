from typing import Any

PACKAGE_ID = "precios-mayoristas-de-frutas-y-hortalizas"
PACKAGE_UUID = "33f10516-acbe-4446-b633-68244b9b6b26"
SEARCH_QUERY = "mayorista"
DISCARDED_PACKAGE_ID = "precios-mayoristas-de-flores-y-follajes"
COLUMNS = (
    "Fecha",
    "ID region",
    "Region",
    "Mercado",
    "Subsector",
    "Producto",
    "Variedad / Tipo",
    "Calidad",
    "Unidad de comercializacion",
    "Origen",
    "Volumen",
    "Precio minimo",
    "Precio maximo",
    "Precio promedio",
)


def select_fruta_hortaliza(search_result: dict[str, Any]) -> dict[str, Any]:
    packages = search_result.get("results") or []
    matches = [package for package in packages if package.get("name") == PACKAGE_ID]
    if len(matches) != 1:
        found = ", ".join(str(package.get("name")) for package in packages) or "ninguno"
        raise LookupError(f"no está {PACKAGE_ID} en la búsqueda de mayoristas (hay: {found})")
    return matches[0]
