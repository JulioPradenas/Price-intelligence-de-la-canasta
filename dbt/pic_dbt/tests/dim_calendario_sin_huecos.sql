-- 2008-2027 sin semanas faltantes: cada semana debe ser exactamente 7 días después de la anterior y el rango debe cubrir los dos años completos.
with ordered as (

    select semana_inicio, semana_inicio - lag(semana_inicio) over (order by semana_inicio) as dias_desde_anterior
    from {{ ref('dim_calendario') }}

)

select semana_inicio, dias_desde_anterior from ordered where dias_desde_anterior is not null and dias_desde_anterior <> 7
union all
select min(semana_inicio), null from {{ ref('dim_calendario') }} having min(semana_inicio) > date '2007-12-31'
union all
select max(semana_inicio), null from {{ ref('dim_calendario') }} having max(semana_inicio) < date '2027-12-27'
