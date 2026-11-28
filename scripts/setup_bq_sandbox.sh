#!/usr/bin/env bash
# Idempotente: deja listo el dataset gold en el sandbox de BigQuery (sin facturación, sin service account).
# Uso: GCP_PROJECT=<id> ./scripts/setup_bq_sandbox.sh
set -euo pipefail

: "${GCP_PROJECT:?Define GCP_PROJECT en .env}"
LOCATION="${BQ_LOCATION:-US}"
EXPIRATION_SECONDS=$((55 * 24 * 3600))

# El proyecto debe seguir en modo sandbox: si tiene facturación activa, se detiene para no generar costos.
billing=$(gcloud billing projects describe "$GCP_PROJECT" --format="value(billingEnabled)" 2>/dev/null || echo "unknown")
if [[ "$billing" == "True" ]]; then
  echo "ERROR: ${GCP_PROJECT} tiene facturación activa. Este proyecto debe correr en sandbox (gratis)." >&2
  exit 1
fi

gcloud services enable bigquery.googleapis.com --project "$GCP_PROJECT"

if bq --project_id="$GCP_PROJECT" show --dataset "${GCP_PROJECT}:gold" >/dev/null 2>&1; then
  echo "dataset gold: ya existe"
else
  bq --project_id="$GCP_PROJECT" --location="$LOCATION" mk --dataset \
    --default_table_expiration "$EXPIRATION_SECONDS" "${GCP_PROJECT}:gold"
fi

bq --project_id="$GCP_PROJECT" ls
