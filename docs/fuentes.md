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

## INE, ventas de supermercados

El ISUP es el índice de ventas de supermercados del INE, base promedio 2018=100. El asset `ine_isup` lee el xlsx de la serie nacional empalmada, desestacionalizada y de tendencia-ciclo, en la carpeta Base promedio año 2018=100:

`https://www.ine.gob.cl/docs/default-source/ventas-de-supermercados/cuadros-estadisticos/base-promedio-año-2018-100/serie-mensual-empalmada-desestacionalizada-y-tendencia---ciclo-desde-1991-hasta-la-fecha.xlsx`

El cuadro detallado desde 2018 sigue en `.xls`. Este asset usa el xlsx, que es el que abre openpyxl. La fila es un mes del índice nacional. No trae región ni línea de producto.

El libro leído el 30 de noviembre de 2026 está rotulado Octubre 2026. `bronze.ine_isup` quedó con 430 meses, de enero de 1991 a octubre de 2026. El último mes del archivo tiene que coincidir con ese rótulo; si no, la carga falla. Volver a materializar el asset reemplaza la serie completa.

| Columna | Qué es |
|---|---|
| `mes` | Primer día del mes |
| `indice_empalmado` | Índice empalmado, base 2018=100 |
| `var_mensual`, `var_12_meses`, `var_acumulada` | Variaciones del índice empalmado, en porcentaje |
| `indice_desestacionalizado` y sus tres variaciones | Serie desestacionalizada |
| `tendencia_ciclo`, `var_mensual_anualizada_tendencia` | Tendencia-ciclo |
| `_ingested_at` | Momento de la carga |

## mindicador

`https://mindicador.cl/api` publica el dólar observado (`dolar`), la UF (`uf`) y el IPC (`ipc`) sin clave. El asset `indicadores` pide cada año desde 2008 hasta el año del último dato del snapshot y lo guarda en `bronze.indicadores`. Si el snapshot trae un punto que el año todavía no lista, ese punto entra igual. Si un día viene repetido con el mismo valor, queda una fila. Si el valor no coincide, la carga falla. Si un año no responde, o responde sin serie, la carga falla y no borra lo que ya estaba. Volver a materializar reemplaza las tres series.

La lectura del 30 de noviembre de 2026 dejó huecos. El endpoint anual de dólar 2016, dólar 2026 y UF 2018 respondió `cursor id … not found` y no trajo serie. Esta tabla no sale de materializar el asset contra esa API: el asset exige cada año y, si falta uno, no toca la tabla. La carga armó las series con los años que sí respondieron y con el snapshot de ese día.

| Indicador | Filas | Desde | Hasta | Hueco |
|---|---|---|---|---|
| `dolar` | 4232 | 2008-01-02 | 2026-11-30 | todo 2016, y 2026 salvo el 30 de noviembre (1033.62) |
| `uf` | 6551 | 2008-01-01 | 2026-12-09 | todo 2018. 2026 llega al 9 de diciembre porque la UF se publica por adelantado. El 30 de noviembre vale 41439.89 |
| `ipc` | 216 | 2008-01-01 | 2025-12-01 | ninguno entre 2008 y 2025. mindicador no trae IPC de 2026; diciembre 2025 vale -0.2 |

Son 10999 filas. Volver a cargar las mismas series deja el mismo conteo.

| Columna | Qué es |
|---|---|
| `indicador` | `dolar`, `uf` o `ipc` |
| `nombre`, `unidad_medida` | Texto de la API |
| `fecha` | Día del valor. En el dólar y la UF es el día; en el IPC, el mes |
| `valor` | Pesos para dólar y UF. El IPC viene en porcentaje |
| `_ingested_at` | Momento de la carga |

## Ponderadores IPC de alimentos

La canasta es la del IPC base anual 2023=100. El archivo leído el 30 de noviembre de 2026 es `canasta-ipc-2023=100.xlsx`, en Metodologías de la página del IPC del INE:

`https://www.ine.gob.cl/docs/default-source/índice-de-precios-al-consumidor/metodologias/base-anual-2023-100/canasta-ipc-2023=100.xlsx`

La división Alimentos y bebidas no alcohólicas pesa 22.15348 puntos del IPC. Dentro, el grupo Alimentos pesa 19.91270 y las bebidas no alcohólicas 2.24078. El seed `dbt/pic_dbt/seeds/ponderadores_ipc.csv` trae los 81 productos de esa división, con su subclase y su ponderación. `dbt seed` entra en la fase 4; el archivo ya está en esa carpeta.

Cada fila con producto ODEPA es el nombre anterior a la variedad (el texto antes de `|`). Cortes, grados y variedades del mismo alimento comparten la subclase. Pollo ganso queda en carne de vacuno, que es su grupo ODEPA. Melón y sandía, que ODEPA anota como hortaliza, quedan en frutas de estación.

De los 19.91270 puntos del grupo Alimentos, los productos ODEPA con subclase cubren 12.96538. Es el 65.11% del peso de alimentos. Las bebidas no alcohólicas no entran en ese porcentaje: ODEPA no las publica. Miel, quinoa, cordero y aceituna quedan sin subclase, porque la canasta 2023 no tiene un producto IPC para ellas. El peso de un producto IPC se cuenta una vez, aunque varios productos ODEPA caigan ahí.
