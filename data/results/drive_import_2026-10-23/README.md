# Importación de la carpeta compartida de Google Drive (2026-10-23)

- **Origen:** carpeta compartida de Google Drive del equipo, descargada el 2026-10-24 (UTC) como
  `drive-download-20261024T011045Z-1-001.zip`. Drive sigue siendo la fuente; esta copia permite citar
  los datos desde el repositorio (plan de evidencia,
  `E-10`, `E-16`, decisión `D-08`).
- **Contenido:** 86 archivos no multimedia (hojas de cálculo, registros JSONL, CSV, bancos de prompts y
  el protocolo v0). Las 176 imágenes y videos (≈ 94 MB) **quedan solo en Drive**.
- **Integridad:** [`MANIFEST.csv`](MANIFEST.csv) lista los 262 archivos de la descarga con su ruta en Drive,
  su ruta en el repositorio (vacía si queda solo en Drive), tamaño y SHA-256. Los nombres se convirtieron a
  ASCII (sin tildes ni espacios); el contenido no se modificó.
- **Regla:** evidencia de solo lectura. Las correcciones se hacen en un análisis nuevo, no editando estos
  archivos.

## Estructura

| Carpeta | Qué contiene | Periodo |
| :--- | :--- | :--- |
| [`evaluacion_modelos_nube/Texto/`](evaluacion_modelos_nube/Texto/) | Comparativa de 7 modelos de texto: 30 artefactos de Matemáticas por modelo, generados con los prompts por categoría del protocolo v0; registro JSONL por corrida y libro de evaluación por modelo. | 2026-09-20 a 2026-10-07 |
| [`evaluacion_modelos_nube/Imagen/`](evaluacion_modelos_nube/Imagen/) | Generación de imágenes ilustrativas con 4–5 modelos (≈ 25 imágenes cada uno), bancos de prompts v1–v4 y resultados. | 2026-09-24 a 2026-09-30 |
| [`evaluacion_modelos_nube/Video/`](evaluacion_modelos_nube/Video/) | Evaluación de generación de video (Gemini Omni por API y Flow manual), banco de prompts y libro de evaluación. **En curso** al importar. | 2026-10-21 a 2026-10-22 |
| [`analisis_viabilidad/`](analisis_viabilidad/) | Cribado de SLM en el dispositivo (Qwen3 0.6B/1.7B, SmolLM3-3B, Phi-4-mini-reasoning, Gemma 4 E2B/E4B) con dos versiones de prompt, libro de análisis con umbrales y el protocolo v0 (`.docx`). | 2026-09-12 a 2026-10-15 |

## Archivos canónicos

Drive conserva versiones de trabajo junto a las finales. Para citar, usar estas:

| Estudio | Archivo canónico | Variantes que no se citan |
| :--- | :--- | :--- |
| Texto, por modelo | `Plantilla_Evaluacion_<modelo>.xlsx` (sin sufijo) | `*_v1.xlsx`, `*_prueba.xlsx`, `Plantilla_Evaluacion_Modelo_Texto*.xlsx` (plantillas) |
| Texto, registros | El JSONL de 30 artefactos de cada modelo | JSONL de 1–3 líneas (pruebas). Claude Haiku 4.5 y Claude Sonnet 5 tienen **dos** corridas completas; no está registrado cuál alimenta el libro. |
| Viabilidad | `analisis_viabilidad/Prompt-v2/Analisis_de_viabilidad_-_Actualizado.xlsx` | `Analisis_de_viabilidad.xlsx`, `Prompt-v1/Analisis_de_viabilidad.xlsx`, `*-D1-Antiguo.csv` |
| Video | `Video/Plantilla_Evaluacion_Video_completada.xlsx` y `Seleccion_Modelos_Video_Resumen.md` | `Plantilla_Evaluacion_Video_Antiguo.xlsx` |
| Protocolo v0 | `analisis_viabilidad/Seleccion_Evaluacion_Modelos_IA_Contenido_Educativo.docx` | La versión «Actualizado para imagenes» extiende el capítulo de imágenes. |

## Defectos conocidos (verificados el 2026-10-23)

1. **Qsem e ICC del estudio de texto no son válidos.** Solo `EVAL_1` puntuó la rúbrica semántica (15 de
   30 artefactos por modelo). Las celdas de `EVAL_2` están vacías y las fórmulas las cuentan como 0, por lo
   que todos los modelos muestran Qsem ≈ 2,35–2,47 e ICC ≈ 0. Recalculado solo con `EVAL_1`, los promedios
   van de 4,70 a 4,95: efecto techo, sin discriminación entre modelos.
2. **`EVAL_1` es un integrante del equipo**, no un experto externo. Las puntuaciones semánticas son
   autoevaluación del equipo.
3. **Falta el registro completo de GPT6 Luna.** Solo hay una prueba de 3 artefactos; el libro tiene las 30
   filas, pero sin el JSONL no se pueden reevaluar sus respuestas.
4. **Costo de `A001` en DeepSeek.** La fila conserva el costo de la fila de ejemplo ($0,0001652); con sus
   tokens corresponde ≈ $0,000273.
5. **Etiquetas de dispositivo inconsistentes en la viabilidad.** La hoja `Dispositivos` define D1–D3 como
   emuladores y D4–D5 como teléfonos reales, pero un CSV «D1» declara `modalidad=real` con 7 947 MB y el CSV
   «D5» declara Unisoc T606 con 7 656 MB, mientras la hoja dice HONOR X7b de 6 GB. El Galaxy J4+ (D4) no
   tiene datos.
6. **La RAM pico de la viabilidad no es comparable** con la de `data/results/edge_feedback_prototype/`:
   ronda 2,2–2,6 GB incluso para Qwen3-0.6B, así que no mide la memoria propia del proceso del modelo.
   Además, en emulador el rendimiento refleja la CPU del anfitrión.
7. **Filas duplicadas** `IMG001`–`IMG003` en `Resultados_Imagenes_Google_Pro.xlsx` (dos corridas).
8. **El video está incompleto:** hay 15 clips de Flow en Drive, pero el libro registra 0 videos de Flow; Qsem
   y la matriz de decisión siguen pendientes.

## Relación con el repositorio

- El estudio de texto es la etapa de cribado del embudo del protocolo v0 (artefacto aislado, prompts v0,
  fragmentos curriculares parafraseados). No evalúa el pipeline actual (esqueleto-primero, `skeleton-v1` /
  `node-v2`).
- El cribado de viabilidad precede a las corridas en teléfonos reales de
  `edge_feedback_prototype/`.
- La generación de imágenes y video no forma parte de la arquitectura vigente (ADR-011; RF-24 es una guía de
  producción manual).
