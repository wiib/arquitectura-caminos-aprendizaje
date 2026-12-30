# ADR-010: Catálogo de Modelos Cloud y Adaptadores de Proveedor

* **Estado:** Aceptado
* **Fecha:** 2026-10-24
* **Interesados:** Arquitecto de Software, FinOps, Docente STEM, Evaluador Pedagógico
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-004](ADR-004-structured-llm-contracts-and-rag.md), [ADR-005](ADR-005-edge-back-cloud-execution-hierarchy.md)
* **Detalle:** FINDINGS-model-portability-and-rich-content.md

---

## Contexto

La implementación de referencia nombró un proveedor en el código: `DeepSeekClient` y su subclase
`BackLLMClient`. La intercambiabilidad que exige **RNF-13** quedó reducida a cambiar el parámetro
`model` de un cliente específico de DeepSeek: no se podía seleccionar otra familia de proveedor, no
existía una lista de modelos permitidos y el modelo por defecto era una constante de código.

**RNF-05** exige además una comparación medida de costo y calidad entre al menos dos modelos cloud.
Una comparación de ese tipo solo es auditable si cada corrida registra proveedor, modelo, `base_url`,
temperatura y cota de tokens, y si la selección del modelo no depende de un `if` disperso en el servicio.

`FINDINGS-model-portability-and-rich-content.md` documenta los síntomas locales (`deepseek_client.py`,
`tiered_generation.py`, `scripts/`), las opciones evaluadas y la recomendación que este ADR fija.

## Decisión

1. **Contrato de generación textual.** La orquestación depende de un protocolo `TextGenerationClient`
   (`is_configured()` e `invoke_structured_generation(messages) -> (dict, metrics)`), no de una clase de
   proveedor. `TieredGenerationService` y los clientes reales usan ese contrato; los dobles de prueba
   pueden seguir siendo *duck-typed*.

2. **Catálogo explícito de modelos.** `ModelCatalog` expone descriptores inmutables (`ModelDescriptor`)
   identificados como `proveedor:modelo` e incluye, por descriptor: proveedor, modelo, `base_url`, clave,
   nombre visible, costo de entrada/salida por millón de tokens y banderas de capacidad
   (`supports_reasoning_tokens`, `supports_cache_metrics`, `supports_image_generation`). El catálogo es
   una lista blanca: un identificador fuera del catálogo se rechaza con `UnknownModelError` y la API
   responde `422` en lugar de intentar una llamada.

3. **Proveedores soportados.** El catálogo registra DeepSeek (siempre, es la línea base), OpenAI
   (compatible OpenAI), Gemini (adaptador nativo) y el nivel BACK (modelo auto-hospedado, compatible
   OpenAI). OpenAI y Gemini se registran solo cuando su grupo completo de variables —clave, modelo y
   ambos costos— está definido; un grupo incompleto se omite con una advertencia en el registro.

4. **Selección por configuración.** El modelo cloud por defecto es `CLOUD_LLM_MODEL` (formato
   `proveedor:modelo`), no una constante de código. La compatibilidad se conserva porque el valor por
   defecto se deriva de `DEEPSEEK_MODEL`. El nivel BACK nunca se resuelve como modelo cloud.

5. **Reproducibilidad de la evaluación.** Toda corrida de evaluación fija proveedor, modelo, `base_url`,
   temperatura y `max_tokens` en su manifiesto. La producción puede configurar una cadena de respaldo
   BACK → NUBE; la evaluación debe desactivarla para comparar condiciones equivalentes.

6. **Adaptadores por protocolo, no por capricho.** Gemini usa su endpoint nativo `generateContent`
   detrás del mismo protocolo porque su modo JSON y su contabilidad de tokens (`thoughtsTokenCount`,
   `cachedContentTokenCount`) no se expresan de forma fiel a través del cliente compatible OpenAI. BACK
   sigue siendo una configuración compatible OpenAI. No se añade ninguna dependencia: Gemini se invoca
   con el `httpx` ya presente.

7. **Prohibición de ejecutar código de terceros.** Ningún proveedor puede hacer que el servidor ejecute
   HTML, JavaScript o código generado; todos los clientes piden JSON y la autoridad sigue siendo la
   validación Pydantic/JSON Schema existente.

## Contrato del catálogo

| Elemento | Regla |
| :--- | :--- |
| `ModelDescriptor.model_id` | `proveedor:modelo`, p. ej. `deepseek:deepseek-chat` |
| `ModelDescriptor.provider` | `deepseek`, `openai`, `gemini` o `back` |
| `ModelDescriptor.input_cost_per_million_usd` | Costo de entrada por millón de tokens (0.0 para BACK) |
| `ModelDescriptor.output_cost_per_million_usd` | Costo de salida por millón de tokens (0.0 para BACK) |
| `ModelDescriptor.supports_reasoning_tokens` | `True` para DeepSeek y Gemini; `False` para OpenAI y BACK |
| `ModelDescriptor.supports_cache_metrics` | `True` para DeepSeek, OpenAI y Gemini; `False` para BACK |
| `ModelDescriptor.supports_image_generation` | `False` en todas las entradas de texto del catálogo (la generación de imágenes a pedido del docente usa un adaptador separado `ImageGenerator` / `OpenAIImageGenerator` definido en [ADR-015](ADR-015-teacher-triggered-media.md)) |
| `ModelCatalog.resolve(id)` | `None` devuelve el descriptor por defecto; un ID ausente lanza `UnknownModelError` |
| `ModelCatalog.resolve_cloud(id)` | Igual que `resolve`, pero rechaza el nivel BACK |
| `ModelCatalog.from_settings(settings)` | Construye el catálogo y falla si `CLOUD_LLM_MODEL` no está registrado |

