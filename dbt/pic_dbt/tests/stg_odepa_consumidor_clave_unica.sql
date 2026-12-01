-- Grano del staging: semana x región x sector x tipo de punto x producto x unidad.
select semana_inicio, region_id, sector, tipo_punto, producto, unidad, count(*) as n
from {{ ref('stg_odepa_consumidor') }}
group by 1, 2, 3, 4, 5, 6
having count(*) > 1
