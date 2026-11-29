"""Genera dbt/pic_dbt/seeds/kvi.csv: ~20 KVI (Key Value Items) del universo, por peso IPC y frecuencia de compra.

    uv run python scripts/build_kvi_seed.py

Puntaje = ponderación IPC (% de la división de alimentos) x factor de frecuencia. No hay encuesta de compras en las fuentes del proyecto,
así que la frecuencia es un supuesto explícito por producto (FRECUENCIA, abajo) y se documenta en docs/resultados.md.
Se excluyen las categorías agregadas del IPC ("verduras de estación", "frutas de estación"): no son un producto con precio comparable.
"""

from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "dbt/pic_dbt/seeds/kvi.csv"
N_KVI = 20
FACTOR = {"alta": 1.0, "media": 0.6, "baja": 0.3}
AGREGADOS = {"1.1.7.1.1", "1.1.6.1.2"}

# frecuencia de compra del hogar chileno: alta = casi todas las semanas, media = cada 2 a 4 semanas, baja = ocasional o sustituible
FRECUENCIA = {
    "1.1.1.3.1": ("alta", "pan diario; mayor ponderador de la división"),
    "1.1.2.1.1": ("alta", "proteína base del hogar; la mayor cantidad de series del panel"),
    "1.1.2.1.2": ("alta", "proteína más barata y de compra semanal; sustituto del vacuno"),
    "1.1.2.1.3": ("media", "compra frecuente, con sustitución entre carnes"),
    "1.1.2.1.4": ("baja", "consumo estacional (Navidad); pocas series"),
    "1.1.4.1.1": ("alta", "leche líquida de compra semanal; el supermercado es referencia de precio"),
    "1.1.4.2.1": ("baja", "sustituto de la leche líquida en hogares específicos"),
    "1.1.4.4.1": ("media", "ponderador alto; quesos de compra quincenal"),
    "1.1.4.5.1": ("media", "yogur de compra semanal a quincenal, pero una sola serie base"),
    "1.1.4.7.1": ("alta", "huevos: producto ancla de percepción de precio"),
    "1.1.1.1.1": ("media", "arroz: despensa, compra mensual con alta visibilidad de precio"),
    "1.1.1.2.1": ("baja", "harina de trigo: compra esporádica"),
    "1.1.1.5.1": ("media", "pastas: despensa, compra quincenal"),
    "1.1.5.1.1": ("media", "aceite: compra mensual y producto muy comparado entre cadenas"),
    "1.1.5.2.1": ("media", "mantequilla: compra quincenal"),
    "1.1.5.3.1": ("baja", "margarina: sustituto de la mantequilla"),
    "1.1.6.1.1": ("alta", "palta: fruta de mayor ponderador y compra semanal"),
    "1.1.6.1.3": ("alta", "plátano: fruta de compra semanal más estable en el año"),
    "1.1.6.1.4": ("alta", "limón: compra semanal, precio muy volátil"),
    "1.1.6.1.6": ("alta", "manzana: fruta de compra semanal con oferta todo el año"),
    "1.1.7.1.2": ("alta", "tomate: hortaliza de mayor consumo; muy volátil y estacional"),
    "1.1.7.1.3": ("alta", "lechuga: compra semanal; alta volatilidad"),
    "1.1.7.1.6": ("alta", "zanahoria: compra semanal; precio estable en el año"),
    "1.1.7.1.7": ("media", "pimiento: compra frecuente pero no de todos los hogares"),
    "1.1.7.1.8": ("baja", "zapallo italiano: estacional y de baja ponderación"),
    "1.1.7.2.1": ("alta", "papa: tubérculo base; compra semanal"),
    "1.1.7.3.1": ("media", "legumbres: despensa, compra quincenal a mensual"),
    "1.1.8.1.1": ("media", "azúcar: despensa, compra mensual con precio muy visible"),
    "1.1.8.2.1": ("baja", "endulzantes: nicho"),
}

QUERY = """
    SELECT DISTINCT i.codigo_producto_ipc, i.glosa_producto, i.peso_ipc, s.n_series
    FROM gold.fct_indice_canasta AS i
    INNER JOIN (
        SELECT codigo_producto_ipc, count(DISTINCT serie_id) AS n_series FROM silver.int_precio_relativo GROUP BY 1
    ) AS s USING (codigo_producto_ipc)
    WHERE i.ambito = 'nacional'
"""


def build(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    frame = con.execute(QUERY).df()
    frame = frame[~frame["codigo_producto_ipc"].isin(AGREGADOS)].copy()
    frame["frecuencia_compra"] = frame["codigo_producto_ipc"].map(lambda code: FRECUENCIA[code][0])
    frame["motivo"] = frame["codigo_producto_ipc"].map(lambda code: FRECUENCIA[code][1])
    frame["puntaje"] = frame["peso_ipc"] * frame["frecuencia_compra"].map(FACTOR)
    frame = frame.sort_values("puntaje", ascending=False).reset_index(drop=True)
    frame["ranking"] = frame.index + 1
    frame["es_kvi"] = frame["ranking"] <= N_KVI
    frame["puntaje"] = frame["puntaje"].round(4)
    frame["peso_ipc"] = frame["peso_ipc"].round(5)
    return frame.rename(columns={"peso_ipc": "ponderacion_pct_alimentos", "n_series": "n_series_panel"})[
        [
            "ranking",
            "codigo_producto_ipc",
            "glosa_producto",
            "ponderacion_pct_alimentos",
            "frecuencia_compra",
            "puntaje",
            "n_series_panel",
            "es_kvi",
            "motivo",
        ]
    ]


def main() -> None:
    con = duckdb.connect(str(ROOT / "data/warehouse/pic.duckdb"), read_only=True)
    try:
        seed = build(con)
    finally:
        con.close()
    seed.to_csv(SEED, index=False)
    kvi = seed[seed["es_kvi"]]
    weight = kvi["ponderacion_pct_alimentos"].sum()
    print(f"candidatos: {len(seed)}  KVI: {len(kvi)}  peso IPC de los KVI: {weight:.1f}%  series: {kvi['n_series_panel'].sum()}")
    print(seed.to_string(index=False))


if __name__ == "__main__":
    main()
