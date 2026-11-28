-- Precios diarios mayoristas de frutas y hortalizas, tipados. Una fila por día x mercado x producto x variedad x calidad x unidad x origen.
with source as (

    select * from {{ source('bronze', 'odepa_mayorista') }}

),

renamed as (

    select
        cast("Fecha" as date) as fecha,
        cast(date_trunc('week', cast("Fecha" as date)) as date) as semana_inicio,
        cast("ID region" as integer) as region_id,
        trim(replace("Region", chr(160), ' ')) as region,
        trim(replace("Mercado", chr(160), ' ')) as mercado,
        trim(replace("Subsector", chr(160), ' ')) as subsector,
        trim(replace("Producto", chr(160), ' ')) as producto,
        trim(replace("Variedad / Tipo", chr(160), ' ')) as variedad,
        trim(replace("Calidad", chr(160), ' ')) as calidad,
        trim(replace("Unidad de comercializacion", chr(160), ' ')) as unidad,
        trim(replace("Origen", chr(160), ' ')) as origen,
        try_cast(replace("Volumen", ',', '.') as double) as volumen,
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
    renamed.*,
    units.unidad_base,
    units.factor_a_base,
    renamed.precio_promedio / units.factor_a_base as precio_promedio_base
from renamed
left join units on renamed.unidad = units.unidad
