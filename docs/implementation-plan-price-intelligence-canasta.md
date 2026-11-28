# Plan de implementación: Price Intelligence de la canasta

**Duración total:** 12 semanas
**Horas por semana:** ~10 h (5 sesiones de 2 h)
**Inicio:** lunes 30-nov-2026
**Deadline:** viernes 26-feb-2027 (12 semanas de trabajo + 1 semana calendario de fiestas absorbida en la fase 4)
**Fuente:** Notion > Búsqueda de empleo > Ideas de proyectos > "Price intelligence de la canasta" (Estado: Propuesta, revisión 27-nov-2026)

Supuestos (ajustables): 12 semanas a 10 h/sem según la estimación de Notion. La fase 4 se estira del 21-dic al 1-ene por Navidad y Año Nuevo; si se pierde más tiempo se aplica el orden de recorte del final.

---

## Brechas que cubre

Derivadas de los avisos enlazados en la propuesta.

| ID | Brecha | Aviso | Semanas |
|---|---|---|---|
| G1 | Forecasting probabilístico (cuantiles) con backtesting vs baselines | BC Tecnología, DS Analítica Avanzada | S6, S7, S8 |
| G2 | Orquestación Dagster + BigQuery + dbt en producción | BC Tecnología | S1–S5, S11 |
| G3 | Pricing: KVIs y monitoreo competitivo de precios | Cencosud, Ingeniero/a de Precios | S5, S10, S12 |
| G4 | Econometría de series de tiempo (cointegración, asimetría) | Cencosud, DS Sr | S3, S9 |
| G5 | MLOps: registro de modelos, drift, API desplegada | BC Tecnología, Sodimac DS Sr | S8, S11 |
| G6 | GenAI aplicado con control de alucinación | Cencosud, DS Sr | S12 |

Fuera de alcance explícito: elasticidad (ODEPA no trae unidades vendidas) y comparación por cadena (ODEPA mide por tipo de punto).

---

## Decisiones técnicas cerradas

- **Serie:** producto × región × tipo_punto, frecuencia semanal, target `log(precio_promedio)` en unidad normalizada ($/kg, $/unidad, $/litro).
- **Universo:** series con ≥ 156 semanas observadas y < 10 % de huecos en los últimos 3 años. La ventana de entrenamiento se fija tras el mapa de cobertura (S2).
- **Horizonte:** 1–8 semanas. Backtesting rolling-origin: 12 orígenes, h = 8, step = 4.
- **Baselines:** Naive, SeasonalNaive(52), AutoETS, AutoARIMA (`statsforecast`).
- **Modelo global:** LightGBM vía `mlforecast`, con intervalos conformales nativos (`PredictionIntervals`).
- **Reconciliación:** solo sobre **contribuciones al índice** `w_i · p_it / p_i,base`, que sí suman al índice de canasta. Jerarquía canasta → grupo → producto. MinT-shrink con `hierarchicalforecast`. Los precios individuales no se reconcilian.
- **TimesFM:** benchmark acotado a 1 sesión sobre ~200 series KVI. Si no corre en CPU en ese tiempo, se documenta y se descarta.
- **Stack núcleo (5):** BigQuery, dbt, Dagster, MLflow, FastAPI/Cloud Run. Periféricos ligeros en S12: Looker Studio y Gemini.
- **MLflow** local con backend sqlite (sin costo de servidor). Entorno con `uv`.

---

## Checklist de entorno (antes de la semana 1)

- [ ] Repo `price-intelligence-canasta` en GitHub
- [ ] `uv init` + `pyproject.toml` con: dagster, dagster-webserver, dagster-dbt, dagster-gcp, dbt-bigquery, pandas, pyarrow, statsforecast, mlforecast, hierarchicalforecast, utilsforecast, lightgbm, statsmodels, mlflow, fastapi, uvicorn, google-cloud-bigquery, holidays, ruff, pytest
- [ ] Proyecto GCP con BigQuery habilitado, datasets `bronze`, `silver`, `gold` (región `southamerica-west1`)
- [ ] Service account con roles BigQuery Data Editor + Job User; key fuera del repo
- [ ] `.env` (gitignored) con `GCP_PROJECT`, `GOOGLE_APPLICATION_CREDENTIALS`, `GEMINI_API_KEY`
- [ ] Alerta de presupuesto en GCP (USD 10)

