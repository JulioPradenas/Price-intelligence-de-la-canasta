# ADR 003: Champion del forecasting

Estado: aceptada (1-dic-2026). Código: `scripts/compare_segments.py`, `scripts/run_global.py --params`. Resultados: `docs/resultados.md`.

## Contexto

La Fase 7 deja un modelo global LightGBM y cuatro baselines evaluados sobre los mismos 11 orígenes con intervalos conformales calibrados. La mejora global sobre AutoARIMA es chica (2,6 % en MASE), así que hace falta un criterio explícito para nombrar champion.

## Decisión

El champion es el LightGBM global con los parámetros de `best_params.json`, bajo estos criterios, evaluados en el backtest final y no en las ventanas de tuning:

1. **MASE global y CRPS** menores que todos los baselines: 1,646 y 125,58 contra 1,690 y 129,05 de AutoARIMA. Cumple.
2. **Gana a SeasonalNaive en al menos 90 % de las series** (criterio del plan): 94,5 %. Cumple.
3. **Cobertura de intervalos** dentro de ±3 pp de 80 y 90 %: 79,7 % y 89,7 %. Cumple.
4. **No peor que AutoARIMA en horizontes largos**, donde se usa para decidir: gana en h = 2 a 8, con ventaja creciente. Cumple.

No se enruta por segmento (AutoARIMA en pan, carne bovina y abarrotes): la ganancia de hacerlo sería menor a 0,01 de MASE en esos grupos y duplicaría el mantenimiento y la reconciliación de la Fase 8.

## Consecuencias

- **Límite declarado:** el global no supera a AutoARIMA serie a serie (50,9 % de victorias). Gana en promedio por frutas, lácteos y horizontes largos; en pan, carne bovina y abarrotes queda igual o ligeramente peor.
- **El tuning no se justifica por sí solo:** 0,9 % en ventanas de tuning, 0,1 % en el backtest final. Se conservan los parámetros tuneados por haber sido elegidos sin ver los orígenes de evaluación, no por una mejora demostrada.
- **Revisar** si la Fase 8 (reconciliación) o nuevas covariables cambian el balance por grupo.
