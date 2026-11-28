import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_WAREHOUSE = Path("data/warehouse/pic.duckdb")
DEFAULT_BQ_LOCATION = "US"
SCHEMAS = ("bronze", "silver", "gold")
PUBLISH_DATASET = "gold"


@dataclass(frozen=True)
class Settings:
    warehouse_path: Path
    gcp_project: str | None
    bq_location: str
    schemas: tuple[str, ...]

    def publish_dataset_id(self) -> str:
        # Solo la publicación al sandbox de BigQuery necesita proyecto GCP; el resto corre local.
        if not self.gcp_project:
            raise RuntimeError("GCP_PROJECT no está definido; es necesario solo para publicar gold en el sandbox de BigQuery")
        return f"{self.gcp_project}.{PUBLISH_DATASET}"


def load_settings(dotenv: bool = True) -> Settings:
    if dotenv:
        load_dotenv()
    return Settings(
        warehouse_path=Path(os.environ.get("WAREHOUSE_PATH", DEFAULT_WAREHOUSE)),
        gcp_project=os.environ.get("GCP_PROJECT") or None,
        bq_location=os.environ.get("BQ_LOCATION", DEFAULT_BQ_LOCATION),
        schemas=SCHEMAS,
    )
