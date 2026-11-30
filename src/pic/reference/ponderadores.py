import csv
from decimal import Decimal
from pathlib import Path

SEED_PATH = Path(__file__).resolve().parents[3] / "dbt" / "pic_dbt" / "seeds" / "ponderadores_ipc.csv"
ALIMENTOS = "1.1"


def load_rows(path: Path | None = None) -> list[dict[str, str]]:
    with (path or SEED_PATH).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def food_coverage(rows: list[dict[str, str]]) -> dict[str, Decimal]:
    alimentos: dict[str, Decimal] = {}
    covered: dict[str, Decimal] = {}
    division = Decimal("0")
    for row in rows:
        code = row["codigo_producto"]
        if not code:
            continue
        weight = Decimal(row["ponderacion_producto"])
        if row["codigo_grupo"] == ALIMENTOS:
            alimentos.setdefault(code, weight)
        if row["producto_odepa"]:
            covered.setdefault(code, weight)
        division = Decimal(row["ponderacion_division"])
    alimentos_weight = sum(alimentos.values(), Decimal("0"))
    covered_weight = sum((covered[code] for code in covered if code in alimentos), Decimal("0"))
    pct = (covered_weight / alimentos_weight * Decimal("100")).quantize(Decimal("0.01"))
    return {
        "alimentos": alimentos_weight,
        "cubierto": covered_weight,
        "division": division,
        "pct_alimentos": pct,
    }
