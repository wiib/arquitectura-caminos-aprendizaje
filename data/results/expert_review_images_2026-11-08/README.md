# Imágenes de la revisión con expertos — 2026-11-08

Cuatro imágenes para el bloque de medios del [protocolo de revisión con expertos](../../../thesis/EXPERT_REVIEW_PROTOCOL.md)
(v0.3, borrador). Cada una es el **primer intento** a partir de una descripción escrita por un modelo de texto. No se
descartó ni se regeneró ninguna.

## Corrida

- **Comando** (desde la raíz del repositorio):
  `OPENAI_IMAGE_MODEL=gpt-image-2.5-sunburst .venv/bin/python prototypes/reference_implementation/scripts/build_expert_review_images.py --execute --spend-cap-usd 0.10 --output-dir data/results/expert_review_images_2026-11-08`
- **Modelo:** `gpt-image-2.5-sunburst`, 1024×1024, `quality=low`, prompt `image-v1`.
- **Selección:** semilla 20261105, aplicada por el programa sobre el banco
  [`model_selection_2026-11-03`](../model_selection_2026-11-03/README.md): un espacio de GPT6 Luna y tres de DeepSeek
  (`deepseek-flash`), de Matemática, en objetivos distintos.
- **Código:** commit `f83c5af` con cambios sin confirmar (`dirty: true`). El manifiesto guarda la huella SHA-256 del
  programa, del prompt y del adaptador.
- **Resultado:** 4 de 4 generadas en el primer intento. Costo estimado USD 0,026245 (entre 0,00651 y 0,00662 por imagen)
  y entre 11,0 y 12,4 s por imagen.

## Limitaciones

- GPT6 Luna solo escribió 3 espacios `MEDIA` en sus 36 caminos, y 2 son de Matemática y del mismo concepto. Por eso tres
  descripciones son de DeepSeek, otro finalista que superó `SM-G2`. Estas imágenes no representan todas las que produciría
  el sistema.
- `quality=low` usó 196 tokens de imagen por archivo; el cribado `E-17` registró 439 con el mismo modelo y tamaño. El
  cribado no conservó su valor de `quality`, así que su 22/25 no describe este ajuste.
- El prompt prohíbe texto y números dentro de la imagen. Una descripción que los pida (por ejemplo, una pesa de 3 kg) no
  puede cumplirse por completo.

`manifest.json` indica el modelo de origen de cada imagen y no se muestra a los expertos.

Estos datos son evidencia: no se editan. Las corridas posteriores van a directorios nuevos.
