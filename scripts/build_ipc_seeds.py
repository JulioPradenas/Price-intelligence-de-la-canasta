"""Genera los seeds de dbt con los ponderadores IPC de alimentos (INE, base anual 2023=100) y el mapa ODEPA -> IPC.

Fuente: Manual Metodológico IPC base anual 2023, Anexo 2 (canasta). Descargar el PDF a data/raw/ine_ipc_metodologia_2023.pdf y correr:

    uv run --with pypdf python scripts/build_ipc_seeds.py
"""

import re
import sys
from pathlib import Path

import pandas as pd
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "data/raw/ine_ipc_metodologia_2023.pdf"
SEEDS = ROOT / "dbt/pic_dbt/seeds"
ROW = re.compile(r"^(DIVISIÓN|GRUPO|CLASE|SUBCLASE|PRODUCTO) (\d+) (\d+) (\d+) (\d+) (\d+) (.+?) (\d+,\d+)$")
LEVELS = {"DIVISIÓN": 1, "GRUPO": 2, "CLASE": 3, "SUBCLASE": 4, "PRODUCTO": 5}

# (grupo ODEPA, producto base ODEPA) -> codigo de producto IPC. Reglas por prefijo dentro de cada grupo; la primera que calza gana.
SEASONAL_FRUIT, SEASONAL_VEG = "1.1.6.1.2", "1.1.7.1.1"
RULES: dict[str, list[tuple[str, str]]] = {
    "Carne bovina": [("", "1.1.2.1.1")],
    "Carne de Cerdo - Ave - Cordero": [
        ("Cerdo", "1.1.2.1.3"),
        ("Chuleta", "1.1.2.1.3"),
        ("Pavo", "1.1.2.1.4"),
        ("Pollo", "1.1.2.1.2"),
    ],
    "Abarrotes y otros": [
        ("Aceite de oliva", "1.1.5.1.2"),
        ("Aceite", "1.1.5.1.1"),
        ("Arroz", "1.1.1.1.1"),
        ("Arvejas", "1.1.7.3.1"),
        ("Garbanzos", "1.1.7.3.1"),
        ("Lentejas", "1.1.7.3.1"),
        ("Poroto", "1.1.7.3.1"),
        ("Azúcar", "1.1.8.1.1"),
        ("Miel", "1.1.8.2.1"),
        ("Harina", "1.1.1.2.1"),
        ("Spaghetti", "1.1.1.5.1"),
    ],
    "Lácteos - Huevos - Margarinas": [
        ("Huevo", "1.1.4.7.1"),
        ("Leche Fluida", "1.1.4.1.1"),
        ("Leche en Polvo", "1.1.4.2.1"),
        ("Mantequilla", "1.1.5.2.1"),
        ("Margarina", "1.1.5.3.1"),
        ("Queso", "1.1.4.4.1"),
        ("Yoghurt", "1.1.4.5.1"),
    ],
    "Pan": [("", "1.1.1.3.1")],
    "Frutas": [
        ("Palta", "1.1.6.1.1"),
        ("Plátano", "1.1.6.1.3"),
        ("Limón", "1.1.6.1.4"),
        ("Naranja", "1.1.6.1.5"),
        ("Manzana", "1.1.6.1.6"),
        ("Pera", "1.1.6.1.7"),
        ("Aceituna", ""),
        ("", SEASONAL_FRUIT),
    ],
    "Hortalizas": [
        ("Tomate", "1.1.7.1.2"),
        ("Lechuga", "1.1.7.1.3"),
        ("Cebolla", "1.1.7.1.4"),
        ("Zapallo italiano", "1.1.7.1.8"),
        ("Zapallo", "1.1.7.1.5"),
        ("Zanahoria", "1.1.7.1.6"),
        ("Pimiento", "1.1.7.1.7"),
        ("Papa", "1.1.7.2.1"),
        ("Melón", SEASONAL_FRUIT),
        ("Sandia", SEASONAL_FRUIT),
        ("Pepino dulce", SEASONAL_FRUIT),
        ("", SEASONAL_VEG),
    ],
}
NOTES = {
    "Cordero": "El IPC no tiene un producto de cordero",
    "Quinoa": "Sin producto IPC equivalente",
    "Aceituna": "Sin producto IPC equivalente (las aceitunas no están en la canasta)",
    "Miel": "Se asimila a endulzantes",
}


def parse_food_division() -> pd.DataFrame:
    text = "\n".join(page.extract_text() or "" for page in PdfReader(PDF).pages)
    start = text.index("DIVISIÓN 1 0 0 0 0 ALIMENTOS")
    end = text.index("DIVISIÓN 2 0 0 0 0")
    records = []
    for line in text[start:end].splitlines():
        match = ROW.match(line.strip())
        if match:
            kind, *digits, glosa, weight = match.groups()
            records.append((kind, ".".join(digits), glosa.strip(), float(weight.replace(",", "."))))
    frame = pd.DataFrame(records, columns=["nivel", "codigo", "glosa", "ponderacion"])
    frame["parent_code"] = frame["codigo"].map(_parent)
    return frame


def _parent(code: str) -> str:
    parts = code.split(".")
    while parts and parts[-1] == "0":
        parts.pop()
    return ".".join(parts[:-1])


