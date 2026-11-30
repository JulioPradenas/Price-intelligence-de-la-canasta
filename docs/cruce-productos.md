# Cruce consumidor ↔ mayorista

Fase 3, día 3. El seed es `dbt/pic_dbt/seeds/cruce_productos.csv`. Tiene los 47 productos que comparten nombre. Aceituna no entra: no está en el mayorista.

La variedad y la calidad son las más frecuentes de la unidad modal en el bronze mayorista, con la grafía de ODEPA.

| Confianza | Pares | Regla |
|---|---|---|
| alta | 34 | La unidad ya es `$/kilo`, o el texto trae un solo número de kilos. Ese número es `factor_a_kg`. |
| media | 1 | Zapallo. La unidad dice `$/kilo`, pero también dice que el volumen está en unidades. El factor del precio es 1. |
| baja | 12 | La unidad no escribe kilos (`$/unidad`, `$/cien`, `$/docena`, `$/mil`). No hay factor. |

El día 4 revisa que el ratio retail/mayorista por kilo caiga en un rango plausible para los pares que sí tienen factor.
