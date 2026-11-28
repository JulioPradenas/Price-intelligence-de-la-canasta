-- Índice de canasta de alimentos (base 2023 = 100) como suma de contribuciones w_i * precio relativo de cada producto IPC.
-- Pesos: ponderadores IPC base 2023 de los productos con serie ese día, renormalizados a 1 por semana y ámbito.
-- Ámbitos: 'nacional' (todas las regiones) y 'rm' (Región Metropolitana).
with scoped as (

    select semana_inicio, 'nacional' as ambito, codigo_producto_ipc, precio_relativo from {{ ref('int_precio_relativo') }}
    union all
    select semana_inicio, 'rm', codigo_producto_ipc, precio_relativo from {{ ref('int_precio_relativo') }} where region_id = 13

),

by_product as (

    select
        semana_inicio,
        ambito,
        codigo_producto_ipc,
        avg(precio_relativo) as precio_relativo,
        count(*) as n_series
    from scoped
    group by semana_inicio, ambito, codigo_producto_ipc

),

weighted as (

    select
        by_product.*,
        pond.glosa_producto,
        pond.ponderacion_pct_alimentos as peso_ipc,
        pond.ponderacion_pct_alimentos / sum(pond.ponderacion_pct_alimentos) over (partition by by_product.semana_inicio, by_product.ambito) as peso
    from by_product
    inner join {{ ref('ponderadores_ipc') }} as pond on by_product.codigo_producto_ipc = pond.codigo_producto

)

select
    semana_inicio,
    ambito,
    codigo_producto_ipc,
    glosa_producto,
    n_series,
    precio_relativo,
    peso_ipc,
    peso,
    100 * peso * precio_relativo as contribucion,
    sum(100 * peso * precio_relativo) over (partition by semana_inicio, ambito) as indice,
    count(*) over (partition by semana_inicio, ambito) as n_productos,
    sum(peso_ipc) over (partition by semana_inicio, ambito) / 100 as cobertura_peso_alimentos
from weighted
