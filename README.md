# Price Intelligence de la canasta

Forecasting probabilístico de precios semanales (ODEPA) por producto × región × tipo de punto, transmisión mayorista → retail y alertas con control de falsas alarmas.

Costo: USD 0 y sin tarjeta de crédito. El warehouse es DuckDB local; solo las tablas chicas de gold se publican en el sandbox de BigQuery para Looker Studio, y la API corre en Render free.

Plan: [docs/implementation-plan-price-intelligence-canasta.md](docs/implementation-plan-price-intelligence-canasta.md)

## Setup

```bash
make setup          # uv sync, carpetas, .env desde .env.example
make test
make dagster        # UI en http://localhost:3000

# Opcional, para publicar gold: proyecto GCP sin facturación en GCP_PROJECT
gcloud auth application-default login
make bq-sandbox     # dataset gold con expiración de 55 días (proyecto canasta-516112, sin facturación)
```

## Estado

| Fase | Semana | Estado |
|---|---|---|
| 1. Ingesta ODEPA consumidor | S1 | lista: bronze 2008–2026 y EDA |
| 2. Fuentes complementarias | S2 | lista: bronze, ponderadores y ventana 2015–2025 |
| 3. Cruce consumidor ↔ mayorista | S3 | en curso (día 1: candidatos de frutas y hortalizas) |
