# Arquitectura de dos niveles para caminos de aprendizaje STEM

Material de respaldo del trabajo de titulación *Arquitectura de software para la generación de caminos de aprendizaje
adaptativos STEM con modelos de lenguaje y operación offline-first*, de Sebastián Mauricio Cáez Sigüenza y Kevin
Sebastián Orellana Matute, dirigido por Ana Gabriela Núñez Ávila (Carrera de Computación, Facultad de Ingeniería,
Universidad de Cuenca, 2026).

El sistema genera en la nube caminos de aprendizaje de Matemática y Ciencias Naturales para Educación General Básica
Superior (8.º a 10.º). Cada camino pasa por revisión y aprobación docente antes de distribuirse a teléfonos Android,
donde el estudiante trabaja sin conexión con un motor de adaptación local y retroalimentación basada en plantillas
validadas.

---

## Guía rápida para revisores

| Si busca revisar… | Dónde está |
| :--- | :--- |
| **Descripción arquitectónica (ISO/IEC/IEEE 42010)** | [`docs/00_architecture_description.md`](docs/00_architecture_description.md) |
| **Requisitos (RF-01 a RF-30 y RNF-01 a RNF-17)** | [`docs/01_requirements/`](docs/01_requirements/) |
| **Vistas C4 y realización del prototipo** | [`docs/06_views/`](docs/06_views/) |
| **Decisiones arquitectónicas (ADR-001 a ADR-024)** | [`docs/08_adrs/`](docs/08_adrs/) |
| **Matriz de trazabilidad (RTM)** | [`docs/07_traceability/01_requirement_traceability_matrix.md`](docs/07_traceability/01_requirement_traceability_matrix.md) |
| **Evaluación arquitectónica, privacidad y continuidad offline** | [`docs/09_evaluation/`](docs/09_evaluation/) |
| **Contratos JSON Schema e instrucciones de sistema (Anexo A)** | [`docs/04_llm_contracts/`](docs/04_llm_contracts/) y [`thesis/prompts/`](thesis/prompts/) |
| **Protocolos e instrumentos de evaluación (Anexos B, C y D)** | [`thesis/`](thesis/) |
| **Datos de todas las tablas y figuras del Capítulo 6** | [`data/results/`](data/results/) |
| **Servicio en la nube, motor de adaptación y scripts de análisis** | [`prototypes/reference_implementation/`](prototypes/reference_implementation/README.md) |
| **Portal web docente (React + TypeScript)** | [`prototypes/teacher_web_portal/`](prototypes/teacher_web_portal/README.md) |
| **App Android del estudiante y medición en el borde** | [`prototypes/edge_feedback_prototype/`](prototypes/edge_feedback_prototype/README.md) |
| **App Android del cribado en emuladores** | [`prototypes/llm_bench_collector/`](prototypes/llm_bench_collector/README.md) |

---

## Reproducción rápida

Requisitos probados: **Python 3.10+** (probado en 3.14.8) y **Node 18+** (probado en 24.22.0). Todos los comandos se
ejecutan desde la raíz del repositorio salvo indicación contraria.

### 1. Servicio en la nube, motor de adaptación y scripts (Python)

```bash
python3 -m venv .venv
cd prototypes/reference_implementation
../../.venv/bin/pip install -e '.[eval,analysis]'
cd ../..

# Variables ficticias para las pruebas de catálogo (no se realiza ninguna llamada real a APIs)
export DEEPSEEK_API_KEY=prueba DEEPSEEK_MODEL=deepseek-flash
export OPENAI_API_KEY=prueba OPENAI_MODEL=gpt-6-luna \
       OPENAI_INPUT_COST_PER_MILLION_USD=1 OPENAI_OUTPUT_COST_PER_MILLION_USD=1
export GEMINI_API_KEY=prueba GEMINI_MODEL=gemini-3.8-flash \
       GEMINI_INPUT_COST_PER_MILLION_USD=1 GEMINI_OUTPUT_COST_PER_MILLION_USD=1

.venv/bin/python -m pytest prototypes/reference_implementation
```

