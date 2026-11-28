-- Serie semanal: promedio de los sectores de una región. Una fila por semana x región x tipo de punto x producto x unidad.
select
    semana_inicio,
    anio_iso,
    semana_iso,
    region_id,
    any_value(region) as region,
    tipo_punto,
    any_value(grupo) as grupo,
    producto,
    any_value(producto_base) as producto_base,
    any_value(variedad) as variedad,
    any_value(calidad) as calidad,
    unidad,
    any_value(unidad_base) as unidad_base,
    any_value(factor_a_base) as factor_a_base,
    avg(precio_promedio) as precio_promedio,
    avg(precio_promedio_base) as precio_promedio_base,
    count(*) as n_sectores,
    sum(case when rango_invalido then 1 else 0 end) as n_rango_invalido
from {{ ref('stg_odepa_consumidor') }}
group by semana_inicio, anio_iso, semana_iso, region_id, tipo_punto, producto, unidad
