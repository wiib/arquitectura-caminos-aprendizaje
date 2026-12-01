# Especificación de Contratos de Inferencia On-Device: Runtime llama.cpp y Guardrails Deterministas (VP-03 / VP-05)

Este documento define la interfaz y contratos de software para la ejecución del modelo de lenguaje pequeño (**SLM**) local mediante el runtime **llama.cpp** en el cliente móvil, su acotamiento formal a la **reformulación de plantillas estáticas previamente validadas**, y la especificación de los **guardrails deterministas locales**, de acuerdo con 01_PROPUESTA.md.

---

## 1. Alcance y Principio de Acotamiento Estricto

Para garantizar la estabilidad en dispositivos de **2GB a 6GB de RAM**, evitar latencias excesivas y eliminar el riesgo de alucinaciones pedagógicas en estudiantes de Educación General Básica Superior (12 a 15 años):

> **Principio de Diseño:**  
> El modelo de lenguaje local **NO genera explicaciones ni contenido teórico libre**. Su función está estrictamente limitada a recibir una plantilla estática pre-aprobada por docentes, interpolar variables de desempeño del estudiante (concepto, error cometido, pista socrática) y **reformular la redacción en lenguaje motivacional y pedagógicamente empático**, manteniendo inalterable el contenido científico.

> **Alcance confirmado (`D-12`, 2026-11-07, [ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md); ratificado por el tutor el 2026-11-10):** la función del SLM en la arquitectura es la reformulación de plantillas que define este contrato. La verificación de pasos del prototipo Android ([ADR-013](../08_adrs/ADR-013-verificador-determinista-pasos-edge.md), condición `T1-H`) se mide en el protocolo de viabilidad como estudio exploratorio, pero no forma parte de este contrato.

---

## 2. Contrato de Interfaz del Adaptador llama.cpp (Local Engine)

El módulo móvil expone una interfaz desacoplada del runtime de C++ vía JNI (*Java Native Interface*) / Kotlin:

### 2.1 Estructura de Entrada (`TemplateReformulationRequest`)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://thesis.edu/schemas/template_reformulation_request.json",
  "title": "TemplateReformulationRequest",
  "type": "object",
  "required": [
    "template_id",
    "raw_template_text",
    "variables",
    "bloom_level",
    "student_context"
  ],
  "properties": {
    "template_id": { "type": "string" },
    "raw_template_text": {
      "type": "string",
      "example": "Notamos que elegiste {student_error}. Recuerda que {rule}. ¿Qué ocurriría si aplicas {guiding_question}?"
    },
    "variables": {
      "type": "object",
      "required": ["student_error", "rule", "guiding_question"],
      "properties": {
        "student_error": { "type": "string", "example": "26.6 N al dividir masa para aceleración" },
        "rule": { "type": "string", "example": "la Segunda Ley de Newton establece que la fuerza es el producto de la masa por la aceleración (F = m · a)" },
        "guiding_question": { "type": "string", "example": "la multiplicación de 40 por 1.5" }
      }
    },
    "bloom_level": { 
      "type": "string", 
      "enum": ["REMEMBER", "UNDERSTAND", "APPLY", "ANALYZE", "EVALUATE", "CREATE"] 
    },
    "student_context": {
      "type": "object",
      "required": ["attempt_number", "target_tone"],
      "properties": {
        "attempt_number": { "type": "integer", "minimum": 1 },
        "target_tone": { "type": "string", "enum": ["ENCOURAGING", "SOCRATIC_CHALLENGE", "DIRECT_GUIDANCE"] }
      }
    },
    "inference_constraints": {
      "type": "object",
      "properties": {
        "max_tokens": { "type": "integer", "default": 50, "maximum": 75 },
        "temperature": { "type": "number", "default": 0.2, "maximum": 0.4 },
        "timeout_ms": { "type": "integer", "default": 8000 }
      }
    }
  }
}
```

### 2.2 Estructura de Salida (`TemplateReformulationResponse`)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://thesis.edu/schemas/template_reformulation_response.json",
  "title": "TemplateReformulationResponse",
  "type": "object",
  "required": [
    "reformulated_text",
    "guardrails_passed",
    "execution_metrics"
  ],
  "properties": {
    "reformulated_text": { 
      "type": "string",
      "description": "Texto final validado para ser mostrado al estudiante." 
    },
    "guardrails_passed": { 
      "type": "boolean",
      "description": "True si el modelo pasó todas las reglas; False si se usó fallback determinista." 
    },
    "used_fallback": { 
      "type": "boolean",
      "description": "True si la salida proviene de la interpolación directa de la plantilla cruda." 
    },
    "execution_metrics": {
      "type": "object",
      "required": ["time_to_first_token_ms", "total_inference_time_ms", "tokens_per_second", "peak_ram_mb"],
      "properties": {
        "time_to_first_token_ms": { "type": "integer" },
        "total_inference_time_ms": { "type": "integer" },
        "tokens_per_second": { "type": "number" },
        "peak_ram_mb": { "type": "number" }
      }
    }
  }
}
```

