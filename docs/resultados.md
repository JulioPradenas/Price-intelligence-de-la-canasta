# Resultados

Cifras reproducibles con `make dbt-build` sobre el warehouse local (corte: semana del 2026-11-23).

## Panel de modelamiento (Fase 5, día 1)

`gold.fct_precio_semanal`: una fila por semana x región x tipo de punto x producto x unidad, desde 2014-07-21 (ADR 001).

| Medida | Valor |
|---|---|
| Filas | 1.342.388 |
| Series totales en la ventana | 10.397 |
| **Series elegibles** (`es_elegible`) | **1.576** (827.422 filas) |
| Criterio | al menos 156 semanas observadas y menos de 10 % de huecos en las últimas 156 semanas |
| Regiones y productos base de las elegibles | 9 regiones, 111 productos base |

Series elegibles por tipo de punto: Supermercado 749, Feria libre 322, Carnicería 287, Supermercado en Línea 79, Mercado Minorista 64, Panadería 43, Mercado Mayorista 32.

Series elegibles por grupo: Carne bovina 410, Hortalizas 385, Abarrotes y otros 231, Carne de Cerdo - Ave - Cordero 170, Lácteos - Huevos - Margarinas 157, Frutas 135, Pan 88.
Las frutas son las más afectadas por el criterio: 135 de 5.477 series (la fruta es estacional y tiene huecos largos).

Por unidad base: 1.213 en kg, 323 en unidades y 40 en litros.

El test `fct_precio_semanal_universo_1576` falla si el universo deja de coincidir con el del ADR 001.
