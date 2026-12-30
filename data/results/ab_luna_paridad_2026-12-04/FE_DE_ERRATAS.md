# Fe de erratas del informe de la adenda C (2026-12-05)

Corrige dos afirmaciones de [`REPORT.md`](REPORT.md) y precisa una tercera. Los datos, `SHA256SUMS`, el análisis
pareado, el modelo mixto y la métrica diagnóstica no cambian. `REPORT.md` no se edita porque `data/` es de solo
lectura; este archivo va junto a él y prevalece sobre él en los puntos que trata.

## 1. La regla de `assessment_rubric` no está escrita en ningún *prompt*

**Dice** (§3): «Esa restricción está en las reglas de `node-v1` y en su validador, no en los bloques de contrato; es
una de las diferencias que la §13.4 declara.»

**Dice** (§5): «el único error *one-shot* restante corresponde a una regla que solo los *prompts* de
esqueleto-primero escriben.»

**Debe decir:** la restricción que incumplen los 10 primeros intentos *one-shot* fallidos (`assessment_rubric` debe
ser `null` o una rúbrica completa, con `question_prompt` no vacío y entre 2 y 5 opciones) es del contrato que
comparten los dos brazos: el modelo `EducationalArtifact` (`src/shared/models/artifact_models.py`) y el JSON Schema
de `LearningPathBundle` (`assessment_rubric: anyOf [AssessmentRubric, null]`). El brazo esqueleto-primero valida
cada artefacto con ese mismo modelo (`NodeArtifactsPayload.artifacts: List[EducationalArtifact]`). Ningún *prompt*
la escribe como regla:

- la regla 6 de `node-v1` solo pide, para `FORMATIVE_ASSESSMENT`, entre 2 y 5 opciones y exactamente una correcta;
  no dice qué hacer con la rúbrica en los demás tipos;
- los bloques `CONTRATO DE SALIDA` de `node-v1` y `bundle-v2` muestran `assessment_rubric` con la misma forma;
- los ejemplos *few-shot* de los dos brazos omiten la rúbrica en los artefactos que no son de evaluación.

Así que este error **no** corresponde a una de las diferencias declaradas en la §13.4 del protocolo. Con la
información disponible no se sabe por qué el brazo esqueleto-primero no lo cometió (36/36 en primera pasada); una
explicación posible, no comprobada, es que genera los artefactos de un nodo por llamada con los tipos ya fijados por
el esqueleto.

## 2. Atribución de la diferencia de la adenda B al *prompt*

**Dice** (§5): «La mayor parte de la diferencia medida en `E-26` (36/36 frente a 1/36) se debía a la información del
*prompt*, no al flujo.»

**Debe decir:** con los mismos objetivos y el mismo brazo esqueleto-primero, la primera pasada *one-shot* pasó de
1/36 con `bundle-v1` (adenda B) a 26/36 con `bundle-v2` (adenda C), y los errores de enumerados de 207 a 0. Es una
comparación entre corridas de días distintos, descriptiva y sin intervalo, compatible con que la mayor parte de la
diferencia de `E-26` se debiera a la información del *prompt*. Dentro de la adenda C, con paridad de contrato, la
diferencia de primera pasada en favor de esqueleto-primero (36/36 frente a 26/36) no se confirmó con la regla
registrada.

## 3. Costo: «no se detectó diferencia», no «equivalente»

El informe no lo afirma, pero se precisa para quien lo cite: el intervalo de `HC2` incluye el cero y no se hizo una
prueba de equivalencia, así que la redacción correcta es que no se detectó diferencia de costo por camino entre los
flujos, no que el costo sea equivalente o igual.
