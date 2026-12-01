# ADR-013: Verificador Determinista de Pasos con SLM Limitado al Comentario (Condición `T1-H`)

* **Estado:** **No adoptado** — sustituido en alcance arquitectónico por [ADR-017](ADR-017-retroalimentacion-local-plantilla-inmediata.md) (`D-12`, 2026-11-07, ratificado por el tutor el 2026-11-10). Se conserva únicamente como instrumento de medición exploratorio (condición `T1-H` del protocolo de viabilidad Edge), excluido de la arquitectura entregada y de la regla `CR-05`.
* **Fecha:** 2026-10-25
* **Interesados:** Estudiante EGB Superior, Docente STEM, Evaluador Pedagógico, Arquitecto de Software
* **Norma de Referencia:** ISO/IEC 42010 / Attribute-Driven Design (ADD)
* **Extiende:** [ADR-003](ADR-003-ondevice-inference-runtime.md), [ADR-007](ADR-007-feedback-decision-model.md), [ADR-008](ADR-008-gemma4-e2b-litert-lm-ondevice-runtime.md)
* **Numeración:** redactado como ADR-012 en la rama `feature/banco-retroalimentacion-v9`; renumerado como ADR-013 al integrarlo en `main` (2026-10-28), donde ADR-012 es el [registro de prompts y parámetros efectivos](ADR-012-prompt-registry-and-effective-parameters.md). La corrida de humo `data/results/edge_feedback_prototype/humo_t1h_20261025/` y los mensajes de commit de la rama lo citan como ADR-012; esos registros no se editan.
* **Detalle:** FINDINGS-banco-v9-verificador.md, PLAN-banco-v9-verificador.md

---

## Contexto

El protocolo de viabilidad Edge mide en `T1` si el SLM evalúa el desarrollo del estudiante (`RQ1.9`, `EV-G4`).
Con el banco v7, los SLM acertaron el veredicto en 61–83 % de los turnos (F21 del prototipo), mientras que un
comparador de la respuesta final con la respuesta correcta acertaría 18/18. El modelo falla sobre todo al
**ubicar** el error: copia la cuenta del estudiante y la aprueba. La literatura reporta el mismo patrón: los LLM
ubican mal los errores de razonamiento pero los corrigen bien cuando se les da la ubicación, y se equivocan en la
aritmética aunque descompongan bien el problema.

Además, cada turno genera ≈ 120 tokens (pasos, cálculos y comentario) a ≈ 8 t/s en el equipo medido, y
RF-09/ADR-003 acotan el SLM a reformular, no a evaluar libremente (`D-12`).

## Decisión

1. **Verificador determinista en el dispositivo.** Un módulo Kotlin propio, sin dependencias, revisa el
   desarrollo: aritmética con racionales exactos, equivalencia de expresiones por evaluación en puntos
   aleatorios, conjuntos solución de ecuaciones e inecuaciones de grado ≤ 2, y la forma exigida por el
   ejercicio. Devuelve el veredicto, el paso del error y la forma correcta, o el estado `NO_VERIFICABLE`.
2. **El SLM solo redacta el comentario.** Si hay error, recibe el paso, lo que escribió el estudiante y la forma
   correcta, y genera un comentario de hasta 40 palabras. Sin error, se muestra la plantilla del docente sin
   invocar el SLM. Si el verificador no puede interpretar el desarrollo, el turno se evalúa como en `T1`.
3. **Condición de evaluación aparte.** `T1-H` se agrega al protocolo junto a `T1`, que se conserva sin cambios.
   Sus resultados se reportan como resultados de un sistema y no como capacidad del modelo.
4. **Sin cambio de contrato por ahora.** RF-09 y el contrato del SLM en el dispositivo no cambian con este ADR.
   Si los datos justifican adoptar `T1-H` en la app, el ADR de `D-12` actualiza RF-09 y el contrato.
   **Actualización (2026-11-07):** ADR-017 cerró `D-12` a favor de la reformulación de plantillas; `T1-H` se
   sigue midiendo como estudio exploratorio y no actualiza RF-09 ni el contrato.

## Consecuencias

### Positivas
- El veredicto y la ubicación del error dejan de depender del muestreo del modelo en los pasos que el
  verificador interpreta.
- La salida del SLM se reduce al comentario, con menos tokens generados y menos tokens forzados por la gramática.
- El papel del SLM queda más cerca de la restricción de la propuesta (redactar sobre un diagnóstico dado).
- Sin dependencias: no aumenta el APK ni introduce licencias.

### Negativas / Mitigaciones
- **Cobertura limitada:** los pasos en prosa y los errores conceptuales con aritmética correcta no se ubican.
  Mitigación: estado `NO_VERIFICABLE` y modo `T1`; el banco v9 incluye un caso que ningún chequeo numérico
  detecta, para medir esa limitación.
- **Código propio que mantener:** intérprete de notación y núcleo de cálculo. Mitigación: pruebas JVM sobre los
  36 turnos del banco v9 con el resultado esperado del verificador por turno.
- **Más trabajo de evaluación:** una condición más por celda. Mitigación: `T1-H` reutiliza los turnos de `T1`.

## Alternativas Descartadas

- **Solo `T1`:** no separa lo que aporta el modelo de lo que resuelve una comparación determinista.
- **Symja:** álgebra simbólica completa para Android, pero con licencias mixtas LGPL/GPL, Java 11 y varias
  dependencias, y la lectura de la notación del estudiante seguiría siendo código propio. Se reevalúa (solo sus
  módulos LGPL) si hiciera falta factorizar o resolver más allá de grado 2.
- **mXparser, EvalEx, exp4j:** solo cálculo numérico, sin equivalencia de expresiones; mXparser exige licencia
  de pago para uso comercial y exp4j está archivado.
- **Reemplazar `T1` por `T1-H`:** dejaría sin respuesta `RQ1.9` tal como está formulada.

## Referencias

- [Protocolo de viabilidad Edge](../../thesis/EDGE_VIABILITY_PROTOCOL.md) (§3.1 `EV-P5`, §5.1 `EV-G4`, §6.2 `T1`).
- Plan de evidencia (`C-11`, `T-11`, `D-12`).
- Hallazgos F16–F21 del prototipo Edge.
- Tyen, G. et al. *LLMs cannot find reasoning errors, but can correct them given the error location*.
  https://arxiv.org/abs/2311.08516
- Gao, L. et al. *PAL: Program-aided Language Models*. https://arxiv.org/abs/2211.10435
- Zheng, C. et al. *ProcessBench: Identifying Process Errors in Mathematical Reasoning*.
  https://arxiv.org/abs/2412.06559
