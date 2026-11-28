# Fuentes de datos

Todas son públicas y gratuitas. Los datos crudos se descargan a `data/raw/` (gitignored) y se cargan como texto a `bronze` en DuckDB.
Perfilado al 28-nov-2026.

## ODEPA: precios al consumidor

| Campo | Valor |
|---|---|
| Portal | `https://datos.odepa.gob.cl` (CKAN) |
| Paquete | `precios-consumidor` |
| Recursos | 19 CSV, uno por año (2008 a 2026) |
| Granularidad | semana (lunes a viernes) × región × sector × tipo de punto × producto × unidad |
| Tabla bronze | `bronze.odepa_consumidor` (4.177.721 filas) |

| Columna | Descripción |
|---|---|
| `Anio`, `Mes`, `Semana` | Año, mes y número de semana del archivo. `Anio` coincide con el archivo, no con `Fecha inicio` (22.774 filas empiezan el año anterior) |
| `Fecha inicio`, `Fecha termino` | Lunes y viernes de la semana de monitoreo |
| `ID region`, `Region` | Región (9 desde 2018) |
| `Sector` | Comuna o zona del punto de monitoreo (4 en 2008, 41 a 46 desde 2018) |
| `Tipo de punto monitoreo` | Feria libre, Supermercado, Carnicería, Panadería, Mercado Mayorista, Mercado Minorista, Supermercado en Línea |
| `Grupo`, `Producto` | 7 grupos y 647 productos. En frutas y hortalizas el producto trae `Producto\|Variedad\|Calidad` |
| `Unidad` | 21 unidades (`$/kilo` cubre el 71 % de las filas) |
| `Precio minimo`, `Precio maximo`, `Precio promedio` | Pesos chilenos, coma decimal. Mínimo y máximo vacíos en 2008 a 2012 |

Detalle en `notebooks/01_eda_consumidor.ipynb`.

## ODEPA: precios mayoristas de frutas y hortalizas

| Campo | Valor |
|---|---|
| Portal | `https://datos.odepa.gob.cl` (CKAN) |
| Paquete | `precios-mayoristas-de-frutas-y-hortalizas` (id `33f10516-acbe-4446-b633-68244b9b6b26`) |
| Recursos | 33 CSV, uno por año (1994 a 2026) |
| Cargados | 2008 a 2026, el mismo rango que el consumidor; los años anteriores no se pueden cruzar |
| Granularidad | **día hábil** × mercado × producto × variedad × calidad × unidad de comercialización × origen |
| Tabla bronze | `bronze.odepa_mayorista` (2.906.249 filas) |
| Otro paquete | `precios-mayoristas-de-flores-y-follajes`: fuera de alcance |

| Columna | Descripción |
|---|---|
| `Fecha` | Día de la transacción (ISO). Hasta 301 días por año; 229 en 2026 |
| `ID region`, `Region` | Región del mercado: 1 hasta 2012, 3 en 2013, 9 desde 2014 |
| `Mercado` | 13 mercados distintos (12 por año desde 2014; Vega Poniente de Santiago solo hasta 2011) |
| `Subsector` | `Frutas` o `Hortalizas y tubérculos` |
| `Producto` | 75 a 82 productos por año desde 2014 (ej. `Acelga`) |
| `Variedad / Tipo` | Variedad (`Sin especificar` cuando no aplica); 222 a 293 por año |
| `Calidad` | 92 valores distintos (`Primera`, `Segunda`, `Extra`, `1a (cosecha)`, `Calibre 80`, ...) |
| `Unidad de comercializacion` | 227 valores distintos (`$/caja 20 kilos`, `$/docena de atados`, `$/bins (400 kilos)`, ...). Varias no son $/kg |
| `Origen` | Zona de procedencia (`Provincia de Quillota`, `Zona central`, ...) |
| `Volumen` | Cantidad transada del día, en la unidad de comercialización (interpretación por confirmar contra el diccionario de ODEPA) |
| `Precio minimo`, `Precio maximo`, `Precio promedio` | Pesos por unidad de comercialización, coma decimal |

Implicancias para el cruce (Fase 3): la clave de producto tiene tres niveles (producto, variedad, calidad), el precio viene por unidad de comercialización
no homogénea y la frecuencia es diaria, así que hay que agregar a semana (lunes a viernes) y convertir a $/kg antes de comparar con el consumidor.

## INE: Índice de Ventas de Supermercados (ISUP)

El ISUP mide **ventas** de supermercados (no precios), base promedio 2018 = 100, a precios corrientes y constantes.

