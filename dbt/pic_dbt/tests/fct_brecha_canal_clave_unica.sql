select semana_inicio, region_id, producto, unidad, count(*) as n
from {{ ref('fct_brecha_canal') }}
group by 1, 2, 3, 4
having count(*) > 1
