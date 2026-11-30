# ADR 001: Ventana de entrenamiento 2015–2025

Estado: aceptado. 30 de noviembre de 2026.

## Contexto

El modelo usa series semanales de `bronze.odepa_consumidor`: producto × región × tipo de punto. El universo de la fase 5 pide al menos 156 semanas observadas y menos de 10 % de huecos en los últimos 3 años. Esa regla se aplica dentro de una ventana, y la ventana se fija con el mapa de cobertura (`notebooks/02_cobertura.ipynb`).

La cobertura de una celda año × región × tipo de punto es el número de semanas distintas con dato dividido por 52. Una semana 53, cuando ODEPA la publica, deja el ratio por encima de 1.

## Decisión

La ventana de entrenamiento son los años 2015 a 2025, inclusive. 2026 queda fuera hasta que el año cierre.

La clave de producto es el nombre anterior a la variedad: el texto antes de `|`. Cortes, grados y el cambio de cómo se escribe la variedad no abren una serie nueva.

## Por qué 2015 y no antes

De 2008 a 2012 la serie es solo la Región Metropolitana, y la panadería tiene entre 6 y 12 semanas. En 2013 entran Biobío y Maule a mitad de año (mediana 0.462). En 2014 entran Arica y Parinacota, Coquimbo, La Araucanía, Los Lagos y Valparaíso, también a mitad de año: hay celdas con cobertura 0.25 y la mediana es 0.548. Desde 2015 la mediana del panel es 1, salvo 2022 (0.981), porque falta la semana 18 en casi todas las celdas.

## Qué no mueve el inicio

Ñuble existe desde 2018 y su primer año queda en 16 o 17 semanas. La primera cobertura completa es 2019. Eso abre series nuevas; no acorta la historia de las otras regiones.

El supermercado en línea parte en 2020, solo en la Metropolitana, con 34 semanas ese año. Entra cuando aparece.

En 2020 la feria libre del Biobío tiene 25 semanas y la de Arica 44. En 2021 la feria del Biobío tiene 38. En 2022 falta la semana 18 en casi todas las celdas (entre el 2 y el 8 de mayo no hay observación). Son huecos de una serie, no un corte del panel. La regla de huecos de la fase 5 decide si esa serie entra al universo.

## El nombre del producto

El texto crudo del producto cambia de un año a otro. Entre 2021 y 2022 el Jaccard de los textos crudos es 0.493, y entre 2023 y 2024 es 0.194. Con el nombre anterior a `|`, el Jaccard queda en 0.947 y 0.955. El catálogo de alimentos no se reemplazó: cambió la forma de escribir la variedad. La capa silver tiene que usar ese nombre corto como identificador de la serie.

## Por qué 2025 es el último año

El 30 de noviembre de 2026 el archivo llega a la semana 48. Entrenar con un año abierto contaría las semanas 49 a 52 como huecos.

## Alternativas

Entrenar desde 2008 mezcla el panel de una sola región con el panel de nueve. Entrenar desde 2018 bota 2015, 2016 y 2017, que ya tienen cobertura mediana 1. Incluir 2026 usa un año que todavía no termina.
