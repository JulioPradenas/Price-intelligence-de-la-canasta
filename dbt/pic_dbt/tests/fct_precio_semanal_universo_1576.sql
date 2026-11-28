-- El universo del panel debe coincidir con el documentado en docs/adr/001-ventana-entrenamiento.md (1.576 series).
select count(distinct serie_id) as series_elegibles
from {{ ref('fct_precio_semanal') }}
where es_elegible
having count(distinct serie_id) <> 1576
