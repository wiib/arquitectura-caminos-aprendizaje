# ADR-007: Retroalimentación Determinista con Plantillas e Inteligente mediante un Modelo de Decisión

* **Estado:** Aceptado
* **Fecha:** 2026-10-13
* **Interesados:** Estudiante EGB Superior, Evaluador Pedagógico, Arquitecto de Software
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-003](ADR-003-ondevice-inference-runtime.md), [ADR-005](ADR-005-edge-back-cloud-execution-hierarchy.md)

---

## Contexto
Hasta ahora el árbitro de degradación aplicaba la reformulación con SLM a **toda** retroalimentación cuando el hardware lo permitía. Eso gasta batería y cómputo (o tokens) incluso cuando una plantilla validada es suficiente, y no deja claro *cuándo* la personalización aporta valor pedagógico.

## Decisión
1. Se distinguen **dos modalidades**: **determinista** (plantilla validada interpolada, sin modelo generativo) e **inteligente** (reformulación de la plantilla por la jerarquía Edge → Back → Nube con guardrails).
2. Un **modelo de decisión** (`FeedbackDecisionModel`) determina, por intento, la **categoría pedagógica** y la **modalidad**. Se implementa como una **regresión logística de pesos fijos y explicables** sobre señales locales del estudiante (error, maestría, intentos, pistas, reincidencia de *misconceptions*, tiempo).
3. La categoría recomendada por el recorrido del grafo prevalece cuando existe.
4. La modalidad inteligente **siempre parte de una plantilla** y se acota por los guardrails (no hay generación libre).
5. El modelo es **desactivable** (modo siempre determinista) y **recalibrable** fuera de línea sin cambiar código.
6. Una **biblioteca de plantillas por defecto** garantiza retroalimentación aunque el bundle no incluya plantillas para la categoría.

## Consecuencias
### Positivas
- **Uso racional del cómputo:** la mayoría de aciertos rápidos se atienden en < 5 ms sin modelo (**RNF-01**, **RNF-16**).
- **Personalización donde importa:** errores recurrentes, baja maestría o insistencia reciben apoyo adaptado (**CRN-17**, **CRN-10**).
- **Explicabilidad y auditoría:** cada decisión devuelve el desglose de términos (STK-03).
- **Aptitud para 2 GB de RAM:** el modelo de decisión es O(1) y no usa inferencia.
- **Diseño experimental:** permite comparar modos (determinista vs. inteligente) con la misma infraestructura.

### Negativas / Mitigaciones
- **Pesos iniciales sin evidencia empírica.** *Mitigación:* se declaran como hipótesis calibrables; la telemetría (`task_attempt` + mejora posterior de $M_c$) permite recalibrarlos en la fase de validación.
- **Un modelo más que mantener.** *Mitigación:* implementación sin dependencias y probada con pruebas unitarias de determinismo.

## Alternativas Descartadas
- *Siempre inteligente:* costo y consumo innecesarios.
- *Siempre determinista:* pierde personalización en los casos de mayor necesidad.
- *Clasificador entrenado con ML en el dispositivo:* sin datos de entrenamiento todavía y con costo de memoria injustificado.

Detalle: [05_feedback_decision_model.md](../04_llm_contracts/05_feedback_decision_model.md).
