-- Precio relativo a la base 2023 de las series elegibles al por menor mapeadas a un producto IPC.
-- Base de cada serie = promedio de las semanas que empiezan en 2023 (se exigen al menos 26).
with panel as (

    select * from {{ ref('fct_precio_semanal') }}
    where es_elegible and tipo_punto <> 'Mercado Mayorista'

),

base as (

    select serie_id, avg(precio_promedio_base) as precio_base_2023, count(*) as n_semanas_2023
    from panel
    where semana_inicio between date '2023-01-02' and date '2023-12-31'
    group by serie_id
    having count(*) >= 26

)

select
    panel.serie_id,
    panel.semana_inicio,
    panel.region_id,
    panel.tipo_punto,
    mapa.codigo_producto_ipc,
    panel.precio_promedio_base / base.precio_base_2023 as precio_relativo
from panel
inner join base using (serie_id)
inner join {{ ref('mapa_odepa_ipc') }} as mapa
    on panel.grupo = mapa.grupo_odepa and panel.producto_base = mapa.producto_odepa
where mapa.codigo_producto_ipc is not null and mapa.codigo_producto_ipc <> ''
