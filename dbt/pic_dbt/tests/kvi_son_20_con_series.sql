-- La lista debe tener exactamente 20 KVI y todos con series en el panel (docs/resultados.md, Fase 5 día 4).
select count(*) as n_kvi, min(n_series_panel) as min_series
from {{ ref('kvi') }}
where es_kvi
having count(*) <> 20 or min(n_series_panel) < 1
