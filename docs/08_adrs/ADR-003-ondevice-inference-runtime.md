# ADR-003: Inferencia On-Device con llama.cpp Acotada a Plantillas Estáticas y Umbrales de Hardware

* **Estado:** Aceptado
* **Fecha:** 2026-09-16
* **Interesados:** Estudiante EGB Superior, Arquitecto de Software, Evaluador Pedagógico
* **Norma de Referencia:** ISO/IEC 42010 / ISO/IEC 25010 (Eficiencia de Desempeño y Resiliencia)

---

## Contexto
El hardware objetivo de los estudiantes de EGB Superior en contextos rurales abarca terminales móviles de gama baja y media con memoria RAM física entre **2GB y 6GB**. La ejecución no restringida de modelos de lenguaje pequeños (SLM) en dispositivos móviles presenta dos riesgos críticos:
1. **Riesgo de Inestabilidad del Sistema (Out-Of-Memory - OOM):** En teléfonos con 2GB de RAM, cargar un modelo cuantizado de $\approx 1.1$ GB agota la memoria libre, provocando que el *Low Memory Killer* del kernel de Android cierre forzosamente la aplicación.
2. **Riesgo Pedagógico de Alucinación:** La generación abierta de explicaciones teóricas en modelos pequeños locales puede introducir errores conceptuales graves en materias STEM para menores de edad.

## Decisión
Se toma una doble decisión arquitectónica:
1. **Acotamiento Funcional Estricto:** El modelo SLM local ejecutado en `llama.cpp` (cuantización Q4_K_M; también cuantización ternaria Q2_0 evaluada en el prototipo) tiene prohibido generar contenido teórico libre. Su alcance se **restringe formalmente a la reformulación de plantillas estáticas previamente validadas por docentes**. La salida del modelo es sometida a un pipeline de **Guardrails Deterministas Locales** (longitud **15–40 palabras** según `R-GD01` vigente desde 2026-11-07 en [`02_ondevice_slm_contracts.md`](../04_llm_contracts/02_ondevice_slm_contracts.md) y `ReformulationGuardrails.kt` —originalmente 15–60 palabras—, presencia obligatoria de la regla STEM canónica `{rule}`, filtros léxicos). Si falla cualquier regla, se conmuta transparentemente a la plantilla cruda interpolada.
2. **Puerta de Enlace por Umbrales de Hardware:** Se define un umbral mínimo de hardware: **RAM Total $\ge$ 3072 MB (3 GB) y RAM Disponible $\ge$ 1536 MB**.
   - En dispositivos que cumplan el umbral (gama media, 3GB a 6GB de RAM), se habilita el módulo local con `llama.cpp`.
   - En dispositivos de 2GB de RAM o terminales de 32 bits, **el módulo SLM se desactiva preventivamente**, activando el modo de **degradación controlada** (presentación directa de plantillas estáticas deterministas si está offline, o consulta rápida a la nube si hay red).

## Consecuencias
### Positivas
- **Cero Cierres Forzados (ANRs/Crashes):** Se protege la estabilidad del teléfono al no saturar la memoria en dispositivos de 2GB (**RNF-03**).
- **Fluidez Cognitiva Garantizada:** Si se usa la plantilla estática offline, el tiempo de respuesta es $< 5$ ms; con `llama.cpp` en hardware apto, la plantilla se muestra de inmediato y la reformulación la reemplaza si termina en $\le 8$ s (**RNF-01**; [ADR-017](ADR-017-retroalimentacion-local-plantilla-inmediata.md) reemplazó la meta original de TTFT $\le 1.5$ s el 2026-11-07).
- **Seguridad Pedagógica Total:** Se erradican las alucinaciones científicas en la retroalimentación al anclar el 100% de los mensajes a la plantilla docente validada (**RNF-12**).

### Negativas / Mitigaciones
- **Variabilidad en la Experiencia:** Los usuarios de 2GB reciben retroalimentación en formato de plantilla estática estándar, mientras que los de 3GB-6GB reciben textos reformulados con mayor empatía motivacional. Sin embargo, el valor didáctico y el rigor científico son idénticos en ambos grupos.

## Evidencia de la muestra formal (2026-11-23)

