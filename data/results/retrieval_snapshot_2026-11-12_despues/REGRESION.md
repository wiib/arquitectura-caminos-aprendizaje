# Regresión de la recuperación tras la ampliación a 30 destrezas (`D-25`)

- **Antes:** `../retrieval_snapshot_2026-11-12_antes/` (13 fichas, commit `57e3696`).
- **Después:** esta carpeta (30 fichas, commit `3dd0b20` más las pruebas de la fase 2 sin confirmar; las semillas
  no cambian después de `e52f921`).
- **Criterio** (`PLAN-curriculum-expansion.md`, enmendado el 2026-11-12): en los 12 objetivos dorados, el código
  esperado queda primero por puntuación y dentro de los 3 fragmentos de la ruta. **Se cumple en 12 de 12**; además
  queda primero en el orden real de la ruta en 12 de 12.
- **Margen mínimo** sobre el mejor código no esperado: 0,0328 → 0,0314 (`math-algebraic-language-8no`, sin cambios
  en su top-3).

## Cambios en el top-3

Solo cambian el segundo o el tercer fragmento de 5 objetivos. El primero no cambia en ninguno.

| Objetivo | Antes | Después | Por qué |
| :--- | :--- | :--- | :--- |
| `math-linear-equations-q-9no` | 3.º `M.4.1.10` (8.º, 0,483) | 3.º `M.4.1.39` (9.º, 0,203) | Preferencia de grado: `M.4.1.39` es de 9.º y supera el umbral relativo (0,3 × 0,525 = 0,158), así que va antes que `M.4.1.10`, de 8.º, aunque puntúe menos. Comparte con el objetivo «primer grado con una incógnita». |
| `math-inequalities-q-9no` | 3.º `M.4.1.10` (8.º, 0,438) | 3.º `M.4.1.39` (9.º, 0,223) | La misma causa. Aquí el fragmento es pertinente: `M.4.1.39` reconoce el intervalo como solución de una inecuación. |
| `math-systems-algebraic-10mo` | 3.º `M.4.1.20` (9.º, 0,198) | 3.º `M.4.1.59` (10.º, 0,231) | Preferencia de grado y criterio compartido: `M.4.1.59` lleva el texto de CE.M.4.3, el mismo de `M.4.1.55` y `M.4.1.56` («sistemas de ecuaciones lineales con dos incógnitas y ecuaciones de segundo grado»). |
| `math-systems-modeling-10mo` | 3.º `M.4.1.20` (9.º, 0,260) | 3.º `M.4.1.59` (10.º, 0,234) | La misma causa. |
| `science-climate-10mo` | solo `CN.4.4.10` | 2.º `CN.4.5.5` (0,214) | `CN.4.5.5` (impactos de las actividades humanas en los hábitats) comparte «actividad humana» e «impacto» con el objetivo y supera el umbral (0,3 × 0,598 = 0,179). Es pertinente para el cambio climático. |

Los 5 códigos nuevos quedan fuera de `allowed_codes` del conjunto dorado congelado, que se definió con las 13
fichas; por eso «todos dentro de `allowed_codes`» baja de 12 a 7. Ningún ejecutor exige `allowed_codes` durante una
corrida (`run_ab_evaluation.py` solo comprueba que `expected_codes` esté contenido en `allowed_codes`), y el conjunto
dorado no se edita.

## Consecuencia

Las corridas congeladas (A/B, selección de modelos, réplica con `gpt-6-luna`) se hicieron con el corpus de 13 fichas
y no cambian. Si se repitiera una de ellas con el corpus de 30, esos 5 objetivos recibirían un fragmento curricular
distinto en segundo o tercer lugar; el fragmento principal sería el mismo. Para reproducirlas exactamente hay que usar
las semillas de `57e3696`.