## Variables de configuración

| Variable | Propósito | Defecto |
| :--- | :--- | :--- |
| `CLOUD_LLM_MODEL` | ID del catálogo usado como modelo cloud por defecto | `openai:gpt-6-luna` si el grupo de OpenAI lo registra; si no, `deepseek:<DEEPSEEK_MODEL>` (ADR-016) |
| `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL`, `DEEPSEEK_MODEL` | Entrada DeepSeek del catálogo | `deepseek-chat` |
| `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`, `OPENAI_INPUT_COST_PER_MILLION_USD`, `OPENAI_OUTPUT_COST_PER_MILLION_USD` | Entrada OpenAI (grupo completo obligatorio) | ausente |
| `GEMINI_API_KEY`, `GEMINI_BASE_URL`, `GEMINI_MODEL`, `GEMINI_INPUT_COST_PER_MILLION_USD`, `GEMINI_OUTPUT_COST_PER_MILLION_USD` | Entrada Gemini (grupo completo obligatorio) | ausente |
| `OPENAI_CACHED_INPUT_COST_PER_MILLION_USD`, `GEMINI_CACHED_INPUT_COST_PER_MILLION_USD` | Opcionales: tarifa de la entrada servida desde caché (`R7` del protocolo de selección); no forman parte del grupo obligatorio | ausente: la caché se cobra como entrada normal |
| `BACK_LLM_BASE_URL`, `BACK_LLM_MODEL`, `BACK_LLM_API_KEY` | Nivel BACK compatible OpenAI | nivel no configurado |
| `GENERATION_TEMPERATURE`, `LLM_MAX_TOKENS` | Parámetros de muestreo y cota de salida | `0.2`, sin cota |

## Consecuencias

### Positivas

- **Intercambiabilidad real (**RNF-13**):** añadir un proveedor compatible OpenAI es añadir una entrada al
  catálogo; el servicio, las rutas y las pruebas no cambian.
- **Comparación auditable (**RNF-05**):** el manifiesto de cada corrida registra proveedor, modelo,
  `base_url`, temperatura y `max_tokens`; el costo estimado por llamada se calcula con los precios del
  descriptor, no con una constante.
- **Defensa contra errores de configuración:** un ID inválido falla rápido con `422` y un mensaje
  explícito; el nivel BACK no puede convertirse por accidente en el modelo cloud.
- **Sin dependencias nuevas:** Gemini usa `httpx`; no se incorpora su SDK.

### Negativas / Mitigaciones

- **Superficie de configuración mayor.** *Mitigación:* `.env.example` documenta cada grupo y el catálogo
  omite con advertencia los grupos incompletos en lugar de fallar al arrancar.
- **Divergencia entre clientes.** *Mitigación:* ambos clientes emiten el mismo conjunto de métricas
  (`provider`, `model`, tokens, caché, costo, `finish_reason`) y el servicio agrega `provider_used`.
- **Precios escritos en la configuración se desactualizan.** *Mitigación:* los costos son variables de
  entorno por corrida y el informe de evaluación declara su fecha.
- **Un proveedor nuevo no hereda la calidad ni el costo del anterior.** El catálogo permite cambiar de proveedor sin
  tocar el motor de adaptación, pero no asegura la misma calidad pedagógica ni un costo por camino sostenible, y
  RNF-05 compara costos sin fijar un tope. *Mitigación:* un proveedor nuevo se evalúa con el mismo protocolo de
  selección ([ADR-016](ADR-016-cloud-text-model-selection.md)) antes de usarse por defecto (limitación señalada en la
  [revisión externa](../09_evaluation/04_external_architecture_review.md), R4).
- **El modo JSON de Gemini no es una garantía de esquema.** *Mitigación:* la validación Pydantic y JSON
  Schema sigue siendo la autoridad y los reintentos guiados no cambian.

## Alternativas Descartadas

- **Mantener `DeepSeekClient` y añadir subclases por proveedor:** reproduce el acoplamiento que RNF-13
  prohíbe; el servicio seguiría conociendo la jerarquía de clases de cada proveedor.
- **Forzar Gemini por el cliente compatible OpenAI:** pierde el mapeo de roles (`assistant` → `model`),
  el `systemInstruction` y la contabilidad de tokens de razonamiento y caché; además exige un `base_url`
  alternativo no documentado por el proveedor.
- **Un único cliente con `if` por proveedor dentro de `tiered_generation.py`:** concentra las diferencias
  de proveedor en la orquestación, justo la capa que debe ser neutral.
- **Selección libre de modelo (`str`) sin catálogo:** permite llamadas a modelos no autorizados, sin
  precio conocido y sin reproducibilidad de la comparación.
- **Usar el SDK oficial de Gemini:** añade una dependencia y un segundo modelo de reintentos/métricas sin
  mejorar la garantía de contrato, que ya aporta la validación del servidor.

## Referencias

- FINDINGS-model-portability-and-rich-content.md
- [ADR-004](ADR-004-structured-llm-contracts-and-rag.md)
- [ADR-005](ADR-005-edge-back-cloud-execution-hierarchy.md)
- [01_cloud_generation_contracts.md](../04_llm_contracts/01_cloud_generation_contracts.md)
- [04_inference_tier_hierarchy.md](../04_llm_contracts/04_inference_tier_hierarchy.md)
