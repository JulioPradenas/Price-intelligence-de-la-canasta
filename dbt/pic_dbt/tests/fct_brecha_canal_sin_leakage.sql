-- Recalcula p50 y p90 de una muestra de filas solo con las semanas previas de la misma serie y compara con el modelo.
with sample as (

    select * from {{ ref('fct_brecha_canal') }}
    where ratio_p90_104s is not null and hash(producto || region_id::varchar || semana_inicio::varchar) % 200 = 0

),

recomputed as (

    select
        s.semana_inicio,
        s.region_id,
        s.producto,
        s.unidad,
        s.ratio_p50_104s,
        s.ratio_p90_104s,
        quantile_cont(h.ratio_sup_feria, 0.5) as p50_check,
        quantile_cont(h.ratio_sup_feria, 0.9) as p90_check,
        max(h.semana_inicio) as ultima_semana_usada
    from sample as s
    inner join {{ ref('fct_brecha_canal') }} as h
        on s.region_id = h.region_id and s.producto = h.producto and s.unidad = h.unidad
        and h.semana_inicio < s.semana_inicio
        and h.semana_inicio >= s.semana_inicio - interval 728 days
    group by s.semana_inicio, s.region_id, s.producto, s.unidad, s.ratio_p50_104s, s.ratio_p90_104s

)

select *
from recomputed
where abs(ratio_p50_104s - p50_check) > 1e-9
   or abs(ratio_p90_104s - p90_check) > 1e-9
   or ultima_semana_usada >= semana_inicio
