{{ config(severity='warn', store_failures=true, store_failures_as='table', schema='silver', alias='falla_series_saltos') }}
-- Series del universo con más de 2 % de sus variaciones semanales a más de 3 desviaciones estándar de la media de la serie.
-- Bajo normalidad se esperaría 0,27 %; 2 % indica saltos frecuentes (cambio de calidad o de unidad, errores de digitación).
select region_id, tipo_punto, producto, unidad, n_semanas, n_saltos_3sigma, pct_saltos_3sigma
from {{ ref('int_serie_calidad') }}
where cumple_criterio_universo and pct_saltos_3sigma > 0.02