---

## 3. Especificación de Guardrails Deterministas Locales

La salida del modelo SLM ejecutado en `llama.cpp` nunca se despliega directamente en la interfaz gráfica del estudiante sin ser sometida a un pipeline de **Guardrails Deterministas** de ejecución ultrarrápida ($< 15$ ms en CPU móvil):

```mermaid
flowchart TD
    classDef pass fill:#e8f5e9,stroke:#388e3c,stroke-width:2px;
    classDef fail fill:#ffebee,stroke:#d32f2f,stroke-width:2px;
    classDef check fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;

    IN["Salida Raw de llama.cpp"] --> C1["1. Verificación de Longitud<br/>(15 <= palabras <= 40)"]:::check
    C1 -->|Pasa| C2["2. Preservación Conceptual<br/>(¿Contiene palabras clave de la regla STEM?)"]:::check
    C1 -->|Falla| FB["FALLBACK DETERMINISTA:<br/>Interpolar plantilla cruda con variables<br/>(100% libre de errores)"]:::fail
    
    C2 -->|Pasa| C3["3. Filtro Léxico y Tono<br/>(Sin términos descalificativos ni símbolos raros)"]:::check
    C2 -->|Falla| FB
    
    C3 -->|Pasa| C4["4. Integridad de Cierre<br/>(Termina en punto o signo de interrogación)"]:::check
    C3 -->|Falla| FB
    
    C4 -->|Pasa| OUT["Aprobado: Mostrar texto reformulado"]:::pass
    C4 -->|Falla| FB
```

### 3.1 Reglas Deterministas Formales

1. **Regla de Acotamiento de Longitud (R-GD01):**
   - El texto generado debe contener entre 15 y 40 palabras. Respuestas menores a 15 palabras se consideran incompletas; respuestas mayores a 40 palabras incrementan la carga cognitiva del estudiante y son descartadas. **Cambio (2026-11-07, decisión del autor):** antes 15–60; con `max_tokens` = 50 (≈ 35–38 palabras en español) una salida de más de 40 palabras solo puede ser un texto cortado. La instrucción del modelo pide 15–35 palabras. **Cambio revertido (2026-11-14, decisión del autor):** del 2026-11-09 al 2026-11-14 el prototipo usó `max_tokens` = 60 con Gemma 4 E2B en una rama de ajuste; no se adopta, y todos los modelos vuelven al valor por defecto de 50 (`TemplateReformulationRequest.MAX_TOKENS`). La corrida con 60 queda como dato exploratorio (PLAN-t2-prompt.md, T2P-D9).
2. **Regla de Invarianza Conceptual (R-GD02):**
   - La regla científica `{rule}` provista en la plantilla contiene términos canónicos (ej. `"fuerza"`, `"multiplicar"`, `"masa"`). La salida debe conservar al menos uno de los términos clave: las tres primeras palabras de cinco letras o más de `{rule}`, comparadas como subcadena sin distinguir mayúsculas. Si `{rule}` no tiene términos clave, la regla no se aplica. **Cambio (2026-11-09, decisión del autor):** el texto anterior exigía el 100 % de los términos o sinónimos autorizados, pero las implementaciones (`ReformulationGuardrails.kt` y `deterministic_guardrails.py`) siempre aplicaron esta regla. Se alinea el contrato con el código, sin cambiar el comportamiento.
3. **Regla de Seguridad de Contenido y Tono Pedagógico (R-GD03):**
   - Análisis con expresiones regulares frente a listas cerradas para asegurar que no existan descalificaciones (*"estás mal"*, *"es tonto"*), expresiones de alucinación del modelo (*"como modelo de lenguaje..."*) o delimitadores rotos de markdown/JSON. En un intento incorrecto se rechaza además felicitar en la primera oración (*"buen trabajo"*, *"muy bien"*), porque el mensaje contradiría la evaluación (2026-11-08, decisión del autor).
4. **Regla de Degradación Transparente a Plantilla Cruda (R-GD04):**
   - Si cualquiera de las reglas anteriores (R-GD01 a R-GD03) se incumple, o si `llama.cpp` excede el presupuesto de la reformulación completa (`timeout_ms`, 8 000 ms por defecto), el sistema descarta la generación del modelo y conserva la retroalimentación obtenida sustituyendo directamente las variables en `raw_template_text`. La experiencia del estudiante nunca se interrumpe.
   - **Orden de presentación ([ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md)):** la plantilla interpolada se muestra de inmediato (≤ 200 ms, RNF-01) y la reformulación se genera en segundo plano. Solo si termina dentro del presupuesto y supera R-GD01–R-GD03 (y R-GD02b y R-GD05, introducidas en ADR-008 y vigentes para todos los modelos aunque ese ADR no se adoptó) reemplaza a la plantilla; el estudiante nunca ve texto sin validar. Hasta 2026-11-07 el presupuesto era de 2 500 ms y la plantilla se mostraba solo al vencer.
