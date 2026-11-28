{{ config(severity='warn', store_failures=true, store_failures_as='table', schema='silver', alias='falla_series_huecos') }}
-- Series del universo con algún hueco de más de 4 semanas consecutivas sin dato (después de 2014-07-21).
select region_id, tipo_punto, producto, unidad, n_semanas, max_hueco_semanas, n_huecos_mayores_4
from {{ ref('int_serie_calidad') }}
where cumple_criterio_universo and n_huecos_mayores_4 > 0