La suite recolecta **1 795 pruebas** sin llamadas externas ni fallas. Trece se omiten automáticamente en este
repositorio (doce en `test_review_site_export.py` y una en `test_architecture_review_responses.py`) porque consultan
*commits* históricos del repositorio interno de desarrollo.

### 2. Portal web docente (React + TypeScript)

```bash
cd prototypes/teacher_web_portal
npm ci
npm test
npm run typecheck
npm run build
```

### 3. Ejecución manual local (servicio + portal)

Para probar el sistema con claves reales, copie `prototypes/reference_implementation/.env.example` a `.env` en esa
misma carpeta, complete las credenciales y ejecute en dos terminales:

```bash
# Terminal 1 — API en http://localhost:8000
cd prototypes/reference_implementation
../../.venv/bin/uvicorn src.cloud_generation_service.main:app --port 8000

# Terminal 2 — Portal web (redirige /api al puerto 8000)
cd prototypes/teacher_web_portal
npm run dev
```

### 4. Aplicación Android

Se compila con `prototypes/edge_feedback_prototype/android/gradlew` (`armv8.2-a+dotprod+fp16` por defecto;
`-PedgeCpu=armv80` para procesadores ARMv8.0). Las pruebas unitarias (`./gradlew test`), los scripts de
`android/tools/` y las pruebas instrumentadas en teléfonos físicos se detallan en
[`prototypes/edge_feedback_prototype/android/README.md`](prototypes/edge_feedback_prototype/android/README.md).

---

## Datos y notas de reproducibilidad

El **Anexo D** del manuscrito mapea cada tabla y figura de resultados a su carpeta en [`data/results/`](data/results/)
y al programa de análisis que la reproduce. Las carpetas principales incluyen archivos `SHA256SUMS` y un `README.md`
propio.

Tres aclaraciones prácticas para quien reproduzca los análisis:

1. **Referencias a *commits*:** los hashes citados en manifiestos y en el manuscrito (p. ej., `cec8273`, `f13eeea`)
   pertenecen al repositorio privado de desarrollo; este repositorio público reúne en un único *commit* el estado final
   entregado con la tesis.
2. **Comparación principal (`ab_2026-10-22`):** se ejecutó sobre `cec8273` con cambios locales sin confirmar, por lo que
   su generación no es repetible bit a bit, aunque su análisis sí es completamente reproducible.
3. **Rutas en manifiestos:** algunos manifiestos conservan rutas locales del equipo donde se recolectaron los datos;
   los programas de análisis las resuelven de forma relativa a la raíz del repositorio.

---

## Qué no incluye este repositorio

- El manuscrito de la tesis.
- Datos personales de participantes (nombres, correos electrónicos, listas de invitados y tablas de correspondencia).
  Las respuestas de la revisión con expertos y de la revisión externa de la arquitectura sí se incluyen en
  [`data/results/`](data/results/), en formato seudonimizado (`E1`/`E3`, `EA1`–`EA3`).
- Documentos internos de trabajo (`PLAN-*`, `FINDINGS-*`, borradores) y ejecuciones de humo o exploratorias no
  informadas en la tesis. Los enlaces a esos documentos internos se conservan como texto plano.

---

## Licencias

- **Código fuente:** [Licencia MIT](LICENSE).
- **Documentación, protocolos, instrumentos, instrucciones y datos:**
  [Creative Commons Atribución 4.0 Internacional](LICENSE-CC-BY-4.0.md).

## Cómo citar

Cáez Sigüenza, S. M. y Orellana Matute, K. S. (2026). *Arquitectura de software para la generación de caminos de
aprendizaje adaptativos STEM con modelos de lenguaje y operación offline-first* [Trabajo de titulación, Universidad de
Cuenca]. Material de respaldo: https://github.com/wiib/arquitectura-caminos-aprendizaje
