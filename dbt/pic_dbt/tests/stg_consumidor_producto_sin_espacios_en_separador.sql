-- ODEPA escribió `Tomate | Larga vida | Primera` en 2022-2023; sin normalizar, cada serie se parte en dos (docs/resultados.md, corrección del 29-nov-2026).
select distinct producto
from {{ ref('stg_odepa_consumidor') }}
where producto like '% |%' or producto like '%| %'
