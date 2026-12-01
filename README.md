# Arquitectura de dos niveles para caminos de aprendizaje STEM

Material de respaldo del trabajo de titulación *Arquitectura de software para la generación de caminos de
aprendizaje adaptativos STEM con modelos de lenguaje y operación offline-first*, de Sebastián Mauricio Cáez Sigüenza y
Kevin Sebastián Orellana Matute, dirigido por Ana Gabriela Núñez Ávila (Carrera de Computación, Facultad de
Ingeniería, Universidad de Cuenca, 2026).

El sistema genera en la nube, con modelos de lenguaje, caminos de aprendizaje de Matemática y Ciencias Naturales para
Educación General Básica Superior (8.º a 10.º). El docente revisa y aprueba cada camino antes de publicarlo, y el
estudiante lo recorre en un teléfono Android sin conexión, con un motor de adaptación local y retroalimentación de
plantillas que el docente aprobó.

## Contenido

| Carpeta | Qué contiene |
| :--- | :--- |
| [`docs/`](docs/00_architecture_description.md) | Descripción arquitectónica según ISO/IEC/IEEE 42010: requisitos, interesados y preocupaciones, puntos de vista, modelo de datos, contratos con los modelos, motor de adaptación, vistas C4, matriz de trazabilidad, decisiones (ADR) y autoevaluación frente a la norma. |
| [`prototypes/reference_implementation/`](prototypes/reference_implementation/README.md) | Servicio en la nube (FastAPI), motor de adaptación, esquemas JSON y modelos Pydantic, programas de evaluación y análisis, y sus pruebas. |
| [`prototypes/teacher_web_portal/`](prototypes/teacher_web_portal/README.md) | Portal web docente (React 18, TypeScript y Vite). |
| [`prototypes/edge_feedback_prototype/`](prototypes/edge_feedback_prototype/README.md) | Aplicación Android del estudiante y de medición en el teléfono (`llama.cpp` y LiteRT-LM). |
| [`prototypes/llm_bench_collector/`](prototypes/llm_bench_collector/README.md) | Aplicación Android del cribado de modelos pequeños en emuladores. |
| [`thesis/`](thesis/) | Protocolos de evaluación (comparación de flujos con sus adendas, selección de modelos, viabilidad en el teléfono, reformulación por el servidor, revisión con expertos, revisión externa de la arquitectura y síntesis de voz, esta última fuera del alcance final de la tesis), instrumentos de las revisiones y, en [`thesis/prompts/`](thesis/prompts/), el texto de los *prompts* que reproduce el anexo A de la tesis. |
| [`data/results/`](data/results/) | Datos de las tablas y figuras de resultados de la tesis, cada carpeta con su README. |

## Reproducción

El entorno probado es Python 3.14.8 (basta Python 3.10 o superior) y Node 24.22.0. Los comandos se ejecutan desde la
raíz del repositorio salvo que se indique otra carpeta.

```bash
# Servicio y programas de análisis
python3 -m venv .venv
cd prototypes/reference_implementation
../../.venv/bin/pip install -e '.[eval,analysis]'
cd ../..
.venv/bin/python -m pytest prototypes/reference_implementation

# Portal docente
cd prototypes/teacher_web_portal
npm ci
npm test
npm run typecheck
npm run build
```

Las pruebas no llaman a ningún proveedor de modelos: usan clientes simulados y directorios temporales. Las de la
selección de modelos necesitan que el catálogo registre los tres finalistas; sin un `.env`, bastan valores ficticios:

```bash
export DEEPSEEK_API_KEY=prueba DEEPSEEK_MODEL=deepseek-flash
export OPENAI_API_KEY=prueba OPENAI_MODEL=gpt-6-luna \
       OPENAI_INPUT_COST_PER_MILLION_USD=1 OPENAI_OUTPUT_COST_PER_MILLION_USD=1
export GEMINI_API_KEY=prueba GEMINI_MODEL=gemini-3.8-flash \
       GEMINI_INPUT_COST_PER_MILLION_USD=1 GEMINI_OUTPUT_COST_PER_MILLION_USD=1
```

Con ellas, la suite del servicio recolecta 1 678 pruebas, sin fallas; las doce de `test_review_site_export.py` se
omiten porque necesitan el historial del repositorio de desarrollo. Para una
prueba manual con modelos reales, copie `prototypes/reference_implementation/.env.example` a `.env` en la misma
carpeta, complete sus claves y levante el servicio y el portal:

```bash
cd prototypes/reference_implementation
../../.venv/bin/uvicorn src.cloud_generation_service.main:app --port 8000

cd prototypes/teacher_web_portal
npm run dev   # redirige /api a http://localhost:8000
```

La aplicación Android se compila con `prototypes/edge_feedback_prototype/android/gradlew`. Por defecto compila
`llama.cpp` para `armv8.2-a+dotprod+fp16`; `-PedgeCpu=armv80` genera binarios sin producto punto para procesadores
ARMv8.0. Su README describe las pruebas unitarias (`./gradlew test`), las de los programas de `android/tools/` y las
mediciones en teléfonos físicos con pruebas instrumentadas (`adb shell am instrument`).

### Datos

Las carpetas de `data/results/` son evidencia: no se editan, y una ejecución nueva se escribe en una carpeta nueva con
fecha. Las ejecuciones principales en la nube traen un archivo `SHA256SUMS` que se comprueba con
`sha256sum -c SHA256SUMS` dentro de cada carpeta. El anexo D de la tesis indica, para cada tabla y figura, la carpeta de
datos y el programa que la produce.

Hay tres límites conocidos:

- Los *commits* que citan los manifiestos y la tesis (por ejemplo, `cec8273`) son del repositorio de desarrollo, que no
  es público. Este repositorio reúne el estado del código y de la documentación a la fecha de su publicación.
- La comparación principal de flujos se ejecutó con cambios sin confirmar sobre `cec8273`, así que su generación no se
  puede repetir bit a bit; su análisis sí.
- Algunos manifiestos guardan rutas absolutas del equipo donde se recolectaron los datos. Los programas de análisis
  las resuelven de forma relativa a la raíz del repositorio.

## Qué no incluye

El manuscrito de la tesis, las respuestas de los expertos y de la revisión externa de la arquitectura, las ejecuciones
exploratorias que la tesis no informa y los documentos internos de trabajo del equipo. Los enlaces a esos documentos
se conservan como texto.

## Licencias

El código se publica con la [licencia MIT](LICENSE). La documentación, los protocolos, los instrumentos, los *prompts*
y los datos se publican con la licencia [Creative Commons Atribución 4.0 Internacional](LICENSE-CC-BY-4.0.md).

## Cómo citar

Cáez Sigüenza, S. M. y Orellana Matute, K. S. (2026). *Arquitectura de software para la generación de caminos de
aprendizaje adaptativos STEM con modelos de lenguaje y operación offline-first* [Trabajo de titulación, Universidad de
Cuenca]. Material de respaldo:
https://github.com/wiib/arquitectura-caminos-aprendizaje
