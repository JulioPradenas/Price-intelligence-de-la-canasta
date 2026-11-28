import os
from dataclasses import dataclass

from dotenv import load_dotenv

DEFAULT_LOCATION = "southamerica-west1"
DATASETS = ("bronze", "silver", "gold")


@dataclass(frozen=True)
class Settings:
    gcp_project: str
    bq_location: str
    datasets: tuple[str, ...]

    def dataset_id(self, layer: str) -> str:
        return f"{self.gcp_project}.{layer}"


def load_settings(dotenv: bool = True) -> Settings:
    if dotenv:
        load_dotenv()
    project = os.environ.get("GCP_PROJECT")
    if not project:
        raise RuntimeError("GCP_PROJECT no está definido; cópialo desde .env.example a .env")
    return Settings(
        gcp_project=project,
        bq_location=os.environ.get("BQ_LOCATION", DEFAULT_LOCATION),
        datasets=DATASETS,
    )
