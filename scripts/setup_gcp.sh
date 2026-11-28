#!/usr/bin/env bash
# Idempotente: crea datasets bronze/silver/gold y la service account del pipeline.
# Uso: GCP_PROJECT=<id> ./scripts/setup_gcp.sh
set -euo pipefail

: "${GCP_PROJECT:?Define GCP_PROJECT}"
LOCATION="${BQ_LOCATION:-southamerica-west1}"
SA_NAME="pic-pipeline"
SA_EMAIL="${SA_NAME}@${GCP_PROJECT}.iam.gserviceaccount.com"

gcloud services enable bigquery.googleapis.com --project "$GCP_PROJECT"

for dataset in bronze silver gold; do
  if bq --project_id="$GCP_PROJECT" show --dataset "${GCP_PROJECT}:${dataset}" >/dev/null 2>&1; then
    echo "dataset ${dataset}: ya existe"
  else
    bq --project_id="$GCP_PROJECT" --location="$LOCATION" mk --dataset "${GCP_PROJECT}:${dataset}"
  fi
done

if gcloud iam service-accounts describe "$SA_EMAIL" --project "$GCP_PROJECT" >/dev/null 2>&1; then
  echo "service account ${SA_EMAIL}: ya existe"
else
  gcloud iam service-accounts create "$SA_NAME" --project "$GCP_PROJECT" --display-name "PIC pipeline"
fi

for role in roles/bigquery.dataEditor roles/bigquery.jobUser; do
  gcloud projects add-iam-policy-binding "$GCP_PROJECT" \
    --member "serviceAccount:${SA_EMAIL}" --role "$role" --condition=None --quiet >/dev/null
done

echo "Listo. Datasets:"
bq --project_id="$GCP_PROJECT" ls
echo "Alerta de presupuesto (USD 10): créala en Billing > Budgets & alerts."
