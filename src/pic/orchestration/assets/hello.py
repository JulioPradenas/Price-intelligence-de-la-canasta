from dagster import MaterializeResult, asset

ODEPA_PORTAL = "https://datos.odepa.gob.cl"


@asset(group_name="hello", description="Asset trivial para validar la instalación de Dagster (sin llamadas de red).")
def ckan_ping() -> MaterializeResult:
    return MaterializeResult(metadata={"portal": ODEPA_PORTAL})
