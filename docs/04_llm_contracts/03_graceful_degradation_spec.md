# Especificación del Mecanismo de Degradación Controlada y Perfilado de Hardware (VP-03 / VP-05 / VP-06)

El presente documento especifica el diseño técnico del **Perfilador de Hardware**, la definición formal de los **Umbrales Mínimos de Desempeño** en dispositivos de **2GB a 6GB de RAM**, y la **Máquina de Estados de Degradación Controlada**, respondiendo al requisito de operar de forma transparente y resiliente en plataformas móviles con recursos limitados según 01_PROPUESTA.md y 02_OBJETIVOS.md.

> **Actualización (ADR-005 / ADR-007):** la degradación descrita aquí se integra en la jerarquía general **Edge → Back → Nube** ([04_inference_tier_hierarchy.md](04_inference_tier_hierarchy.md)). Entre el SLM local y la nube se intercala el **nivel BACK** (backend propio del sistema, alcanzable **con internet**; sin conexión la cadena se reduce a SLM local → plantilla estática), y la reformulación generativa solo se invoca cuando el **modelo de decisión** ([05_feedback_decision_model.md](05_feedback_decision_model.md)) elige la modalidad *inteligente*. El pseudocódigo de la §4 conserva su lógica, con el paso intermedio `BACK_SERVER`; el código vigente está en `degradation_arbiter.py`.

---

## 1. Contexto de Hardware y Principio de Degradación

En contextos rurales y de recursos educativos limitados, los estudiantes disponen de una amplia heterogeneidad de terminales móviles Android, predominantemente con memoria RAM en el rango de **2GB a 6GB**. Intentar ejecutar modelos de lenguaje locales (incluso cuantizados a 4-bit) en dispositivos con 2GB de RAM total conduce de manera casi invariable a eventos críticos de *Out-Of-Memory* (OOM) provocados por el kernel de Android (*Low Memory Killer*), cerrando la aplicación y destruyendo la fluidez cognitiva del estudiante.

Por lo tanto, la arquitectura establece un criterio estricto de **evaluación preventiva**:
1. El módulo de inferencia local con `llama.cpp` **únicamente se inicializa si el hardware objetivo supera los umbrales mínimos de viabilidad**.
2. Si el hardware no califica, o si se produce un fallo durante la ejecución, el sistema activa un **mecanismo de degradación controlada** en dos vías:
   - **En línea (Conectado):** Solicita retroalimentación enriquecida al servicio en la nube.
   - **Fuera de línea (Desconectado):** Despliega de inmediato la **plantilla estática determinista validada**, garantizando el 100% de continuidad pedagógica sin depender de IA generativa.

---

## 2. Especificación de Umbrales Mínimos de Hardware

| Recurso de Hardware | Métrica Evaluada en Runtime | Umbral Mínimo Requerido | Comportamiento si no cumple el umbral |
| :--- | :--- | :--- | :--- |
| **Memoria RAM Total** | `MemoryInfo.totalMem` | $\ge$ **3.0 GB (3072 MB)** | Dispositivos con 2GB de RAM se rutan automáticamente a **Modo Degradado Directo** sin intentar cargar el SLM en memoria. |
| **Memoria RAM Disponible** | `MemoryInfo.availMem` | $\ge$ **1.5 GB (1536 MB)** | Si la memoria libre es inferior a 1.5 GB al momento de la inferencia, se omite `llama.cpp` para evitar activar el Low Memory Killer. |
| **Arquitectura del Procesador** | `Build.SUPPORTED_ABIS` | **`arm64-v8a`** (64 bits) | Dispositivos de 32 bits (armeabi-v7a) no ejecutan el runtime nativo de cuantización avanzada; activan modo degradado. |
| **Almacenamiento Interno Libre** | `StatFs.getAvailableBytes()` | $\ge$ **1.5 GB (1536 MB)** | Evita saturar el almacenamiento del dispositivo con los pesos del modelo (`.gguf` de $\approx 1.1$ GB). |
| **Latencia Inferencia Máxima** | Tiempo de ejecución de prueba | $\le$ **8000 ms** total ([ADR-017](../08_adrs/ADR-017-retroalimentacion-local-plantilla-inmediata.md)) | Si la prueba de referencia local excede 8 s, el motor concluye que el procesador no garantiza fluidez cognitiva y degrada el modo. |

---

## 3. Máquina de Estados de Degradación Controlada

A continuación se modela el ciclo de vida del mecanismo de inferencia y retroalimentación en el cliente móvil:

