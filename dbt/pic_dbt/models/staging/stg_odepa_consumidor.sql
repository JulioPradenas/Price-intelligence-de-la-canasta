-- Precios semanales al consumidor, tipados y con nombres normalizados. Una fila por semana x región x sector x tipo de punto x producto x unidad.
with source as (

    select * from {{ source('bronze', 'odepa_consumidor') }}

),

renamed as (

    select
        cast("Fecha inicio" as date) as semana_inicio,
        cast("Fecha termino" as date) as semana_fin,
        cast("ID region" as integer) as region_id,
        trim(replace("Region", chr(160), ' ')) as region,
        trim(replace("Sector", chr(160), ' ')) as sector,
        trim(replace("Tipo de punto monitoreo", chr(160), ' ')) as tipo_punto,
        trim(replace("Grupo", chr(160), ' ')) as grupo,
        regexp_replace(trim(replace("Producto", chr(160), ' ')), '\s*\|\s*', '|', 'g') as producto,
        trim(replace(split_part("Producto", '|', 1), chr(160), ' ')) as producto_base,
        nullif(trim(split_part("Producto", '|', 2)), '') as variedad,
        nullif(trim(split_part("Producto", '|', 3)), '') as calidad,
        trim(replace("Unidad", chr(160), ' ')) as unidad,
        try_cast(replace("Precio minimo", ',', '.') as double) as precio_min,
        try_cast(replace("Precio maximo", ',', '.') as double) as precio_max,
        try_cast(replace("Precio promedio", ',', '.') as double) as precio_promedio,
        _source_year as anio_archivo,
        _ingested_at as ingested_at
    from source

),

units as (

    select unidad, nullif(unidad_base, '') as unidad_base, factor_a_base from {{ ref('unidades') }}

)

select
    renamed.semana_inicio,
    renamed.semana_fin,
    isoyear(renamed.semana_inicio) as anio_iso,
    weekofyear(renamed.semana_inicio) as semana_iso,
    renamed.region_id,
    renamed.region,
    renamed.sector,
    renamed.tipo_punto,
    renamed.grupo,
    renamed.producto,
    renamed.producto_base,
    renamed.variedad,
    renamed.calidad,
    renamed.unidad,
    units.unidad_base,
    units.factor_a_base,
    renamed.precio_min,
    renamed.precio_max,
    renamed.precio_promedio,
    renamed.precio_promedio / units.factor_a_base as precio_promedio_base,
    coalesce(
        renamed.precio_min > renamed.precio_max
        or renamed.precio_promedio not between renamed.precio_min and renamed.precio_max,
        false
    ) as rango_invalido,
    renamed.anio_archivo,
    renamed.ingested_at
from renamed
left join units on renamed.unidad = units.unidad
