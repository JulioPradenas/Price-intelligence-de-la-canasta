select serie_id, semana_inicio, count(*) as n
from {{ ref('fct_precio_semanal') }}
group by 1, 2
having count(*) > 1
