# Material de la revisión con expertos (2026-11-15)

Material real del [protocolo de revisión breve con expertos](../../../thesis/EXPERT_REVIEW_PROTOCOL.md) v1.0, congelado el
2026-11-15. Se construyó una sola vez, después de congelar, y no se edita. Las respuestas y el análisis van en
directorios nuevos.

```bash
cd prototypes/reference_implementation
../../.venv/bin/python scripts/expert_review.py build \
  --showcase ../../data/results/expert_review_showcase_2026-11-11_video \
  --output-dir ../../data/results/expert_review_2026-11-15
```

| Archivo | Contenido |
| :--- | :--- |
| `material.json` | Lo que ven los expertos: 6 mapas, 2 fichas, 2 imágenes, 1 video y la tarea del recorrido. No nombra el modelo ni el proveedor. |
| `orden.json` | Orden de presentación de `E1` y `E2`; el de `E2` es el inverso en mapas y fichas. |
| `imagenes/` | Las dos imágenes del camino de demostración, que el formulario muestra en miniatura. |
| `plantilla_respuestas.csv`, `plantilla_portal.csv`, `notas_demostracion.csv` | Plantillas de respuestas, de pasos del recorrido y de notas del observador. |
| `manifest.json` | Procedencia para el equipo: semilla, repetición y SHA-256 de cada camino fuente, artefactos de cada ficha y objetivo de la tarea. |

- **Semilla de la selección:** 20261105 (§4.1 del protocolo). Los mapas usan, en cada objetivo, la repetición que puntuó
  el juez (`judge_2026-11-04`); el material de los ensayos usó otra repetición en los seis objetivos.
- **Código:** commit `9c94c07`. El manifiesto marca `dirty: true` porque el directorio de salida, aún sin registrar, ya
  existía cuando se consultó el estado del repositorio; el árbol de trabajo estaba limpio antes de construir.
- Nadie leyó las fichas seleccionadas antes de construir; al construir solo se comprobaron conteos y procedencia.
