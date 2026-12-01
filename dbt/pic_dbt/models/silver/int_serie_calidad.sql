-- Calidad de cada serie (región x tipo de punto x producto x unidad) dentro de la ventana de entrenamiento (docs/adr/001-ventana-entrenamiento.md).
{{ config(materialized='table') }}

{% set train_start = "date '2014-07-21'" %}

with series as (

    select
        region_id,
        tipo_punto,
        producto,
        unidad,
        semana_inicio,
        precio_promedio_base,
        ln(precio_promedio_base) as log_precio,
        lag(semana_inicio) over w as semana_anterior,
        ln(precio_promedio_base) - lag(ln(precio_promedio_base)) over w as delta_log
    from {{ ref('int_precio_semanal') }}
    where semana_inicio >= {{ train_start }} and precio_promedio_base > 0
    window w as (partition by region_id, tipo_punto, producto, unidad order by semana_inicio)

),

consecutive as (

    select
        *,
        (semana_inicio - semana_anterior) / 7 - 1 as semanas_faltantes,
        case when semana_inicio - semana_anterior = 7 then delta_log end as delta_log_consecutivo
    from series

),

stats as (

    select
        region_id,
        tipo_punto,
        producto,
        unidad,
        count(*) as n_semanas,
        min(semana_inicio) as primera_semana,
        max(semana_inicio) as ultima_semana,
        coalesce(max(semanas_faltantes), 0) as max_hueco_semanas,
        count(*) filter (where semanas_faltantes > 4) as n_huecos_mayores_4,
        count(*) filter (where semana_inicio >= (select max(semana_inicio) from series) - 7 * 155) as n_semanas_ultimos_3_anios,
        avg(delta_log_consecutivo) as delta_media,
        stddev_samp(delta_log_consecutivo) as delta_sigma,
        count(delta_log_consecutivo) as n_deltas
    from consecutive
    group by region_id, tipo_punto, producto, unidad

),

jumps as (

    select
        c.region_id,
        c.tipo_punto,
        c.producto,
        c.unidad,
        count(*) filter (where abs(c.delta_log_consecutivo - s.delta_media) > 3 * s.delta_sigma) as n_saltos_3sigma
    from consecutive as c
    inner join stats as s using (region_id, tipo_punto, producto, unidad)
    where s.delta_sigma > 0
    group by c.region_id, c.tipo_punto, c.producto, c.unidad

)

select
    stats.*,
    coalesce(jumps.n_saltos_3sigma, 0) as n_saltos_3sigma,
    coalesce(jumps.n_saltos_3sigma, 0)::double / nullif(stats.n_deltas, 0) as pct_saltos_3sigma,
    1 - stats.n_semanas_ultimos_3_anios::double / 156 as pct_huecos_ultimos_3_anios,
    stats.n_semanas >= 156 and stats.n_semanas_ultimos_3_anios >= 0.9 * 156 as cumple_criterio_universo
from stats
left join jumps using (region_id, tipo_punto, producto, unidad)
