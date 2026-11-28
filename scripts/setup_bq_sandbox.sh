#!/usr/bin/env bash
# Idempotente: deja listo el dataset gold en el sandbox de BigQuery (sin facturación, sin service account).
# Requisitos previos (verificados fuera de este script): API de BigQuery habilitada y facturación deshabilitada.
# Uso: GCP_PROJECT=<id> ./scripts/setup_bq_sandbox.sh
set -euo pipefail

: "${GCP_PROJECT:?Define GCP_PROJECT en .env}"
LOCATION="${BQ_LOCATION:-US}"
EXPIRATION_SECONDS=$((55 * 24 * 3600))

if bq --project_id="$GCP_PROJECT" show --dataset "${GCP_PROJECT}:gold" >/dev/null 2>&1; then
  echo "dataset gold: ya existe"
else
  bq --project_id="$GCP_PROJECT" --location="$LOCATION" mk --dataset \
    --default_table_expiration "$EXPIRATION_SECONDS" "${GCP_PROJECT}:gold"
fi

bq --project_id="$GCP_PROJECT" ls