---

## Estructura del repo

```
price-intelligence-canasta/
├── pyproject.toml
├── Makefile
├── Dockerfile
├── .env.example
├── src/pic/
│   ├── ingest/          # ckan.py, odepa_consumidor.py, odepa_mayorista.py, ine.py, mindicador.py
│   ├── orchestration/   # definitions.py, assets/, checks.py, schedules.py
│   ├── forecasting/     # panel.py, baselines.py, global_model.py, backtest.py, reconcile.py, timesfm_bench.py
│   ├── transmission/    # unit_root.py, cointegration.py, ecm_asym.py, nardl.py
│   ├── alerts/          # conformal_pvalues.py, gap_canal.py, ranking.py
│   ├── api/             # main.py, schemas.py
│   └── summary/         # gemini_weekly.py
├── dbt/pic_dbt/
│   ├── models/staging/  # stg_odepa_consumidor, stg_odepa_mayorista, stg_indicadores
│   ├── models/silver/   # int_precio_semanal, int_mayorista_semanal, dim_calendario
│   ├── models/gold/     # fct_precio_semanal, fct_indice_canasta, fct_brecha_canal
│   ├── seeds/           # cruce_productos.csv, ponderadores_ipc.csv, kvi.csv
│   └── tests/
├── notebooks/           # 01_eda_consumidor, 02_cobertura, 03_transmision, 04_alertas_retro
├── tests/
└── docs/                # este plan, fuentes.md, adr/, resultados.md
```

---

## Fase 1: Ingesta de ODEPA consumidor (Semana 1, 30-nov a 4-dic)

**Objetivo:** 2008–2026 de precios al consumidor en BigQuery bronze, cargados por Dagster de forma incremental.
**Brechas:** G2

| Día | Tarea | Herramienta | Listo cuando |
|---|---|---|---|
| 1 | Setup: repo, `uv`, datasets en GCP, service account | uv, gcloud | `bq ls` muestra bronze/silver/gold; `uv run dagster --version` responde |
| 2 | Hello-world de Dagster: un asset trivial | Dagster | `dagster dev` muestra el asset materializado en verde |
| 3 | Cliente CKAN: `package_show?id=precios-consumidor`, listar recursos por año, descargar 2026 | requests, CKAN API | CSV 2026 en `data/raw/` con checksum; 19 recursos listados (2008–2026) |
| 4 | Asset particionado por año (`StaticPartitionsDefinition`) que carga a `bronze.odepa_consumidor` con `_source_year` e `_ingested_at` | dagster-gcp, BigQuery load job | 19 particiones materializadas; `COUNT(*)` por año sin años vacíos |
| 5 | EDA: shape, dtypes, nulls, cardinalidad de producto/región/tipo_punto, cambios de esquema entre años | pandas, notebook | `01_eda_consumidor.ipynb` con tabla de esquema por año y lista de columnas que cambian |

**Entregable:** bronze cargado completo y re-ejecutable; EDA comiteado.

---

## Fase 2: Fuentes complementarias y cobertura (Semana 2, 7 a 11-dic)

**Objetivo:** mayoristas, INE e indicadores en bronze; decisión documentada de la ventana de entrenamiento.
**Brechas:** G2

| Día | Tarea | Herramienta | Listo cuando |
|---|---|---|---|
| 1 | Encontrar el paquete de mayoristas (`package_search?q=mayorista`) y documentar granularidad: mercado, variedad, calidad, unidad de comercialización, volumen | CKAN | `docs/fuentes.md` con id de paquete y diccionario de columnas |
| 2 | Asset particionado de mayoristas a `bronze.odepa_mayorista` | Dagster | todas las particiones cargadas; filas por año registradas |
| 3 | Assets de INE ISUP (xlsx) y mindicador (dólar, UF, IPC) | requests, openpyxl | `bronze.ine_isup` y `bronze.indicadores` llegan al último dato publicado |
| 4 | Ponderadores IPC de alimentos del INE como seed; asignar productos ODEPA a subclases IPC | dbt seed | `ponderadores_ipc.csv` con % del peso de alimentos cubierto documentado |
| 5 | Mapa de cobertura año × región × tipo_punto (semanas con dato / 52) y detección de cortes metodológicos | BigQuery SQL, seaborn | `02_cobertura.ipynb` con heatmap; ventana de entrenamiento elegida y justificada |

