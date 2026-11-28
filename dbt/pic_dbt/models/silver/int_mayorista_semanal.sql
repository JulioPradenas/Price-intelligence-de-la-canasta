-- Precio mayorista semanal por región, llevado a la unidad base del consumidor con el cruce de productos y ponderado por volumen.
-- Una fila por semana x región del mercado x producto del consumidor x unidad del consumidor. Solo pares de confianza alta o media.
with cruce as (

    select
        producto_consumidor,
        unidad_consumidor,
        producto_mayorista,
        unidad_mayorista,
        calidad,
        confianza
    from {{ ref('cruce_productos') }}
    where confianza in ('alta', 'media')

),

daily as (

    select
        w.semana_inicio,
        w.region_id,
        any_value(w.region) over (partition by w.region_id) as region,
        c.producto_consumidor,
        c.unidad_consumidor,
        c.confianza,
        w.precio_promedio_base,
        -- volumen en unidades base (kg o unidades) para ponderar entre presentaciones distintas
        coalesce(w.volumen, 0) * w.factor_a_base as volumen_base
    from {{ ref('stg_odepa_mayorista') }} as w
    inner join cruce as c
        on lower(strip_accents(w.producto)) = lower(strip_accents(c.producto_mayorista))
        and w.unidad = c.unidad_mayorista
        and w.calidad = c.calidad
    where w.precio_promedio_base > 0

)

select
    semana_inicio,
    region_id,
    any_value(region) as region,
    producto_consumidor,
    unidad_consumidor,
    case
        when sum(volumen_base) > 0 then sum(precio_promedio_base * volumen_base) / sum(volumen_base)
        else avg(precio_promedio_base)
    end as precio_mayorista_base,
    sum(volumen_base) as volumen_base,
    count(*) as n_observaciones,
    min(case when confianza = 'media' then 'media' else 'alta' end) as confianza
from daily
group by semana_inicio, region_id, producto_consumidor, unidad_consumidor
