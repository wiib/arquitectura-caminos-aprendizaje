# ADR-012: Registro y Versionado de Prompts y Parámetros Efectivos

* **Estado:** Aceptado (fases 1 y 2 implementadas; verificación de OpenAI pendiente de `R5`)
* **Fecha:** 2026-10-25
* **Interesados:** Arquitecto de Software, Evaluador Pedagógico, FinOps, Tutor de la tesis
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-004](ADR-004-structured-llm-contracts-and-rag.md), [ADR-010](ADR-010-model-catalog-and-provider-adapters.md)
* **Detalle:** FINDINGS-prompt-engineering.md,
  PLAN-prompt-registry.md

---

## Contexto

Los prompts del sistema viven en constantes de Python (nube), de Kotlin (dos apps Android) y en libros de Excel
convertidos a JSON (bancos de recolección). Antes de esta decisión, solo dos de las cinco superficies de la nube
registraban una versión de prompt (`skeleton-v1`, `node-v2`), ninguna registraba una huella del texto y el
prompt del dispositivo existía como dos copias manuales. Una versión sin huella depende de la disciplina de quien
edita: un cambio de texto sin cambio de versión pasaba inadvertido.

La tesis compara modelos (**RNF-05**, `OE1`) y reporta evidencia con niveles (`MANUSCRIPT_EVIDENCE_PLAN.md`). Las
guías de estudios empíricos con LLM exigen indicar qué prompt se usó con qué modelo, versión y configuración, y
la efectividad de un prompt cambia entre modelos. Los proveedores, además, ignoran parámetros que el cliente
envía: DeepSeek ignora la temperatura en su modo de razonamiento y Gemini 3.6+ ignora `temperature`, `top_p` y
`top_k` (hallazgos N1 y N2). OpenAI retira sus objetos de prompt alojados y recomienda mantener los prompts en el
código de la aplicación, versionados con revisión y pruebas.

## Decisión

1. **El registro centraliza el registro, no el almacenamiento.** El texto de cada prompt permanece en el archivo
   de su runtime. El manifiesto `docs/04_llm_contracts/prompt_registry.json` lista, por `prompt_id`, la versión
   vigente, su huella SHA-256, la fuente, los consumidores, la evidencia que la usó y un registro de cambios, más
   las versiones históricas usadas como evidencia.
2. **Huella sobre el texto enviado.** La huella es el SHA-256 del JSON canónico de los mensajes que produce cada
   constructor con entradas canónicas fijas (variante completa y mínima). Cubre el prompt de sistema, los
   ejemplos, las plantillas del mensaje de usuario y el envoltorio del material docente.
3. **Toda llamada es atribuible.** Las métricas de cada superficie llevan `prompt_id`, `prompt_version` y
   `prompt_sha256`; el arnés de evaluación las conserva por llamada y guarda el registro completo en la
   configuración de cada corrida.
4. **Una prueba impide cambios sin versión.** `tests/unit/test_prompt_registry.py` recalcula cada huella y falla
   si el texto cambió sin subir la versión o si el manifiesto no coincide con el código.
5. **Parámetros enviados frente a efectivos.** Cada descriptor del catálogo declara los parámetros que el
   proveedor documenta como ignorados, los que rechaza (nunca se envían) y su modo de razonamiento, con fuente y
   fecha. Cada llamada registra `params_sent`, `params_documented_ignored`, `reasoning_mode`, `served_model` y
   `max_tokens_param` (más `system_fingerprint` en proveedores compatibles OpenAI); el bucle de reparación los
   conserva en las métricas del esqueleto y de cada nodo. `SEND_SAMPLING_PARAMS=false` omite el muestreo
   para aplicar `SM-D8`; el valor por defecto conserva el comportamiento previo. La regla de reporte es `D-15`.
6. **Mismos prompts para todos los proveedores.** No se ajustan prompts por proveedor en una comparación; el
   origen de los prompts (iterados con DeepSeek) se declara como amenaza a la validez.
7. **La evidencia congelada no se reetiqueta.** Las versiones usadas por el A/B (`skeleton-v1`, `node-v1`,
   `bundle-v1`) y los bancos Edge v1–v7 se registran como historial; su texto no se modifica.

## Consecuencias

### Positivas

- Cada corrida del A/B futuro y de la selección de modelos se vincula a un texto de prompt exacto.
- El anexo A del manuscrito se genera desde el manifiesto y sus instantáneas, no a mano.
- Las versiones `skeleton-v1`, `node-v1` y `bundle-v1` del A/B (`cec8273`) quedan identificadas por huella.
- Agregar un prompt nuevo (juez, reformulación en el dispositivo) exige registrarlo desde el primer commit.

### Negativas y riesgos

- **Cambiar las entradas canónicas cambia todas las huellas.** *Mitigación:* se documentan como parte de la
  definición y no se editan.
- **Una huella por plantilla no identifica la petición concreta.** *Mitigación:* el arnés conserva además la
  huella de los mensajes de cada petición (`_prompt_audit`).
- **Dos runtimes con la misma definición.** *Mitigación:* la fase 4 del plan implementa la huella del lado Edge
  con la misma forma canónica y una prueba cruzada.
- **La guía de video no persiste sus métricas.** La ruta descarta las métricas de `generate_video_brief`;
  persistirlas exige cambiar `VideoProductionBrief` o el borrador, y queda fuera de esta decisión.

## Alternativas Descartadas

- **Mover el texto a plantillas compartidas entre Python y Kotlin:** refactoriza cinco constructores y dos
  cargadores justo antes de congelar los protocolos, sin mejorar la atribución.
- **Plataforma externa de gestión de prompts:** dependencia y servicio nuevos; el material docente saldría del
  sistema.
- **Solo nombres de versión, sin huella:** no detecta cambios de texto sin cambio de versión.
- **Huella solo de las constantes:** no detecta cambios en las plantillas del mensaje de usuario.
- **Ajustar prompts por proveedor:** confunde la comparación de modelos con esfuerzos de ajuste desiguales.

## Referencias

- FINDINGS-prompt-engineering.md
- PLAN-prompt-registry.md
- [07_prompt_registry.md](../04_llm_contracts/07_prompt_registry.md) y [prompt_registry.json](../04_llm_contracts/prompt_registry.json)
- [MODEL_SELECTION_PROTOCOL.md](../../thesis/MODEL_SELECTION_PROTOCOL.md) (`SM-D8`, `R6`)
- MANUSCRIPT_EVIDENCE_PLAN.md (`D-15`)
- [ADR-004](ADR-004-structured-llm-contracts-and-rag.md), [ADR-010](ADR-010-model-catalog-and-provider-adapters.md)
