from dagster import Definitions

from pic.orchestration.assets.hello import ckan_ping
from pic.orchestration.assets.indicadores import indicadores
from pic.orchestration.assets.ine_isup import ine_isup
from pic.orchestration.assets.odepa_consumidor import odepa_consumidor
from pic.orchestration.assets.odepa_mayorista import odepa_mayorista

defs = Definitions(assets=[ckan_ping, odepa_consumidor, odepa_mayorista, ine_isup, indicadores])
