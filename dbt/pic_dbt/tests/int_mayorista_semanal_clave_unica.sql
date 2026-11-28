-- Grano: semana x región del mercado x producto del consumidor x unidad del consumidor.
select semana_inicio, region_id, producto_consumidor, unidad_consumidor, count(*) as n
from {{ ref('int_mayorista_semanal') }}
group by 1, 2, 3, 4
having count(*) > 1
