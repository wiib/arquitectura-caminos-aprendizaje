# Tokens de entrada y de salida por flujo en el análisis de sensibilidad (2026-12-28)

- **Pregunta:** en el análisis de sensibilidad con la misma lista de valores en ambos flujos (`E-31`), esqueleto-primero
  usó casi el doble de *tokens* que *one-shot* sin una diferencia detectable de costo por camino. ¿El consumo
  adicional es de entrada o de salida? La respuesta respalda una frase de la sección 7.4 del manuscrito.
- **Entrada (solo lectura):** los 36 pares de
  [`ab_luna_paridad_2026-12-04_paired_selection.json`](../ab_luna_paridad_2026-12-04_paired_selection.json)
  (SHA-256 `3fc55bb0d10d1149fe18ede7bfefed4f398bd118ff8bf724476aba33a0a82805`) y el bloque `comparison` de sus
  `results.json` en [`ab_luna_paridad_2026-12-04/`](../ab_luna_paridad_2026-12-04/REPORT.md). No se modificó ningún
  archivo existente.
- **Método:** [`tokens_entrada_salida.py`](tokens_entrada_salida.py), ejecutado con Python 3.12.7:
  `python -I tokens_entrada_salida.py <raíz del repositorio> > salida.txt`. Medianas de los 36 caminos de cada flujo,
  como las de `REPORT.md`; conteos por par.

## Comprobación

El script reproduce las medianas de *tokens* por flujo de `REPORT.md` (18 963 y 9 317). El costo que imprime es
`cost_usd`, con descuento por caché; las medianas sin descuento de `REPORT.md` (USD 0,003902 y 0,003339) no se
recalculan aquí.

## Resultado

| Mediana por camino | Esqueleto-primero | *One-shot* |
| :--- | ---: | ---: |
| *Tokens* totales | 18 963 | 9 317 |
| *Tokens* de entrada | 13 622 | 3 426 |
| *Tokens* de salida | 4 873,5 | 6 057 |

- En esqueleto-primero, la mediana de la proporción de *tokens* de entrada por camino fue de 0,742.
- Esqueleto-primero usó más *tokens* de entrada en 35 de los 36 pares y menos de salida en 28 de los 36.

La salida completa está en [`salida.txt`](salida.txt).

## Lectura y límites

El consumo adicional de esqueleto-primero fue sobre todo de entrada: cada llamada por nodo vuelve a enviar el
esqueleto y el estado de continuidad. Es una descripción de una sola ejecución con GPT6 Luna, sin intervalo ni
prueba; no explica por sí sola por qué el costo por camino no difirió, aunque es compatible con que la entrada tenga
una tarifa menor que la salida. No se comprobó con DeepSeek ni en las demás ejecuciones.