**Entregable:** todas las fuentes en bronze; ADR `docs/adr/001-ventana-entrenamiento.md`.

---

## Fase 3: Cruce consumidor ↔ mayorista (Semana 3, 14 a 18-dic)

**Objetivo:** tabla de cruce confiable de frutas y hortalizas con factores de conversión a $/kg. Es la tarea con más riesgo de subestimación.
**Brechas:** G4 (prerequisito)

| Día | Tarea | Herramienta | Listo cuando |
|---|---|---|---|
| 1 | Listar productos de frutas y hortalizas en ambos lados con sus unidades | BigQuery SQL | tabla de candidatos con n productos por lado |
| 2 | Seed `cruce_productos.csv`: producto_consumidor, producto_mayorista, variedad, calidad, unidad_mayorista, factor_a_kg, fuente_factor, confianza | pandas, manual | ≥ 15 pares con factor y fuente |
| 3 | Completar el cruce y marcar confianza alta/media/baja | pandas, manual | ≥ 25 pares; ≥ 10 con confianza alta |
| 4 | Validar ratio retail/mayorista por kg (rango plausible 1–5x) y revisar outliers | pandas | ningún par con ratio < 1 o > 8 sin nota explicativa |
| 5 | Funciones de normalización de unidades del lado consumidor + tests | pytest | tests de conversión pasan; `docs/adr/002-cruce-productos.md` |

**Entregable:** seed de cruce validado y testeado.

---

## Fase 4: dbt silver (Semana 4, 21-dic a 1-ene, con fiestas)

**Objetivo:** capa limpia, tipada y testeada, integrada al lineage de Dagster.
**Brechas:** G2

| Día | Tarea | Herramienta | Listo cuando |
|---|---|---|---|
| 1 | `dbt init`, profile BigQuery, `sources.yml` de bronze; integración `dagster-dbt` | dbt, dagster-dbt | `dbt debug` ok; modelos dbt visibles en el lineage de Dagster |
| 2 | `stg_odepa_consumidor`: tipos, nombres normalizados, semana ISO, precio en unidad normalizada | dbt | test `unique` sobre (semana, region, tipo_punto, producto) pasa |
| 3 | `int_mayorista_semanal`: agregado semanal ponderado por volumen + join con el cruce | dbt | test `relationships` contra `cruce_productos` pasa |
| 4 | `dim_calendario`: semana ISO, feriados CL, Fiestas Patrias, Navidad | dbt + `holidays` | 2008–2027 sin semanas faltantes |
| 5 | Tests custom: huecos > 4 semanas, saltos > 3σ en log precio, `accepted_values` en tipo_punto | dbt tests | `dbt build` verde; listado de series que fallan guardado como tabla |

**Entregable:** silver completo con tests. Son 5 sesiones repartidas en dos semanas calendario.

---

## Fase 5: dbt gold e índice de canasta (Semana 5, 4 a 8-ene)

**Objetivo:** panel de modelamiento, índice de canasta, brecha entre canales y job semanal end-to-end.
**Brechas:** G2, G3

