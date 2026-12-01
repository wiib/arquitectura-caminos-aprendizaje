# ADR-016: Selección del Modelo de Texto en la Nube (GPT6 Luna)

* **Estado:** Aceptado por el autor (2026-11-06); ratificado por el tutor (2026-11-10)
* **Fecha:** 2026-11-06
* **Interesados:** Docente STEM, Evaluador Pedagógico, Arquitecto de Software, Administrador/FinOps
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-010](ADR-010-model-catalog-and-provider-adapters.md), [ADR-012](ADR-012-prompt-registry-and-effective-parameters.md)
* **Requisito:** RNF-05 (`OE1`, `RQ1`)
* **Detalle:** [`MODEL_SELECTION_PROTOCOL.md`](../../thesis/MODEL_SELECTION_PROTOCOL.md) v1.0, §5 y §6.3; [banco](../../data/results/model_selection_2026-11-03/README.md), [análisis](../../data/results/model_selection_2026-11-03_analysis/README.md), [revisión de errores](../../data/results/error_review_2026-11-04/README.md) y [puntuación](../../data/results/error_review_2026-11-04_analysis/README.md)

---

## Contexto

ADR-010 hizo del modelo una configuración y no una constante de la arquitectura, y todas las corridas del pipeline
hasta ahora usaron DeepSeek Flash. El protocolo de selección, congelado el 2026-11-03 antes del banco, compara tres
finalistas sobre el pipeline vigente: DeepSeek Flash (línea base), GPT6 Luna y Gemini 3.8 Flash (`D-07`). Su §5
exige registrar la elección en un ADR.

La regla (`SM-D5`) es lexicográfica: primero las puertas, después el costo `SM-P3`, con un margen de calidad a favor
de un modelo más caro. La calibración dejó todas las dimensiones del juez como descriptivas (`E-18`), así que `SM-G3`
y el margen de calidad no tienen dimensiones sobre las que aplicarse. Quedan como criterios efectivos `SM-G1`,
`SM-G2` y `SM-P3`.

## Decisión

**GPT6 Luna (`openai:gpt-6-luna`) es el modelo de texto en la nube elegido por la regla del protocolo.**

| Modelo | `SM-G1` validez | `SM-G2` corrección (`SM-P6` ≥ 0,95) | `SM-P3` mediano por camino | `SM-P4` mediano | Plan / nodo más lento | Primera pasada |
| :--- | :--- | :--- | ---: | ---: | :--- | ---: |
| GPT6 Luna | 36/36, pasa | 0,978495 (2 errores en 93), pasa | USD 0,006027 | 62,4 s | 12,2 s / 17,6 s | 36/36 |
| DeepSeek Flash | 36/36, pasa | 0,962687 (5 errores en 134), pasa | USD 0,024074 (valle) a 0,048149 (punta) | 165,8 s | 16,6 s / 51,6 s | 13/36 |
| Gemini 3.8 Flash | 36/36, pasa | 0,925926 (6 errores en 81), **no pasa** | USD 0,093500 | 159,0 s | 21,3 s / 42,4 s | 26/36 |

1. **Puertas.** Gemini 3.8 Flash queda fuera por `SM-G2`. Pasaría con 4 errores o menos.
2. **Costo.** Entre los dos que pasan, Luna tiene el menor `SM-P3` con cualquiera de las dos tarifas de DeepSeek.
3. **Margen de calidad.** No aplica, porque no hay dimensiones calibradas. Ningún modelo más caro puede desplazar a Luna.
4. **Latencia.** Ningún finalista cumple RNF-02 (≤ 60 s) en la mediana; Luna queda a 2,4 s. Según la §5, no decide.

La elección no depende de la puerta de Gemini: Luna también sería elegida si Gemini la hubiera pasado.

**Alcance.** Este ADR registra la elección. DeepSeek sigue siendo el modelo de las corridas A/B ya publicadas.

**Implementación (2026-11-07).** Sin `CLOUD_LLM_MODEL`, el servicio usa `openai:gpt-6-luna` cuando el grupo de OpenAI
lo registra en el catálogo (clave, modelo y tarifas); si no, vuelve a DeepSeek y lo avisa en el registro
(`config.default_cloud_model`). Un `CLOUD_LLM_MODEL` explícito sigue mandando, y uno no registrado sigue fallando al
arrancar. `.env.example` trae el modelo y las tarifas de la §7.1; falta solo la clave. El prompt de nodo vigente pasa
a `node-v4` (intervalos sin cota, B-D16), que difiere de `node-v3`, la versión evaluada, solo en la regla de la recta
numérica; `node-v3` sigue seleccionable con `NODE_PROMPT_VERSION=node-v3`.

