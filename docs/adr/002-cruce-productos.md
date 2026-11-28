# ADR 002: Cruce consumidor a mayorista de frutas y hortalizas

Estado: aceptada (28-nov-2026). Código: `src/pic/crosswalk/`, `scripts/build_cruce_seed.py`. Seed: `dbt/pic_dbt/seeds/cruce_productos.csv`.

## Contexto

El consumidor de ODEPA publica precios semanales por kilo o por unidad. El mayorista publica precios diarios por unidad de comercialización muy heterogénea (210 unidades distintas desde 2014-07, como `$/caja 20 kilos`, `$/bins (400 kilos)`, `$/cien`, `$/docena de atados`).
La transmisión mayorista a retail (Fase 9) y el índice de canasta necesitan ambos precios en la misma unidad base.

## Decisión

1. **Ámbito.** Solo frutas y hortalizas con el mismo nombre base en ambos lados (sin tildes ni mayúsculas), calidad `Primera`, desde 2014-07-21 (ADR 001). Hay 46 productos en común, 12 solo en el consumidor (aceitunas) y 37 solo en el mayorista.
2. **Factor desde el texto de la unidad, sin supuestos de peso.** `pic.crosswalk.units.parse_unit` convierte lo que la unidad declara: `$/caja 20 kilos` es 20 kg, `$/cien` es 100 unidades, `$/botella 900 ml` es 0,9 litros. Si el texto no trae cantidad (`$/atado`, `$/paquete`, `$/docena de atados`, `$/caja 36 atados`) no se convierte y el par no entra al seed. Las matas (plantas) cuentan como unidades: `$/docena de matas` son 12.
   Esto descarta pares que necesitarían un peso por unidad inventado. A cambio, productos como acelga, perejil o cilantro quedan fuera del cruce.
3. **Misma unidad base en ambos lados.** Un consumidor en `$/kilo` solo se cruza con unidades mayoristas en kilos, y uno en `$/unidad` solo con unidades en unidades. No se convierte entre kilos y unidades.
4. **Unidades relevantes.** Se conservan las unidades mayoristas con al menos 2 % de las filas del producto.
5. **Un par por unidad mayorista.** El precio por unidad base es `precio_mayorista / factor_a_base`. El agregado semanal por producto se hace en silver ponderando por volumen.
6. **Confianza.** `alta`: factor exacto del texto y ratio plausible. `media`: factor aproximado (rango o canastillos, punto medio). `baja`: ratio fuera de [1, 8] o sin semanas en común; con nota y excluido del índice.
7. **Validación.** Para cada par se calcula la mediana semanal de `precio_retail / precio_mayorista_por_base` (retail = feria libre, supermercado, mercado minorista y supermercado en línea).

## Resultado

| Medida | Valor |
|---|---|
| Pares | 187 en 40 productos del consumidor (155 en kg, 32 en unidades) |
| Confianza | 179 alta, 3 media, 5 baja |
| Ratio retail/mayorista (pares alta y media) | mínimo 1,01; mediana 2,16; máximo 4,23. Ninguno sobre 5 |
| Pares con ratio < 1 | 2: plátano (`$/caja 20 kilos`, 0,98) y choclo (`$/saco 50 unidades`, 1,00). Marcados `baja` con nota |
| Pares sin semanas en común | 3 de maracuyá. Marcados `baja` |

Productos con menor ratio mediano: plátano 0,98, mango 1,28, apio 1,32, coliflor 1,52, repollo 1,53. Con mayor: uva 3,14, zapallo italiano 3,11, mandarina 2,80, tuna 2,55.

El ratio de plátano menor que 1 no se pudo explicar con los datos: las hipótesis son calidad, calibre u origen distintos entre ambos lados o un peso real de la caja distinto del declarado. Mientras no se revise, esos pares quedan fuera del índice.

## Consecuencias

- El cruce cubre solo los productos cuya unidad mayorista declara cantidad. Para ampliar a atados, docenas y paquetes hay que incorporar pesos medios con fuente externa; se haría como pares `confianza = baja`.
- La comparación se hace a nivel de producto base y calidad `Primera`, no por variedad (`variedad = '*'`). Un cruce por variedad exigiría homologar los nombres de variedades entre ambos lados, lo que no se hizo.
- `parse_unit` también normaliza las 21 unidades del consumidor (`kg`, `unidad`, `litro`), que silver usará para el precio normalizado.
- Si ODEPA agrega unidades nuevas, `scripts/build_cruce_seed.py` las recoge solo si el texto declara cantidad. Los tests de `tests/crosswalk` fallan si el seed deja de ser reproducible desde el texto de la unidad.
