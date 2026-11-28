from dagster import Definitions

from pic.config import load_settings
from pic.orchestration.assets.bronze import odepa_consumidor
from pic.orchestration.assets.hello import ckan_ping
from pic.orchestration.resources import OdepaCkanResource, WarehouseResource

settings = load_settings()

defs = Definitions(
    assets=[ckan_ping, odepa_consumidor],
    resources={"warehouse": WarehouseResource(path=str(settings.warehouse_path)), "ckan": OdepaCkanResource()},
)
