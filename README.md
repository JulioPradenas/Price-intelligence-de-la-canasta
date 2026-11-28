# Price Intelligence de la canasta

Forecasting probabilístico de precios semanales (ODEPA) por producto × región × tipo de punto, transmisión mayorista → retail y alertas con control de falsas alarmas.

Plan: [docs/implementation-plan-price-intelligence-canasta.md](docs/implementation-plan-price-intelligence-canasta.md)

## Setup

```bash
make setup          # uv sync, .env desde .env.example
# completar GCP_PROJECT en .env
make gcp            # datasets bronze/silver/gold + service account (idempotente)
make test
make dagster        # UI en http://localhost:3000
```

## Estado

| Fase | Semana | Estado |
|---|---|---|
| 1. Ingesta ODEPA consumidor | S1 | en curso (día 1: entorno local listo, GCP pendiente) |