```mermaid
stateDiagram-v2
    [*] --> Uninitialized

    Uninitialized --> HardwareProfiling : Inicio de App / Sesión
    
    state HardwareProfiling {
        [*] --> CheckSpecs
        CheckSpecs --> ThresholdsMet : RAM >= 3GB & Avail >= 1.5GB & ARM64
        CheckSpecs --> ThresholdsFailed : RAM < 3GB o Avail < 1.5GB
    }

    ThresholdsFailed --> DegradedMode : Desactivar SLM preventivamente
    ThresholdsMet --> LocalSLMReady : Cargar runtime llama.cpp en background

    state LocalSLMReady {
        [*] --> AwaitEvaluation
        AwaitEvaluation --> ExecuteInference : Tarea completada por estudiante
        ExecuteInference --> CheckGuardrails : Generación < 8000ms
        CheckGuardrails --> FeedbackDisplayed : Guardrails aprobados
        
        ExecuteInference --> LocalInferenceFailed : Timeout / OOM / Exception
        CheckGuardrails --> LocalInferenceFailed : Guardrails rechazados
    }

    LocalInferenceFailed --> DegradedMode : Conmutación transparente (< 200ms)

    state DegradedMode {
        [*] --> CheckNetwork
        CheckNetwork --> CloudFallback : Internet Disponible
        CheckNetwork --> StaticTemplateFallback : Modo Desconectado (Offline)
        
        CloudFallback --> FeedbackDisplayed : Respuesta LLM Cloud
        CloudFallback --> StaticTemplateFallback : Fallo de Red / Timeout Cloud
        StaticTemplateFallback --> FeedbackDisplayed : Plantilla Estática Determinista
    }

    FeedbackDisplayed --> AwaitEvaluation : Próximo nodo / actividad
```

---

## 4. Algoritmo del Controlador de Degradación (`DegradationArbiter`)

El siguiente pseudocódigo formal implementa la lógica determinista del árbitro de degradación:

```python
class DegradationArbiter:
    def __init__(self, hardware_profiler: HardwareProfiler, network_monitor: NetworkMonitor):
        self.profiler = hardware_profiler
        self.network = network_monitor
        self.is_slm_eligible = self._evaluate_hardware_thresholds()
        self.slm_adapter = LlamaCppAdapter() if self.is_slm_eligible else None

    def _evaluate_hardware_thresholds(self) -> bool:
        specs = self.profiler.get_current_specs()
        if specs.total_ram_mb < 3072:
            log_info("Hardware incompatible: RAM total < 3GB. Modo degradado preventivo.")
            return False
        if specs.available_ram_mb < 1536:
            log_info("Memoria disponible insuficiente (< 1.5GB).")
            return False
        if not specs.is_arm64:
            log_info("Arquitectura no ARM64.")
            return False
        return True

    def resolve_feedback(self, request: FeedbackRequest) -> FeedbackResult:
        """
        Garantiza la entrega de retroalimentación pedagógica en cualquier escenario.
        """
        # Estrategia 1: Inferencia Local (si califica el hardware)
        if self.is_slm_eligible and self.slm_adapter.is_healthy():
            try:
                local_result = self.slm_adapter.reformulate_template(request)
                if local_result.guardrails_passed:
                    return FeedbackResult(
                        text=local_result.text, 
                        source="ON_DEVICE_LLAMA_CPP", 
                        latency_ms=local_result.latency_ms
                    )
                log_warn("Guardrails deterministas fallaron. Activando degradación.")
            except (MemoryPressureException, InferenceTimeoutException) as ex:
                log_error(f"Fallo en inferencia local: {ex}. Activando degradación.")
                self.slm_adapter.mark_temporarily_unhealthy()

        # Estrategia 2: Degradación en Nube (si hay conectividad disponible)
        if self.network.is_online():
            try:
                cloud_result = CloudAPIClient.request_feedback(request, timeout_ms=3000)
                if cloud_result.is_valid:
                    return FeedbackResult(
                        text=cloud_result.text, 
                        source="CLOUD_FALLBACK", 
                        latency_ms=cloud_result.latency_ms
                    )
            except NetworkException:
                log_warn("Fallo en fallback cloud. Conmutando a plantilla estática offline.")

        # Estrategia 3: Plantilla Estática Determinista (Offline Absoluto - 100% Seguro)
        static_text = request.raw_template_text.format(**request.template_variables)
        return FeedbackResult(
            text=static_text, 
            source="STATIC_TEMPLATE_OFFLINE", 
            latency_ms=2
        )
```

---

## 5. Garantías de Calidad y No Interrupción (Quality Guarantees)

1. **Cero Crashes por Falta de Memoria (OOM):** Al evaluar preventivamente los umbrales de memoria y no cargar `llama.cpp` en terminales de 2GB de RAM, se mitiga el riesgo de cierres de la app a nivel de sistema operativo.
2. **Latencia Predecible:** Si se activa la plantilla estática offline, el tiempo de respuesta es inferior a **5 milisegundos**, preservando plenamente la fluidez cognitiva del estudiante de EGB Superior.
3. **Auditabilidad:** Cada resultado de retroalimentación registra en la tabla `task_attempt` la fuente exacta utilizada (`ON_DEVICE_LLAMA_CPP`, `CLOUD_FALLBACK` o `STATIC_TEMPLATE_OFFLINE`), permitiendo evaluar rigurosamente en la validación técnica el comportamiento del sistema.