| Día | Tarea | Herramienta | Listo cuando |
|---|---|---|---|
| 1 | `fct_precio_semanal` con flag `es_elegible` según los criterios del universo | dbt | N series elegibles documentado en `docs/resultados.md` |
| 2 | `fct_indice_canasta`: precio relativo vs base 2023, contribuciones `w_i · rel`, índice = Σ contribuciones, nacional y RM | dbt | test: Σ contribuciones = índice (tol 1e-6); correlación con IPC alimentos reportada |
| 3 | `fct_brecha_canal`: ratio supermercado/feria por producto × región con p50 y p90 rodantes de 104 semanas | dbt, window functions | tabla con percentiles sin leakage (solo semanas pasadas) |
| 4 | Lista de ~20 KVIs (alto peso IPC + alta frecuencia de compra) | dbt seed, notebook | `kvi.csv` con justificación por producto |
| 5 | Job semanal Dagster: ingesta → `dbt build`, con freshness checks y schedule | Dagster | corrida completa desde cero en verde |

**Entregable:** pipeline de datos de punta a punta. Hito para mostrar a mitad de proyecto.

---

## Fase 6: Baselines y backtesting (Semana 6, 11 a 15-ene)

**Objetivo:** marco de evaluación reproducible y la vara que el modelo global debe superar.
**Brechas:** G1

| Día | Tarea | Herramienta | Listo cuando |
|---|---|---|---|
| 1 | Extraer el panel al formato Nixtla (`unique_id`, `ds`, `y`) | BigQuery, pandas | parquet guardado; shape, dtypes y nulls logueados |
| 2 | Función `backtest()` rolling-origin (12 orígenes, h = 8, step = 4) | statsforecast `cross_validation` | test que verifica que ningún dato de entrenamiento supera el cutoff |
| 3 | Baselines Naive, SeasonalNaive(52), AutoETS, AutoARIMA sobre el universo | statsforecast | tabla de MASE por modelo y horizonte |
| 4 | Métricas probabilísticas: pinball loss por cuantil, CRPS aproximado, cobertura 80/90 | utilsforecast | las métricas se calculan para los 4 modelos |
| 5 | MLflow tracking (sqlite) con params, métricas y artefactos por run | MLflow | `mlflow ui` muestra 4 runs comparables |

**Entregable:** `docs/resultados.md` con la tabla de baselines.

---

## Fase 7: Modelo global LightGBM (Semana 7, 18 a 22-ene)

**Objetivo:** modelo global con intervalos calibrados que supere al mejor baseline.
**Brechas:** G1

| Día | Tarea | Herramienta | Listo cuando |
|---|---|---|---|
| 1 | Features: lags 1/2/4/52, medias móviles, calendario, región/tipo_punto/grupo como categóricas, precio mayorista rezagado (solo frutas y hortalizas), dólar | mlforecast | feature set documentado; test de no leakage pasa |
| 2 | LightGBM global sobre log precio, con diferenciación | mlforecast, lightgbm | backtest completo corre y queda en MLflow |
| 3 | Intervalos conformales 80/90 (`PredictionIntervals`) | mlforecast | cobertura empírica dentro de ±3 pp del nominal |
| 4 | Tuning acotado (Optuna, 30 trials) | optuna | mejora de MASE vs default registrada |
| 5 | Comparación por segmento (grupo, horizonte) vs mejor baseline; criterio de champion | MLflow, notebook | tabla con % de series donde el global gana a SeasonalNaive |

**Entregable:** champion candidato con métricas trazables.

---

## Fase 8: Reconciliación, benchmark y drift (Semana 8, 25 a 29-ene)

**Objetivo:** índice reconciliado, modelo registrado y monitoreo de drift.
**Brechas:** G1, G5

| Día | Tarea | Herramienta | Listo cuando |
|---|---|---|---|
| 1 | Jerarquía de contribuciones canasta → grupo → producto y matriz S | hierarchicalforecast | test: suma de hojas = total (tol 1e-6) |
| 2 | Reconciliación BottomUp y MinT-shrink; comparar contra forecast directo del índice | hierarchicalforecast | MASE del índice con y sin reconciliación en la tabla |
| 3 | Benchmark TimesFM sobre ~200 series KVI (timebox de una sesión) | timesfm | fila en la tabla comparativa o nota con el motivo del descarte |
| 4 | Registrar champion con alias `champion`; escribir `gold.forecast` con p10/p50/p90 | MLflow Registry, BigQuery | tabla poblada para la última semana |
| 5 | Drift: PSI de features y MASE rodante vs backtest como asset checks de Dagster | Dagster asset checks | el check falla al inyectar drift sintético |

