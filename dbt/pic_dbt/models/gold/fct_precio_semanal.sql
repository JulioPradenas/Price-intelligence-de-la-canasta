-- Panel de modelamiento: una fila por semana x región x tipo de punto x producto x unidad, dentro de la ventana de entrenamiento
-- (docs/adr/001-ventana-entrenamiento.md). `es_elegible` marca las series del universo: al menos 156 semanas observadas y menos de 10 % de
-- huecos en los últimos 3 años.
select
    md5(cast(p.region_id as varchar) || '|' || p.tipo_punto || '|' || p.producto || '|' || p.unidad) as serie_id,
    p.semana_inicio,
    p.anio_iso,
    p.semana_iso,
    p.region_id,
    p.region,
    p.tipo_punto,
    p.grupo,
    p.producto,
    p.producto_base,
    p.variedad,
    p.calidad,
    p.unidad,
    p.unidad_base,
    p.precio_promedio_base,
    ln(p.precio_promedio_base) as log_precio,
    p.n_sectores,
    c.dias_feriado,
    c.semana_fiestas_patrias,
    c.semana_navidad,
    c.semana_ano_nuevo,
    c.semana_santa,
    coalesce(q.cumple_criterio_universo, false) as es_elegible
from {{ ref('int_precio_semanal') }} as p
inner join {{ ref('dim_calendario') }} as c on p.semana_inicio = c.semana_inicio
left join {{ ref('int_serie_calidad') }} as q
    on p.region_id = q.region_id and p.tipo_punto = q.tipo_punto and p.producto = q.producto and p.unidad = q.unidad
where p.semana_inicio >= date '2014-07-21' and p.precio_promedio_base > 0
