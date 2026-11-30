# Fuentes

Catálogo leído el 30 de noviembre de 2026 en el CKAN de ODEPA, `https://datos.odepa.gob.cl`.

## Precios al consumidor

Paquete `precios-consumidor`. Ya está en `bronze.odepa_consumidor`, una partición por año de 2008 a 2026. La fila es semanal: producto × región × tipo de punto. El esquema y la cardinalidad están en `notebooks/01_eda_consumidor.ipynb`.

## Búsqueda de mayoristas

`package_search?q=mayorista` devuelve dos paquetes.

| Paquete | Recursos | Uso |
|---|---|---|
| `precios-mayoristas-de-frutas-y-hortalizas` | 33 CSV, 1994–2026 | Serie que se cruza con el consumidor |
| `precios-mayoristas-de-flores-y-follajes` | 28 CSV, 1999–2026 | Fuera de la canasta. El CSV no trae `Volumen` |

El selector `select_fruta_hortaliza` se queda con el primero.

## Paquete de frutas y hortalizas

| Campo | Valor |
|---|---|
| Nombre | `precios-mayoristas-de-frutas-y-hortalizas` |
| UUID | `33f10516-acbe-4446-b633-68244b9b6b26` |
| Título | Precios mayoristas de frutas y hortalizas |
| Archivo | `precio_mayorista_fruta-hortaliza_{año}.csv` |

ODEPA lo describe como precios y volúmenes diarios, de días hábiles, de productos frescos transados en los principales mercados mayoristas. Los mercados observados en 2026 están en Arica y Parinacota, Coquimbo, Valparaíso, Metropolitana, Maule, Ñuble, Biobío, La Araucanía y Los Lagos.

La fila es un día hábil × mercado × producto × variedad × calidad × unidad de comercialización × origen. No es un precio por kilo. El precio es el de la unidad de comercialización, y el volumen cuenta cuántas de esas unidades se transaron.

Los 33 CSV, de 1994 a 2026, traen el mismo encabezado.

En 2026 el archivo tiene 171.773 filas, sin nulos, entre el 2 de enero y el 27 de noviembre (229 fechas). Hay 9 regiones, 12 mercados, 2 subsectores (Frutas, y Hortalizas y tubérculos), 81 productos, 222 variedades, 55 etiquetas de calidad, 149 unidades de comercialización y 61 orígenes. 62.364 filas (36 %) tienen variedad `Sin especificar`. El volumen no tiene nulos: mínimo 1, mediana 220, máximo 248.000.

El traslape con el consumidor es 2008–2026. El consumidor es semanal; esta serie es diaria.

## Diccionario de columnas

| Columna | Qué identifica | Lectura |
|---|---|---|
| `Fecha` | Día hábil | Fecha ISO. En 2026 parte el 2 de enero |
| `ID region` | Región | Código numérico en texto |
| `Region` | Región | Las mismas 9 del texto de ODEPA en 2026 |
| `Mercado` | Mercado | 12 mercados. Los más grandes son Lo Valledor y la Vega Central Mapocho, ambos en la Metropolitana |
| `Subsector` | Grupo | `Frutas` o `Hortalizas y tubérculos` |
| `Producto` | Producto | 81 distintos en 2026 |
| `Variedad / Tipo` | Variedad | 222 etiquetas. `Sin especificar` es la más común |
| `Calidad` | Calidad | No es una escala corta. Hay Primera, Segunda, Tercera, Extra y también calibres y estados (pintón, guarda, cosecha): 55 etiquetas en 2026 |
| `Unidad de comercializacion` | Unidad de comercialización | 149 textos. El precio es por esa unidad (`$/bandeja 18 kilos`, `$/saco 25 kilos`, `$/unidad`). A veces el kilo va entre paréntesis y a veces no |
| `Origen` | Procedencia | Provincia de origen, 61 valores en 2026 |
| `Volumen` | Volumen | Cantidad de unidades de comercialización, no kilos. Entero en texto, sin nulos en 2026 |
| `Precio minimo` | Precio | Decimal con coma, de la unidad de comercialización |
| `Precio maximo` | Precio | Igual que el mínimo |
| `Precio promedio` | Precio | Igual que el mínimo. En 2026 no tiene nulos |

## Bronze

El asset `odepa_mayorista` carga cada CSV a `bronze.odepa_mayorista`. Cada fila guarda `_source_year` y `_ingested_at`. Volver a materializar un año reemplaza solo ese año. La carga del 30 de noviembre de 2026 dejó 4.180.744 filas. 2026 sigue en 171.773, las mismas que describe esta nota. 2012 y 2013 quedan por debajo de las 80.000 filas; el salto de 2014 se revisa con el mapa de cobertura.

| Año | Filas |
|---|---|
| 1994 | 66.570 |
| 1995 | 91.011 |
| 1996 | 90.750 |
| 1997 | 86.189 |
| 1998 | 93.715 |
| 1999 | 89.687 |
| 2000 | 90.936 |
| 2001 | 93.135 |
| 2002 | 95.414 |
| 2003 | 97.755 |
| 2004 | 98.314 |
| 2005 | 97.865 |
| 2006 | 94.117 |
| 2007 | 89.037 |
| 2008 | 91.543 |
| 2009 | 100.234 |
| 2010 | 95.650 |
| 2011 | 89.566 |
| 2012 | 61.204 |
| 2013 | 70.578 |
| 2014 | 122.246 |
| 2015 | 189.379 |
| 2016 | 195.175 |
| 2017 | 183.733 |
| 2018 | 188.088 |
| 2019 | 191.133 |
| 2020 | 192.883 |
| 2021 | 194.776 |
| 2022 | 188.313 |
| 2023 | 188.192 |
| 2024 | 189.754 |
| 2025 | 202.029 |
| 2026 | 171.773 |

## Lo que esto implica para el cruce

Pasar a pesos por kilo exige leer el kilo dentro de `Unidad de comercializacion`. No todas las unidades lo traen (`$/unidad`, `$/caja 15 unidades`). `Volumen` no se puede sumar entre unidades distintas. `Calidad` y `Variedad / Tipo` parten la serie: el cruce con el consumidor, que no trae variedad ni calidad, tiene que elegir una regla de agregación.
