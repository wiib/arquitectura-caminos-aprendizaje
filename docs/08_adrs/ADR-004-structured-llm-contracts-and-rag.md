# ADR-004: Validación Sintáctica Estricta, Bucle de Regeneración y Anclaje Curricular RAG

* **Estado:** Aceptado
* **Fecha:** 2026-09-16
* **Interesados:** Docente STEM, Evaluador Pedagógico, Arquitecto de Software, FinOps
* **Norma de Referencia:** ISO/IEC 42010 / ISO/IEC 25010 (Mantenibilidad y Calidad)

---

## Contexto
La integración de modelos de lenguaje comerciales en la nube (OpenAI GPT-4o, DeepSeek-V3/R1) para la generación automática de material didáctico STEM presenta dos desafíos técnicos y pedagógicos:
1. **No determinismo de formato:** Los LLMs pueden generar texto conversacional no estructurado, bloques rotos de markdown o propiedades JSON incompletas, lo que causaría excepciones no controladas al intentar construir el grafo del curso o cargarlo en SQLite.
2. **Alucinaciones curriculares y falta de rigor:** Los LLMs sin contexto verificado pueden generar problemas didácticos con unidades erróneas, conceptos fuera del nivel de Educación General Básica Superior o explicaciones incoherentes con el estándar educativo nacional.

## Decisión
Se decide implementar un pipeline de generación en la nube con tres salvaguardas arquitectónicas:
1. **Anclaje Curricular RAG (Retrieval-Augmented Generation):** El servicio recupera semánticamente desde una base de datos vectorial (`pgvector`) los estándares de aprendizaje y destrezas oficiales del currículo nacional de EGB Superior para el objetivo seleccionado, inyectándolos en el contexto del modelo.
2. **Few-Shot Prompting con Taxonomía de Bloom:** El prompt incorpora ejemplos canónicos clasificados estrictamente por los niveles cognitivos de Bloom (Recordar, Comprender, Aplicar, Analizar, Evaluar, Crear), obligando a que cada pregunta formativa incluya una respuesta correcta y tres distractores pedagógicamente justificados con su etiqueta de error conceptual (*misconception*).
3. **Capa de Validación Sintáctica Estricta y Bucle de Regeneración:** Toda respuesta del LLM es validada automáticamente contra el esquema `learning_path_bundle.json` (JSON Schema Draft 2020-12). Si la respuesta no es válida, se activa un bucle correctivo (máximo 3 reintentos) que retroalimenta al modelo con los errores sintácticos detectados para forzar la autocorrección antes de notificar al docente.

## Consecuencias
### Positivas
- **Robustez del Sistema:** Se garantiza que el 100% de los bundles empaquetados sean estructuralmente válidos y directamente interpretables por el cliente móvil (**RNF-11**).
- **Rigor Curricular STEM:** El anclaje RAG elimina la invención de contenidos y asegura la alineación con el nivel del estudiante (**RNF-10**, **RNF-12**).
- **Operabilidad Docente:** El profesor no requiere depurar formatos ni escribir prompts complejos; recibe un producto terminado y listo para su aprobación pedagógica (**RNF-09**).

### Negativas / Mitigaciones
- **Consumo Adicional de Tokens en Reintentos:** El bucle de regeneración puede consumir tokens extra si el modelo falla inicialmente. Se mitiga mediante Few-Shot estructurado con modo JSON forzado a nivel de API, lo que mantiene la tasa de acierto al primer intento por encima del 90%.

## Alternativas Descartadas

Registro retrospectivo (2026-10-26): estas alternativas se documentan después de la decisión, a partir del contexto y las consecuencias de este ADR, para cumplir la recomendación 5.8.1 de ISO/IEC/IEEE 42010:2011. No cambian la decisión.

- **Confiar en el formato de salida del modelo, sin validación de esquema**: descartada porque el no determinismo de formato causaría excepciones al construir el grafo o cargarlo en SQLite (Contexto, punto 1).
- **Generar sin anclaje curricular (sin RAG)**: descartada por el riesgo de contenidos fuera del nivel o incoherentes con el currículo nacional (Contexto, punto 2).