## Consecuencias

### Positivas

* Menor costo por camino y mayor rapidez, con 36/36 caminos válidos en primera pasada.
* La elección queda respaldada por un protocolo congelado antes de ver los datos, con errores confirmados a ciegas.

### Negativas y riesgos

* **Corrección no demostrada como superior.** Luna escribe mucho menos: 738 palabras por camino en la muestra juzgada,
  frente a 2 241 de DeepSeek y 1 235 de Gemini. Por cada 1 000 palabras tiene 0,23 errores confirmados, frente a 0,19 de
  DeepSeek y 0,40 de Gemini. No debe afirmarse que Luna sea más correcta que DeepSeek; `SM-P6` cuenta por artefacto y
  no corrige por extensión.
* **Suficiencia del contenido sin medir.** El protocolo no evalúa si esa extensión alcanza para enseñar cada tema. Lo
  evalúa `OE4`, con expertos.
* **Calidad sin medir.** Las puntuaciones del juez no pasaron la calibración, así que esta decisión se apoya en
  validez, corrección y costo, no en una comparación de calidad pedagógica.
* **`SM-P6` es una cota superior.** Un error que ningún juez marca y que la verificación determinista no cubre no se
  cuenta (§6.3).
* **Modelo sin versión fechada.** El proveedor no publica una instantánea fechada de `gpt-6-luna` (§7.1): el
  comportamiento medido puede cambiar sin aviso. El modelo servido debe seguir registrándose en cada llamada (ADR-012).
* **Configuración no evaluada.** El banco usó `node-v3`, `SEND_SAMPLING_PARAMS=false` y una cota de 40 960 tokens
  (§11 del protocolo). El servicio usa por defecto `node-v4`, que cambia solo la regla de la recta numérica, y los
  valores por defecto de muestreo y cota del entorno. Un humo de 3 caminos con Luna y `node-v4` (`E-23`) fue válido en
  3/3 y usó los intervalos sin cota donde correspondía; no mide la calidad ni otros objetivos.
* **Evidencia previa no transferible.** Los resultados del A/B (`E-13`) y sus derivados se obtuvieron con DeepSeek y no
  se extienden a Luna sin una corrida nueva.

### Condiciones para reabrir la decisión

* La evaluación de `OE4` concluye que el contenido de Luna es insuficiente.
* Cambian el modelo servido o sus tarifas de forma que alteren la comparación.
* Una versión nueva del protocolo cambia la regla, siempre fechada antes de analizar los datos afectados.

## Alternativas Descartadas

| Alternativa | Motivo |
| :--- | :--- |
| Gemini 3.8 Flash | No pasa `SM-G2`; además tiene el mayor `SM-P3`. |
| Mantener DeepSeek Flash | Pasa las puertas, pero la regla prefiere el menor costo y no hay margen de calidad aplicable. |
| Comparar la corrección por 1 000 palabras en lugar de `SM-P6` | Cambiaría una métrica congelada después de ver los datos. Se reporta solo como dato descriptivo. |
| Volver a decidir R011 y los demás casos dudosos | Las decisiones se tomaron a ciegas; cambiarlas conociendo el modelo invalidaría el cegamiento. Descartar R011 tampoco cambiaría ninguna puerta. |

## Referencias

* [`MODEL_SELECTION_PROTOCOL.md`](../../thesis/MODEL_SELECTION_PROTOCOL.md) v1.0: §5 (regla), §6.3 (corrección), §6.4 (calibración) y §7.1 (tarifas).
* [`data/results/error_review_2026-11-04_analysis/README.md`](../../data/results/error_review_2026-11-04_analysis/README.md): `SM-P6`, `SM-G2`, `SM-P3` y sensibilidad.
* [`data/results/model_selection_2026-11-03_analysis/REPORT.md`](../../data/results/model_selection_2026-11-03_analysis/REPORT.md): validez, latencia y diferencias pareadas.
* `MANUSCRIPT_EVIDENCE_PLAN.md`: `E-21`, `C-08`, `T-10`, `D-07`.