| Campo | Valor |
|---|---|
| Página | `https://regiones.ine.cl/maule/estadisticas-regionales/economia/comercio-servicios-y-turismo/ventas-de-supermercados` |
| Archivo | `tabulado-índice-de-ventas-de-supermercados-(isup)-<mes>-<año>.xlsx`; el asset busca el enlace en la página en cada corrida |
| Último dato | septiembre 2026 (cifras provisionales o rectificadas, columna `estado`) |
| `bronze.ine_isup` | Serie mensual enero 2018 a septiembre 2026 (103 filas) **solo de la región del tabulado (Maule)** |
| `bronze.ine_isup_regiones` | Índice del último mes para las 16 regiones, a precios corrientes y constantes |

Limitación: no encontré el tabulado nacional (el sitio nacional del INE arma los enlaces con JavaScript). Cada dirección regional publica su propio libro con la serie de su región,
y la hoja de regiones trae solo el último mes. Para usar el ISUP como regresor exógeno de otra región habría que sumar el libro de esa región (el patrón de la URL cambia por región).
Las cifras de enero 2018 a octubre 2023 son referenciales según el propio INE.

## INE: ponderadores del IPC de alimentos (seed de dbt)

| Campo | Valor |
|---|---|
| Fuente | Manual Metodológico IPC base anual 2023=100, Anexo 2 (canasta completa con ponderaciones), PDF del INE |
| Seeds | `dbt/pic_dbt/seeds/ponderadores_ipc.csv` (81 productos IPC de la división 1) y `mapa_odepa_ipc.csv` (161 productos base de ODEPA) |
| Generación | `uv run --with pypdf python scripts/build_ipc_seeds.py` (valida que cada nivel sume al superior) |
| Carga | `make dbt-seed` (esquema `silver`); `make dbt-test` corre unicidad, no nulos y la integridad referencial del mapa |

La división 1 (alimentos y bebidas no alcohólicas) pesa 22,15348 % del IPC total; `ponderacion_pct_alimentos` reexpresa cada producto como % de esa división.

**Cobertura del mapa ODEPA a IPC**

| Medida | Valor |
|---|---|
| Productos IPC con al menos un producto ODEPA | 36 de 81 |
| Peso cubierto, % del IPC total | 13,02 |
| **Peso cubierto, % de la división 1** | **58,8** |
| Peso cubierto, % del grupo 1.1 Alimentos (sin bebidas) | 65,4 |
| Productos ODEPA sin equivalente IPC | 14 de 161 (0,68 % de las filas): Cordero, Quinoa y las 12 variantes de Aceituna |

Lo que ODEPA no mide y por eso queda fuera del 41 % restante: comidas preparadas y platos listos, snacks, repostería, cecinas, lácteos procesados no listados, bebidas, confites y helados, entre otros.

Reglas del mapa: carnes, pan, lácteos y abarrotes se asignan por nombre al producto IPC equivalente. Las frutas y hortalizas con producto propio en el IPC (palta, plátano, limón, naranja,
manzana, pera, tomate, lechuga, cebolla, zapallo, zanahoria, pimiento, zapallo italiano, papa) van a ese producto; el resto va a "Frutas de estación" o "Verduras de estación".
Melón, sandía y pepino dulce, que ODEPA clasifica como hortalizas, se asignan a "Frutas de estación". Miel se asimila a endulzantes.

## Indicadores (mindicador.cl)

| Campo | Valor |
|---|---|
| API | `https://mindicador.cl/api/{indicador}/{año}`, sin clave |
| Indicadores | `dolar` (dólar observado, $), `uf` ($), `ipc` (variación mensual, %) |
| Tabla bronze | `bronze.indicadores` con columnas `codigo`, `fecha`, `valor` (texto) |
| Cobertura cargada | 2008 a 2026 |

Último dato por indicador al 28-nov-2026:

| Indicador | Último dato | Nota |
|---|---|---|
| `dolar` | 2026-11-30 | La API trae una fecha posterior a hoy (valor proyectado) |
| `uf` | 2026-12-09 | La UF se publica por adelantado |
| `ipc` | **2025-12-01** | **mindicador no tiene el IPC de 2026** (la serie de 2026 viene vacía). No se cumple "último dato publicado" para IPC |

Para el IPC 2026 hay que usar otra fuente (INE o Banco Central) si algún modelo lo necesita; hasta entonces cualquier deflactación debe terminar en diciembre de 2025.
