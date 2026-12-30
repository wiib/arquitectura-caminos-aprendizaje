# Medianas por flujo del costo por 1 000 palabras y por artefacto (comparación principal, 2026-12-04)

- **Pregunta:** completar las celdas «—» de la tabla `tab:t13` (T-13, tabla 6.5 del manuscrito): la mediana de cada
  flujo para el costo por 1 000 palabras y el costo por artefacto, que el informe de la ejecución
  ([`ab_2026-10-22/REPORT.md`](../ab_2026-10-22/REPORT.md), «Medianas absolutas») no registró.
- **Entrada (solo lectura):** los 34 pares de
  [`ab_2026-10-22_paired_selection.json`](../ab_2026-10-22_paired_selection.json)
  (SHA-256 `3d7f18e694c02c574f2a6f1d90c45522a1d6d208ae02036b6a22f26faff9fbef`) y sus `results.json` en
  `ab_2026-10-22/`, `ab_2026-10-22_retry_1/` y `ab_2026-10-22_retry_2/`. No se modificó ningún archivo existente.
- **Método:** [`medianas_por_flujo.py`](medianas_por_flujo.py) replica la extracción de `_normalized()` de
  `prototypes/reference_implementation/scripts/analyze_paired_evaluation.py` (el bloque `comparison` de cada
  `results.json` tiene prioridad sobre el valor reconstruido, como en el script) sin importarlo, porque el módulo
  exige FastAPI. Ejecutado con Python 3.12.7:
  `python -I medianas_por_flujo.py <raíz del repositorio> > salida.txt`.
- **Definición:** la mediana por flujo de T-13 es la mediana de los 34 caminos de cada flujo, la misma que el
  `REPORT.md` usa para tokens, latencia y costo. La salida también muestra la mediana de las medianas por objetivo,
  que no se usa en la tabla.

## Comprobación

El script reproduce las cifras ya publicadas: medianas por flujo de tokens (47 491 y 23 980), latencia de pared
(111 590 y 51 933 ms) y costo por camino (USD 0,009976 y 0,0052895), y las diferencias por objetivo de
`ab_2026-10-22_paired_analysis_corrected.json` (−0,0058265 ≈ −0,005827 y +0,000224).

## Resultado

| Métrica (milésimas de USD) | Esqueleto-primero | One-shot |
| :--- | ---: | ---: |
| Costo por 1 000 palabras | 4,447 | 10,517 |
| Costo por artefacto | 0,894 | 0,6625 (0,663 en la tabla) |

La salida completa está en [`salida.txt`](salida.txt). Son medianas descriptivas; la inferencia sigue siendo la
diferencia por objetivo con su IC 95 % del análisis corregido.
