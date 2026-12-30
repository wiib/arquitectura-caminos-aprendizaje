# Análisis de la revisión con expertos (E1 y E3)

Análisis de la §6 del [protocolo de revisión breve con expertos](../../../thesis/EXPERT_REVIEW_PROTOCOL.md) v1.0 con las
respuestas de `E1` y `E3`
([`expert_review_respuestas_2026-11-16`](../expert_review_respuestas_2026-11-16/README.md)) y el material de
[`expert_review_2026-11-15`](../expert_review_2026-11-15/README.md).

**Estado: provisional hasta el corte de `E2` (2026-12-03, 23:59, hora de Ecuador).** Se ejecutó el 2026-12-03 por la
tarde, antes del corte, para enviar ese día el manuscrito al reporte antiplagio (protocolo §11, fila del 2026-12-03).
Si `E2` envía el formulario antes del corte, este análisis se reemplaza por uno con los tres expertos en un directorio
nuevo. Si no, queda como definitivo y no se vuelve a ejecutar.

| Carpeta | Contenido |
| :--- | :--- |
| `conversion/` | `expert_review_forms.py convert --e1 --e3`: `respuestas.csv` (92 filas), `perfil.csv` (perfil y preguntas del cierre) y `manifest.json`. |
| `codificacion/` | `expert_review.py coding-sheet`: los 12 comentarios (`comentarios.csv`) y las hojas `codificacion_A.csv` y `codificacion_B.csv`, que cada autor llena por separado, y `codificacion_conciliada.csv` (§6, punto 8). |
| `analisis/` | `expert_review.py analyze` con las hojas de codificación: `analisis.json`, `errores_por_clasificar.csv` y `manifest.json`. |

Comandos, desde `prototypes/reference_implementation`:

```bash
R=../../data/results/expert_review_respuestas_2026-11-16
D=../../data/results/expert_review_analisis_2026-12-03
M=../../data/results/expert_review_2026-11-15
../../.venv/bin/python scripts/expert_review_forms.py convert --review-dir $M --e1 $R/E1.csv --e3 $R/E3.csv --output-dir $D/conversion
../../.venv/bin/python scripts/expert_review.py coding-sheet --review-dir $M --responses $D/conversion/respuestas.csv \
    --notas $R/notas_demostracion.csv --perfil $D/conversion/perfil.csv --output-dir $D/codificacion
../../.venv/bin/python scripts/expert_review.py analyze --review-dir $M --responses $D/conversion/respuestas.csv \
    --portal $R/portal.csv --notas $R/notas_demostracion.csv --perfil $D/conversion/perfil.csv \
    --codificacion-a $D/codificacion/codificacion_A.csv --codificacion-b $D/codificacion/codificacion_B.csv \
    --codificacion-conciliada $D/codificacion/codificacion_conciliada.csv --output-dir $D/analisis
```

- `E2` cuenta como invitado sin respuesta y no se imputa (protocolo §11, fila del 2026-12-02). En `analisis.json`
  aparece con `n = 0` y valores nulos, y el acuerdo informado es el del par `E1`–`E3`.
- Los `manifest.json` de `codificacion/` y `analisis/` marcan `dirty: true` porque sus entradas (`conversion/` y las hojas
  de codificación) aún no estaban en git al ejecutarse; las entradas quedan identificadas por su SHA-256.
- Resultado principal: indicador de RNF-10 = 4,7778 (alineación 4,75; gradación 4,8333; claridad 4,75), frente a 4,0,
  sin intervalo ni veredicto. SUS: `E1` 87,5 y `E3` 95,0.
- Codificación (§6, punto 8): `A` la llenó el autor y `B` el compañero, por separado, en OnlyOffice; a las dos se les quitó
  la marca de orden de bytes (BOM) antes del análisis, sin cambiar ningún valor. Coincidieron en 8 de 12 comentarios
  (2 con categoría distinta: `E1-CIERRE-c5` y `E1-F1-2.6`; 2 con gravedad distinta: `E1-OBS-3` y `E3-OBS-1`). La
  conciliación (2026-12-03, autor y compañero) eligió en los cuatro la codificación de `B`: `ALINEACION`, `CLARIDAD` y
  `LEVE` en las dos notas. Resultado: 0 graves, 3 moderados, 9 leves; ningún comentario de error de contenido.
- Clasificación del error observado (§6, punto 5; `E1`, `F1`, «quitar el de dolar»): **no confirmado**, coherente con su
  codificación como claridad (2026-12-03): según los autores, `E1` proponía quitar la preposición «de» en «1/3 de
  dólar» del enunciado («Dos envases iguales y un cargo de 1/3 de dólar cuestan en total 5/3 de dólar»), una sugerencia
  de redacción y no un error de contenido (el ítem 2.6 pregunta por errores «de contenido o de redacción»). `errores_por_clasificar.csv` queda con la columna vacía, como la escribe el
  programa; la clasificación vale desde este README.
