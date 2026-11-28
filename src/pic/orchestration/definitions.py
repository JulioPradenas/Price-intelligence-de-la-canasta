from dagster import Definitions

from pic.orchestration.assets.hello import ckan_ping

defs = Definitions(assets=[ckan_ping])
