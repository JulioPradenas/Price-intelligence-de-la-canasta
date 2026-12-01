# ADR 001: Ventana de entrenamiento

Estado: aceptada (28-nov-2026). Origen: `notebooks/02_cobertura.ipynb`.

## Contexto

Los precios al consumidor de ODEPA cubren 2008 a 2026, pero la composición del panel cambia: de 1 región y 4 sectores en 2008 a 9 regiones, 41 a 46 sectores y 7 tipos de punto desde 2018.
Hay que decidir desde cuándo entrenar y evaluar los modelos de forecasting de la Fase 6 en adelante.

## Hallazgos

- Series activas por semana (producto × unidad × región × tipo de punto): saltos en 2008-08-11 (x1,35), 2012-02-06 (x1,62), **2013-07-15 (x2,71)** y **2014-07-21 (x1,67)**. Desde 2014-07-21 el panel es estable.
- Las 1.576 series que cumplen el criterio de universo (al menos 156 semanas observadas y 90 % de las semanas de los últimos 3 años) son las mismas para cualquier inicio entre 2008 y 2019.
- Con inicio en 2008, 1.037 series tienen 10 años o más de historia; con inicio en 2014-07-21, 998. Con inicio en 2018 ninguna.
- Con inicio en 2014-07-21 la mediana de historia es 548 semanas (mínimo 164, máximo 644).

## Decisión

Entrenar y evaluar con datos desde la **semana del 2014-07-21** hasta la última semana publicada. Las semanas anteriores se conservan en bronze para exploración, no para entrenar.

## Consecuencias

- El universo es de **1.614 series**: Supermercado 758, Feria libre 348, Carnicería 287, Supermercado en Línea 80, Mercado Minorista 66, Panadería 43, Mercado Mayorista 32.
- Corrección (29-nov-2026): el análisis original arrojó 1.576 series porque ODEPA escribió con espacios alrededor de `|` los nombres de producto de fines de 2022 y 2023 (`Tomate | Larga vida | Primera`) y cada serie de frutas y hortalizas quedaba partida en dos. Staging ahora normaliza el nombre. La decisión de la ventana no cambia; las cifras de `notebooks/02_cobertura.ipynb` (1.576) corresponden a antes de la corrección.
- Se pierde historia de la Metropolitana de 2008 a 2014 que habría dado 39 series más con 10 años. No se considera relevante frente al riesgo de mezclar dos paneles distintos.
- Si el INE o ODEPA cambian la metodología otra vez, se vuelve a correr el notebook y se actualiza esta decisión.
- El universo se vuelve a calcular en silver con el mismo criterio; esta decisión no lo fija, solo fija la ventana.
