# Muestra regenerada de caminos con contenido completo (2026-10-26)

- **Estado:** completa con un fallo: **23/24 caminos** (12 `skeleton_first`, 11 `one_shot`).
- **Propósito:** fuente del conjunto de calibración del juez (`R4`, `MODEL_SELECTION_PROTOCOL.md` §6.4) y de la
  muestra de expertos de `OE4` (decisión `J-D2` de
  `PLAN-model-selection-judge.md`).
  No es una corrida del A/B ni del estudio confirmatorio.
- **Commit:** `398deee` (`feature/regenerated-sample`), modelo `deepseek-flash`, temperatura `0.2`,
  `LLM_MAX_TOKENS` sin fijar; prompts `skeleton-v1`, `node-v2` y `bundle-v1`. El árbol figura como modificado
  solo por archivos sin seguimiento ajenos al código.
- **Comando:** `scripts/run_ab_evaluation.py --execute --repetitions 1 --seed 20261020`, con el conjunto dorado
  `golden_set_2026-10-21.json`: 12 objetivos × 1 repetición × 2 brazos, 6 pares con cada orden de brazos, todos
  con caché fría esperada.

## 1. Ejecución

| Pares programados | Pares completos | Fallos | Tiempo total |
| ---: | ---: | ---: | ---: |
| 12 | 11 | 1 | 49,7 min |

- **Fallo:** `math-systems-algebraic-10mo`, brazo `one_shot`. Los tres intentos del bucle de validación
  propusieron valores de `feedback_category` fuera del enumerado (`CONCEPT_REINFORCEMENT`, `GUIDED_INQUIRY`,
  `TRANSFER_PROMPT`), y la jerarquía terminó en `AllTiersFailedError`. Es un fallo de validez del modelo, no
  de transporte. El brazo `skeleton_first` de ese par se completó y se conserva.
- **Sin reintentos:** no se repitió ningún par.
- **Llamadas cortadas:** 0.

## 2. Costo

- **Costo registrado:** **$0.231** (DeepSeek). Los 11 pares completos suman **$0.2068** y 981.857 tokens; el par
  fallido registra **$0.0245** de su brazo `skeleton_first`.
- Los tres intentos rechazados del `one_shot` fallido no quedaron medidos, así que el costo real es algo mayor.
- La estimación previa era $0.18.

## 3. Contenido e integridad

- Cada par guarda `results.json`, `rag_context.json` y los `bundle_*.json` de los brazos completados. Los 35
  archivos de contenido coinciden con su SHA-256 en `results["artifacts_files"]`.
- `scripts/build_judge_items.py` construye 110 ítems de nodo y 23 de camino a partir de esta carpeta. Su
  control de fuga, que impide que el modelo o el brazo aparezcan en el texto del juez, no detecta nada.
- El `bundle_id` de los `bundle_one_shot.json` es el que propuso el modelo, porque el arnés llama al generador
  directamente. La ruta de la API lo reemplaza por un UUID del servidor. El renderizado del juez no muestra
  identificadores.
