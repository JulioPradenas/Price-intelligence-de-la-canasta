from dagster import Definitions

from pic.config import load_settings
from pic.orchestration.assets.bronze import odepa_consumidor, odepa_mayorista
from pic.orchestration.assets.external import indicadores, ine_isup
from pic.orchestration.assets.hello import ckan_ping
from pic.orchestration.resources import ExternalSourcesResource, OdepaCkanResource, WarehouseResource

settings = load_settings()

defs = Definitions(
    assets=[ckan_ping, odepa_consumidor, odepa_mayorista, indicadores, ine_isup],
    resources={
        "warehouse": WarehouseResource(path=str(settings.warehouse_path)),
        "ckan": OdepaCkanResource(),
        "sources": ExternalSourcesResource(),
    },
)
