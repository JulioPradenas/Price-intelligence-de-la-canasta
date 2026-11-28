-- Brecha entre canales: ratio precio supermercado / precio feria libre por producto x región, con p50 y p90 rodantes de 104 semanas.
-- Los percentiles usan solo semanas anteriores (ventana de 728 días hasta el día previo): sin leakage. Se exigen 26 semanas previas.
{{ config(materialized='table') }}

with pairs as (

    select
        sup.semana_inicio,
        sup.region_id,
        sup.region,
        sup.grupo,
        sup.producto,
        sup.unidad,
        sup.precio_promedio_base as precio_supermercado,
        fer.precio_promedio_base as precio_feria,
        sup.precio_promedio_base / fer.precio_promedio_base as ratio_sup_feria
    from {{ ref('int_precio_semanal') }} as sup
    inner join {{ ref('int_precio_semanal') }} as fer
        on sup.semana_inicio = fer.semana_inicio
        and sup.region_id = fer.region_id
        and sup.producto = fer.producto
        and sup.unidad = fer.unidad
    where sup.tipo_punto = 'Supermercado'
      and fer.tipo_punto = 'Feria libre'
      and sup.semana_inicio >= date '2014-07-21'
      and sup.precio_promedio_base > 0
      and fer.precio_promedio_base > 0

),

rolling as (

    select
        *,
        count(ratio_sup_feria) over w as n_semanas_previas,
        quantile_cont(ratio_sup_feria, 0.5) over w as ratio_p50_104s,
        quantile_cont(ratio_sup_feria, 0.9) over w as ratio_p90_104s
    from pairs
    window w as (
        partition by region_id, producto, unidad
        order by semana_inicio
        range between interval 728 days preceding and interval 1 day preceding
    )

)

select
    semana_inicio,
    region_id,
    region,
    grupo,
    producto,
    unidad,
    precio_supermercado,
    precio_feria,
    ratio_sup_feria,
    n_semanas_previas,
    case when n_semanas_previas >= 26 then ratio_p50_104s end as ratio_p50_104s,
    case when n_semanas_previas >= 26 then ratio_p90_104s end as ratio_p90_104s,
    n_semanas_previas >= 26 and ratio_sup_feria > ratio_p90_104s as brecha_sobre_p90
from rolling
