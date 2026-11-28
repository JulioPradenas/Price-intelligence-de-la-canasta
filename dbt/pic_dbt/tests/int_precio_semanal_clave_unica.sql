-- Grano de la serie: semana x región x tipo de punto x producto x unidad.
select semana_inicio, region_id, tipo_punto, producto, unidad, count(*) as n
from {{ ref('int_precio_semanal') }}
group by 1, 2, 3, 4, 5
having count(*) > 1