def validate(frame: pd.DataFrame) -> None:
    """Cada nivel debe sumar al nivel superior (tolerancia por redondeo del INE)."""
    by_code = frame.set_index("codigo")["ponderacion"]
    for kind, parent_kind in (("PRODUCTO", "SUBCLASE"), ("SUBCLASE", "CLASE"), ("CLASE", "GRUPO"), ("GRUPO", "DIVISIÓN")):
        children = frame[frame["nivel"] == kind]
        for parent_code in frame.loc[frame["nivel"] == parent_kind, "codigo"]:
            prefix = _prefix(parent_code)
            total = children[children["codigo"].str.startswith(prefix)]["ponderacion"].sum()
            if abs(total - by_code[parent_code]) > 0.001:
                sys.exit(f"{parent_kind} {parent_code}: hijos suman {total:.5f}, el INE declara {by_code[parent_code]:.5f}")


def _prefix(code: str) -> str:
    parts = code.split(".")
    while parts[-1] == "0":
        parts.pop()
    return ".".join(parts) + "."


def build_weights(frame: pd.DataFrame) -> pd.DataFrame:
    labels = frame.set_index("codigo")["glosa"]
    division = frame.loc[frame["nivel"] == "DIVISIÓN", "ponderacion"].iloc[0]
    products = frame[frame["nivel"] == "PRODUCTO"].copy()

    def ancestor(code: str, depth: int) -> str:
        parts = code.split(".")[:depth]
        return ".".join(parts + ["0"] * (5 - depth))

    out = pd.DataFrame(
        {
            "codigo_producto": products["codigo"],
            "glosa_producto": products["glosa"],
            "codigo_subclase": products["codigo"].map(lambda c: ancestor(c, 4)),
            "codigo_clase": products["codigo"].map(lambda c: ancestor(c, 3)),
            "codigo_grupo": products["codigo"].map(lambda c: ancestor(c, 2)),
            "ponderacion_pct": products["ponderacion"],
            "ponderacion_pct_alimentos": (products["ponderacion"] / division * 100).round(5),
        }
    )
    out["glosa_subclase"] = out["codigo_subclase"].map(labels)
    out["glosa_clase"] = out["codigo_clase"].map(labels)
    out["glosa_grupo"] = out["codigo_grupo"].map(labels)
    return out[
        [
            "codigo_producto",
            "glosa_producto",
            "codigo_subclase",
            "glosa_subclase",
            "codigo_clase",
            "glosa_clase",
            "codigo_grupo",
            "glosa_grupo",
            "ponderacion_pct",
            "ponderacion_pct_alimentos",
        ]
    ]


def load_odepa_products() -> pd.DataFrame:
    import duckdb

    con = duckdb.connect(str(ROOT / "data/warehouse/pic.duckdb"), read_only=True)
    try:
        return con.execute(
            """
            SELECT "Grupo" AS grupo_odepa, trim(replace(split_part("Producto", '|', 1), chr(160), ' ')) AS producto_base, count(*) AS filas
            FROM bronze.odepa_consumidor GROUP BY 1, 2 ORDER BY 1, 2
            """
        ).df()
    finally:
        con.close()


def build_mapping(odepa: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for grupo, producto, filas in odepa.itertuples(index=False):
        code = next((c for prefix, c in RULES[grupo] if producto.startswith(prefix)), "")
        note = next((n for key, n in NOTES.items() if producto.startswith(key)), "")
        rows.append((grupo, producto, code, note, filas))
    mapping = pd.DataFrame(rows, columns=["grupo_odepa", "producto_odepa", "codigo_producto_ipc", "nota", "filas"])
    return mapping.groupby(["grupo_odepa", "producto_odepa", "codigo_producto_ipc", "nota"], as_index=False)["filas"].sum()


def main() -> None:
    frame = parse_food_division()
    validate(frame)
    weights = build_weights(frame)
    mapping = build_mapping(load_odepa_products())
    SEEDS.mkdir(parents=True, exist_ok=True)
    weights.to_csv(SEEDS / "ponderadores_ipc.csv", index=False)
    mapping.drop(columns="filas").to_csv(SEEDS / "mapa_odepa_ipc.csv", index=False)

    covered = set(mapping["codigo_producto_ipc"]) - {""}
    division = frame.loc[frame["nivel"] == "DIVISIÓN", "ponderacion"].iloc[0]
    group_food = frame.loc[(frame["nivel"] == "GRUPO") & (frame["codigo"] == "1.1.0.0.0"), "ponderacion"].iloc[0]
    covered_weight = weights.loc[weights["codigo_producto"].isin(covered), "ponderacion_pct"].sum()
    covered_food = weights.loc[weights["codigo_producto"].isin(covered) & (weights["codigo_grupo"] == "1.1.0.0.0"), "ponderacion_pct"].sum()
    print(f"productos IPC: {len(weights)}  cubiertos: {len(covered)}")
    print(f"peso división 1 (alimentos y bebidas no alcohólicas): {division:.5f}% del IPC")
    print(f"peso cubierto: {covered_weight:.5f}% del IPC = {covered_weight / division * 100:.1f}% de la división 1")
    print(f"dentro del grupo 1.1 Alimentos ({group_food}%): {covered_food / group_food * 100:.1f}%")
    unmapped = mapping[mapping["codigo_producto_ipc"] == ""]
    unmapped_share = unmapped["filas"].sum() / mapping["filas"].sum() * 100
    print(f"productos ODEPA base sin mapa: {len(unmapped)} de {len(mapping)} ({unmapped_share:.2f}% de las filas)")
    print(unmapped[["grupo_odepa", "producto_odepa"]].to_string(index=False))


if __name__ == "__main__":
    main()
