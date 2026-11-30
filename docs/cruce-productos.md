# Cruce consumidor ↔ mayorista

Fase 3, día 2. El seed es `dbt/pic_dbt/seeds/cruce_productos.csv`. Tiene 15 pares. El día 3 completa la lista.

Cada par usa el mismo nombre de producto en los dos lados. La variedad y la calidad son las más frecuentes de esa unidad en el bronze mayorista, con la grafía de ODEPA. `Artic Snow` y `Packham's Triumph` quedan como vienen.

El factor pasa el precio de la unidad de comercialización a pesos por kilo. Si la unidad ya es `$/kilo`, el factor es 1 y el paréntesis solo dice en qué envase se observó ese kilo. Si el texto trae un solo número de kilos (`caja 18 kilos`, `bins (400 kilos)`), ese número es el factor. La fuente es ese texto. Las 15 filas tienen confianza alta.

Quedan fuera de este corte las unidades con un rango (`1,5 a 2 kilos`), las que dicen `volumen en unidades`, y las que no escriben kilos (`$/unidad`, `$/cien`, `$/docena`).
