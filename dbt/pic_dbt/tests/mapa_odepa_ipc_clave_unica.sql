-- Cada producto base de ODEPA debe mapear a un único producto IPC.
select grupo_odepa, producto_odepa, count(*) as n
from {{ ref('mapa_odepa_ipc') }}
group by 1, 2
having count(*) > 1
