from dagster import Definitions

from pic.orchestration.assets.hello import ckan_ping
from pic.orchestration.assets.odepa_consumidor import odepa_consumidor

defs = Definitions(assets=[ckan_ping, odepa_consumidor])