**Entregable:** forecast productivo en gold con monitoreo.

---

## Fase 9: Transmisión mayorista → retail (Semana 9, 1 a 5-feb)

**Objetivo:** rezago y asimetría de la transmisión en frutas y hortalizas.
**Brechas:** G4

| Día | Tarea | Herramienta | Listo cuando |
|---|---|---|---|
| 1 | Series semanales pareadas (RM; supermercado y feria) para los pares de confianza alta | pandas | ≥ 10 pares con ≥ 3 años continuos |
| 2 | Raíz unitaria ADF + KPSS y orden de integración | statsmodels | tabla I(0)/I(1) por serie |
| 3 | Cointegración Engle-Granger; Johansen como robustez | statsmodels `coint`, `VECM` | tabla de pares cointegrados (p < 0.05) |
| 4 | ECM asimétrico: Δretail ~ ECT⁺ + ECT⁻ + rezagos de Δmayorista⁺/⁻, errores HAC; test de Wald de simetría y vida media del ajuste | statsmodels OLS | tabla de rezago y asimetría por par ("rockets and feathers" sí/no) |
| 5 | NARDL con sumas parciales (implementación propia) en 3 pares + multiplicadores dinámicos; `gold.transmision` | statsmodels, matplotlib | `03_transmision.ipynb` con conclusiones y gráficos |

**Entregable:** resultados de transmisión, que también alimentan las alertas.

---

## Fase 10: Alertas con control de falsas alarmas (Semana 10, 8 a 12-feb)

**Objetivo:** top-20 semanal rankeado y con FDR controlado.
**Brechas:** G3

| Día | Tarea | Herramienta | Listo cuando |
|---|---|---|---|
| 1 | p-values conformales por serie (rank del residuo contra el set de calibración) | numpy | test: bajo H0 simulada los p-values son ~U(0,1) (KS p > 0.05) |
| 2 | Benjamini-Hochberg con q = 0.10 por semana | statsmodels `multipletests` | n.º de alertas por semana en backtest, antes y después de FDR |
| 3 | Dos alertas más: brecha super/feria > p90 rodante y desvío del equilibrio ECM | pandas, SQL | los 3 tipos en una tabla única con `tipo_alerta` |
| 4 | Severidad = desvío × peso IPC × flag KVI; top-20 en `gold.alertas_semana` | pandas, BigQuery | 20 filas rankeadas por semana |
| 5 | Evaluación retrospectiva sobre eventos identificados en el EDA (heladas, alzas estacionales) | notebook | ≥ 2 eventos detectados; tasa semanal de alertas reportada |

**Entregable:** `04_alertas_retro.ipynb` y tabla de alertas en gold.

---

## Fase 11: API y producción (Semana 11, 15 a 19-feb)

**Objetivo:** API pública y pipeline semanal automático.
**Brechas:** G5, G2

| Día | Tarea | Herramienta | Listo cuando |
|---|---|---|---|
| 1 | Endpoints `/health`, `/forecast?producto=&region=&canal=`, `/alertas?semana=`, `/canasta` | FastAPI, pydantic | tests con `TestClient` pasan |
| 2 | Lectura desde BigQuery con caché; 404 para producto inexistente | google-cloud-bigquery | p95 local < 500 ms con caché caliente |
| 3 | Dockerfile + deploy a Cloud Run (min-instances 0, SA de solo lectura) | Docker, gcloud | URL pública responde `/health` |
| 4 | Schedule semanal completo: ingesta → dbt → forecast → transmisión → alertas | Dagster | una corrida programada exitosa |
| 5 | CI con ruff + pytest + `dbt parse` | GitHub Actions | workflow en verde |

**Entregable:** sistema corriendo en la nube.

---

## Fase 12: Capa final y preparación de entrevista (Semana 12, 22 a 26-feb)

**Objetivo:** demo lista, README y narrativa.
**Brechas:** G3, G6

