# Selección de herramienta/modelo para generación de video — resumen de diseño (act. 2026-10-21)

Archivos: `Banco_Prompts_Video.xlsx` (guiones, prompts, guía de Flow, API Veo/Omni, ediciones), `Plantilla_Evaluacion_Video.xlsx` (registro, rúbricas, ICC, matriz de decisión) y `recoleccion_video/` (scripts de recolección por API + diagramas).

## Estado vigente (21-oct-2026)
- **Omni por API:** 3 videos de 30 s, uno por tema (R03 = VID01 triángulos, R04 = VID03 inecuaciones, R08 = VID02 funciones). Configuración: `herramientas_activas = ["Omni"]` y tope duro de **US$20**. La base es US$9,60 y quedan US$10,40 de margen.
- **Flow (manual):** 3 videos (R05 = VID01, R02 = VID02, R06 = VID03) con **Gemini Omni Flash 1.1 dentro de Flow**. Al usar el mismo modelo que la API, la comparación aísla el flujo manual frente al automatizado. Cada clip de 8 s a 720p cuesta 12 créditos y cada edición, 40.
  - La hoja «Flow — Manual» del banco ya es una guía detallada: mapa de la interfaz, configuración fija (Video, Omni Flash 1.1, 16:9, x1, 8 s, 720p, Agent apagado), personaje «Octavio» en Characters con su comportamiento, voz personalizada «Narrador» (@Voice; solo en el modo Ingredients), fondo con @ING02, diagramas con @, modo Frames en VID01-E3, Scenes, descarga y registro.
- **Veo 3.1:** desactivado. Google lo retira de la Gemini API **desde el 22-oct-2026** y recomienda migrar a `gemini-omni-1.1-flash`. Veo Lite no admite imágenes de referencia (`400 INVALID_ARGUMENT`), así que si se usara sería solo con texto.
- **Limitaciones:** con n = 3 por herramienta, la DE y el IC95% son solo orientativos. Con 2 candidatos, la normalización min-max lleva cada criterio a 0 o 1.

## Mejoras de calidad (Omni)
- **Diagramas exactos por escena** (`generar_diagramas.py`, 11 + primer fotograma de VID01-E3), enviados como `<IMAGE_REF_2>`. Se agregaron porque, con solo texto, Omni generó un triángulo no rectángulo.
- **VID01-E3 v2:** sin personaje, movimiento simplificado (las cuadrículas solo aparecen) y primer y último fotograma exactos, sin task. Motivo: los cuadrados que crecían y se deslizaban deformaban el triángulo.
- **VID01-E4 v2:** prompt y diagrama coinciden en poner cada letra una sola vez, en su cuadrado. Motivo: el modelo duplicó «a» y «b».
- **Ediciones de Omni sin `task`:** la API rechaza `task="edit"` junto con `previous_interaction_id` («Only user input is allowed when video task is set», 400, sin costo). También se omite `duration` en las ediciones.

## Diseño (sin cambios)
- 3 temas (M.4.2.15, M.4.1.50, M.4.1.21). Cada video tiene 4 escenas de 8 s, montadas como 8+8+8+6 s. El video_prompt sigue las reglas del banco de imágenes más las reglas de video 7–12.
- Personaje-guía: **«Octavio», un pulpo morado de ocho tentáculos** (ING01). La consistencia se evalúa en SEM-05.
- Matriz de decisión: Qsem 0,35 · Qsin 0,20 · Costo 0,15 · Tiempo 0,15 · Automatización 0,15. Además se aplica un criterio excluyente: el modelo de producción tiene que poder integrarse al backend, y Flow no puede.

## Recolección por API (`recolectar.py`)
- Comandos: verificar, generar, estado, regenerar, editar, montar, exportar. Tiene modo `--simular`.
- Registro JSONL inmutable. Por llamada registra latencia, descarga, timestamps y request_id; en Omni también el uso de tokens (`uso`), que por ahora no se exporta al Excel.
- Verificado contra google-genai 2.31/2.32: Veo rechaza `seed`; Omni acepta `response_format.duration` ("8s").
