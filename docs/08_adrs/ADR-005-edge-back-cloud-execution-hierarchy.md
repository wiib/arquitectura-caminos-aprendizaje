# ADR-005: Jerarquía de Ejecución de Modelos y Procesos Edge → Back → Nube

* **Estado:** Aceptado
* **Fecha:** 2026-10-13
* **Interesados:** Estudiante EGB Superior, Docente STEM, Arquitecto de Software, FinOps
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-001](ADR-001-two-tier-architecture.md), [ADR-003](ADR-003-ondevice-inference-runtime.md)

---

## Contexto
La arquitectura original distinguía dos niveles (Cloud y Mobile Edge) y una degradación puntual en el móvil (SLM → nube → plantilla). Nuevas consideraciones del proyecto exigen una **política explícita y general** de uso de modelos y de realización de procesos con el orden **1. Edge → 2. Back → 3. Nube**, para minimizar costo por token, latencia y dependencia de internet (CRN-04, CRN-12, CRN-16).

Se interpreta **Back** como el **backend propio del sistema** (servidor con un modelo auto-hospedado, accesible **por internet**), distinto de los proveedores comerciales de la Nube.

**Supuesto de conectividad:** las instituciones educativas destinatarias **no disponen de una red local** con servidores propios. «Sin conexión» significa que el dispositivo móvil no tiene acceso a internet y, por tanto, no alcanza ningún servidor: solo cuenta con lo que tiene instalado (bundles, plantillas estáticas y, si el hardware califica, el SLM local).

## Decisión
1. Se adopta una **jerarquía de tres niveles de ejecución**: `EDGE` → `BACK` → `CLOUD`, implementada por un enrutador único y agnóstico del dominio (`TierRouter`).
2. **Regla:** se intenta primero el nivel más cercano y barato que sea *elegible* (política de complejidad), *disponible* (hardware, configuración, red) y cuyo resultado *supere la validación*. Solo un fallo, una indisponibilidad o un resultado rechazado provocan el escalamiento.
3. **Elegibilidad por complejidad:** `EDGE` solo asume tareas `LIGHT`; `BACK` y `CLOUD` asumen `LIGHT`, `MEDIUM` y `HEAVY`.
4. **Validación idéntica en todos los niveles** (guardrails deterministas en retroalimentación; JSON Schema + Pydantic con regeneración en generación).
5. **El nivel BACK es opcional:** si no está configurado, la jerarquía opera `EDGE → CLOUD` sin cambios de código.
6. **El nivel BACK requiere internet:** en el móvil, BACK solo está disponible si hay conexión a internet y el backend responde. Sin internet, la retroalimentación se resuelve únicamente en EDGE o con la plantilla estática determinista.
7. **Fallback final:** plantilla estática determinista (retroalimentación) o error 503 con traza (generación).
8. Toda ejecución produce una **traza** por nivel para auditoría y FinOps.

## Consecuencias
### Positivas
- **Costo:** los tokens comerciales se consumen solo cuando ni el dispositivo ni el servidor propio resuelven la tarea (**RNF-05**, **RNF-16**).
- **Latencia y autonomía:** sin internet el estudiante conserva la retroalimentación de EDGE (si su hardware califica) y la plantilla estática; con internet se añade BACK antes de recurrir a la nube comercial (**RNF-01**, **RNF-06**).
- **Un único punto de política:** cambiar el orden, la elegibilidad o añadir un nivel se hace en `TierRouter`/`TierPolicy`, no en cada módulo (**RNF-13**).
- **Trazabilidad** de qué nivel resolvió cada tarea para el análisis experimental.

### Negativas / Mitigaciones
- **Calidad heterogénea entre niveles** (un modelo pequeño puede producir material más débil). *Mitigación:* validación idéntica por nivel + revisión humana obligatoria del material generado ([ADR-006](ADR-006-human-in-the-loop-review-and-manual-material.md)).
- **Latencia acumulada al escalar** (intento fallido en EDGE y BACK antes de la nube). *Mitigación:* sondas de disponibilidad baratas antes de ejecutar, tiempos de espera acotados por nivel y plantilla estática como salida inmediata.
- **Operación de un servidor propio.** *Mitigación:* nivel opcional; la solución funciona sin él.

## Alternativas Descartadas
- *Orden fijo Nube → local:* contradice la prioridad de costo y de autonomía.
- *Selección por calidad estimada del prompt:* añade un modelo adicional de enrutamiento sin evidencia que lo justifique en esta fase.

Detalle: [04_inference_tier_hierarchy.md](../04_llm_contracts/04_inference_tier_hierarchy.md).