| Día | Tarea | Herramienta | Listo cuando |
|---|---|---|---|
| 1 | Dashboard: índice de canasta con banda, KVIs, brecha por canal, top-20 alertas | Looker Studio | 4 páginas publicadas con link |
| 2 | Resumen semanal con Gemini: input JSON (top-20 + índice), prompt restringido a citar solo números del input, validación posterior | Gemini API | test: todo número del resumen existe en el input |
| 3 | README: diagrama mermaid, tabla de resultados (MASE, cobertura, transmisión), limitaciones | Markdown | README publicado |
| 4 | Corrida en entorno limpio: clone → `make setup` → `make run` | make | pipeline corre sin intervención manual |
| 5 | Narrativa de entrevista, ensayo de demo, actualizar Notion (Estado) y CV | — | demo cronometrada en menos de 6 min |

**Entregable:** proyecto demo-ready.
---

## Orden de recorte si hay atraso

1. TimesFM (S8 día 3)
2. NARDL (S9 día 5); se queda el ECM asimétrico
3. Tuning con Optuna (S7 día 4)
4. Looker Studio (S12 día 1); el dashboard se reemplaza por gráficos en el README
5. CI (S11 día 5)

Lo que no se recorta: backtesting vs baselines, intervalos calibrados, FDR en alertas, API desplegada.

---

## Comandos clave

```bash
# Setup
uv sync
gcloud auth application-default login
cd dbt/pic_dbt && dbt deps && dbt seed

# Orquestación
uv run dagster dev -m pic.orchestration.definitions
uv run dagster job execute -m pic.orchestration.definitions -j weekly_pipeline

# Transformación
cd dbt/pic_dbt && dbt build --select +fct_indice_canasta

# Tests y lint
uv run pytest -q
uv run ruff check src tests

# Experimentos
uv run mlflow ui --backend-store-uri sqlite:///mlflow.db

# API
uv run uvicorn pic.api.main:app --reload
gcloud run deploy pic-api --source . --region southamerica-west1 --min-instances 0
```

---

## Registro de riesgos

| Riesgo | Probabilidad | Mitigación |
|---|---|---|
| Cruce consumidor ↔ mayorista más lento de lo previsto | Alta | Semana completa (S3); arrancar con 10 pares de confianza alta y ampliar después |
| Cambios de esquema o metodología de ODEPA entre años | Alta | Tabla de esquema por año (S1) y mapa de cobertura (S2) antes de modelar |
| Dagster nunca usado | Media | Hello-world el día 2 de S1 antes de construir assets reales |
| dagster-dbt o hierarchicalforecast nunca usados | Media | Primera sesión de cada semana dedicada a un ejemplo mínimo |
| Pocos pares cointegrados | Media | Se reporta como hallazgo; transmisión en diferencias (VAR) como alternativa |
| Volumen de alertas sigue alto tras FDR | Media | Bajar q a 0.05 o subir el umbral de severidad; el top-20 acota la salida igual |
| Costo GCP | Baja | Alerta de presupuesto, Cloud Run con min-instances 0, consultas sobre particiones |
| Semanas de fiestas (S4–S5) | Alta | Buffer en S4; orden de recorte definido |
| TimesFM pesado en CPU | Media | Timebox de una sesión, subset de 200 series |

---

## Guion de demo para la entrevista (~5 min)

1. **Fuente y pipeline** — Lineage de Dagster desde CKAN de ODEPA hasta gold; mostrar asset checks y el mapa de cobertura que justificó la ventana de entrenamiento.
2. **Forecast** — `GET /forecast?producto=tomate&region=RM&canal=supermercado` en la URL de Cloud Run; luego la tabla de backtesting: champion vs SeasonalNaive en MASE y cobertura de intervalos.
3. **Alertas y transmisión** — top-20 de la semana en el dashboard, una alerta concreta explicada con su p-value ajustado y el resultado de asimetría mayorista → retail del mismo producto; cerrar con el resumen de Gemini y la validación de números.

---

## Extensión opcional: conexión con Merma Retail

Exportar el índice mayorista semanal de frutas y hortalizas como señal de costo para el proyecto Merma Retail. Así los dos proyectos se conectan en vez de solaparse.
