-- Σ contribuciones = índice (tolerancia 1e-6) y los pesos suman 1 por semana y ámbito.
select
    semana_inicio,
    ambito,
    sum(contribucion) as suma_contribuciones,
    max(indice) as indice,
    sum(peso) as suma_pesos
from {{ ref('fct_indice_canasta') }}
group by 1, 2
having abs(sum(contribucion) - max(indice)) > 1e-6 or abs(sum(peso) - 1) > 1e-6