En la muestra formal del [protocolo de viabilidad Edge](../../thesis/EDGE_VIABILITY_PROTOCOL.md) v1.0 (`E-25`,
[análisis consolidado](../../data/results/edge_viability_2026-11-22/analisis_consolidado_con_gpu/README.md)), los tres
teléfonos medidos (3 711 a 7 656 MB de `MemTotal`) pasan la puerta de hardware de esta decisión, pero ningún modelo
candidato cumplió la regla de activación en ninguno: Ternary Bonsai 2 2B y Qwen3 1.7B con `llama.cpp` en CPU, y Gemma
4 E2B con LiteRT-LM en CPU y GPU ([ADR-008](ADR-008-gemma4-e2b-litert-lm-ondevice-runtime.md), no adoptado). En los
teléfonos sin `asimddp` (HONOR X7b y Galaxy A21s) ningún modelo produjo un token en 8 s; en el Note 20 Ultra, Qwen3 1.7B
terminó a tiempo los 90 casos, pero las salvaguardas aceptaron 23. Por eso:

- **Lo que se confirma:** la mitigación del riesgo de OOM. Bonsai 2 2B no pasó de 855 MB de RAM pico (RNF-03) y no hubo
  cierres en los 1 125 casos de la muestra; la degradación a plantillas resolvió 45 de 45 casos en el A21s con el módulo
  desactivado (`EV-G6`).
- **Lo que no se observó:** la consecuencia positiva esperada de que los equipos de 3–6 GB reciban reformulaciones. En
  los teléfonos medidos el módulo local queda desactivado y el estudiante recibe la plantilla validada por el docente.
- **Umbral de hardware:** el umbral mínimo de la §5.3 del protocolo no se pudo fijar como condición suficiente, porque
  ninguna celda activó el módulo y la §5.3 lo deriva para el modelo elegido. Los valores de esta decisión (≥ 3 072 MB
  totales y ≥ 1 536 MB disponibles) siguen como diseño, sin medición que los ajuste.
- **Condiciones necesarias medidas (2026-11-23,
  [`umbral_hardware/`](../../data/results/edge_viability_2026-11-22/umbral_hardware/README.md)):** al aplicar las reglas
  de la §5.3 que no dependen de la activación, la de CPU se cumple: ninguna celda de `llama.cpp` en un teléfono sin
  `asimddp` (compilación `armv80`) pasó `EV-G3` (0 de 90 casos en 8 s en el A21s y en el X7b), así que `llama.cpp`
  exige **ARMv8.2 con *dotprod* (`asimddp`)**. La condición no basta: con `asimddp`, en el Note 20 Ultra, Qwen3 1.7B
  terminó a tiempo pero las salvaguardas aceptaron 23 de 90. La RAM disponible al cargar debe ser al menos la RAM pico
  × 1,25 (1 069 MB para Bonsai 2 2B y 3 014 MB para Qwen3 1.7B, por el pico máximo de la muestra), y los dos runtimes
  funcionaron sin cierres desde Android 12, la versión más baja medida.
- **Enmienda de la puerta (2026-11-23, decisión del autor CB-D2 de
  `PLAN-cierre-brechas.md`):** `HardwareProfiler.kt` solo comprobaba `asimddp` en la
  compilación `armv82`, así que con la `armv80` admitía por RAM el A21s y el X7b, donde ningún modelo produjo un token
  en 8 s. Desde esta enmienda, la puerta de RF-19 exige **RAM total ≥ 3 072 MB, RAM disponible ≥ 1 536 MB y, para
  `llama.cpp`, `asimddp`** en la compilación de entrega; en la de depuración `armv80` la condición de `asimddp` se omite
  para seguir probando en esos teléfonos (`HardwareProfiler.dotProdRequired`, `HardwareGateTest`). La puerta solo decide
  la carga automática: «Cargar de todos modos» y las pruebas instrumentadas no pasan por ella.

## Alternativas Descartadas

Registro retrospectivo (2026-10-26): estas alternativas se documentan después de la decisión, a partir del contexto y las consecuencias de este ADR, para cumplir la recomendación 5.8.1 de ISO/IEC/IEEE 42010:2011. No cambian la decisión.

- **Generación abierta con el SLM local** (explicaciones teóricas libres): descartada por el riesgo de errores conceptuales en STEM para menores (Contexto, punto 2).
- **Ejecutar el SLM en todos los dispositivos, sin umbral de hardware**: descartada por el riesgo de cierre por falta de memoria en equipos de 2 GB (Contexto, punto 1).
- **Solo plantillas estáticas en todos los dispositivos**: se conserva como modo de degradación, pero se descartó como modo único porque los equipos aptos pueden ofrecer reformulaciones con mayor carga motivacional sin perder rigor (Consecuencias, «Variabilidad en la Experiencia»).
