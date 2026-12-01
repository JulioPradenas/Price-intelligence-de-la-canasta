-- Una fila por semana ODEPA (lunes a viernes), de la semana que contiene el 1-ene-2008 a la que contiene el 31-dic-2027.
with weeks as (

    select cast(unnest(generate_series(date '2007-12-31', date '2027-12-27', interval 7 day)) as date) as semana_inicio

),

holidays as (

    select cast(fecha as date) as fecha, nombre, es_dia_semana from {{ ref('feriados_chile') }}

),

per_week as (

    select
        weeks.semana_inicio,
        count(holidays.fecha) filter (where holidays.es_dia_semana) as dias_feriado,
        string_agg(holidays.nombre, ' | ' order by holidays.fecha) as feriados,
        coalesce(bool_or(month(holidays.fecha) = 9 and day(holidays.fecha) in (18, 19)), false) as semana_fiestas_patrias,
        coalesce(bool_or(holidays.nombre = 'Navidad'), false) as semana_navidad,
        coalesce(bool_or(holidays.nombre = 'Año Nuevo'), false) as semana_ano_nuevo,
        coalesce(bool_or(holidays.nombre = 'Viernes Santo'), false) as semana_santa
    from weeks
    left join holidays on holidays.fecha between weeks.semana_inicio and weeks.semana_inicio + 6
    group by weeks.semana_inicio

)

select
    semana_inicio,
    semana_inicio + 4 as semana_fin,
    isoyear(semana_inicio) as anio_iso,
    weekofyear(semana_inicio) as semana_iso,
    year(semana_inicio + 3) as anio,
    month(semana_inicio + 3) as mes,
    quarter(semana_inicio + 3) as trimestre,
    dias_feriado,
    coalesce(feriados, '') as feriados,
    semana_fiestas_patrias,
    semana_navidad,
    semana_ano_nuevo,
    semana_santa
from per_week
