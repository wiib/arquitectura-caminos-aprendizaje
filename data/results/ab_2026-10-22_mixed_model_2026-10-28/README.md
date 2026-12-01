# Sensibilidad de `P1` con modelo mixto (A/B de Fase 4, 2026-10-28)

- **Fecha:** 2026-10-28.
- **Qué es:** el análisis de sensibilidad con modelo mixto que pre-registra `thesis/EVALUATION_PROTOCOL.md` §4.4
  («modelo mixto con intercepto aleatorio por objetivo… como análisis secundario, no como reemplazo del
  bootstrap»), que no se había ejecutado. Acción `V-01` de `thesis/PLAN-validity.md`.
- **Especificación:** fijada y commiteada antes de ajustar ningún modelo (`19172e0`); el modelo lineal sustituye
  al GLMM binomial frecuentista planeado porque `statsmodels` no lo ofrece (fila de desviación en el plan).
- **Código:** `prototypes/reference_implementation/scripts/analyze_mixed_model.py` (`7c2fd0d`), `statsmodels`
  0.15.0 (extra `analysis`), Python 3.14.8.
- **Datos:** los 34 pares de [`../ab_2026-10-22_paired_selection.json`](../ab_2026-10-22_paired_selection.json)
  (68 caminos, 12 objetivos), con `P1` recalculado por camino con la definición corregida (`D-16`). No se
  modificó ningún archivo de datos existente.

## Archivos

| Archivo | Conjunto | SHA-256 |
| :--- | :--- | :--- |
| `primary_34_pairs.json` | 34 pares, 12 objetivos | `67585a15…e049e962` |
| `sensitivity_30_pairs.json` | 30 pares, 10 objetivos (sin `science-carbon-cycle-10mo` ni `science-climate-10mo`) | `aba5f4dc…e1a7f8d6` |

## Resultados

Conteos de primera pasada: esqueleto-primero 22/34 y one-shot 7/34; en la sensibilidad, 18/30 y 7/30. Coinciden
con la [corrección de primera pasada](../ab_2026-10-22_first_pass_correction.md).

| Modelo | 34 pares | 30 pares |
| :--- | :--- | :--- |
| **Principal:** lineal mixto, efecto del brazo en probabilidad [IC 95 % de Wald] | **+0,441 [+0,244, +0,638]** | **+0,367 [+0,152, +0,581]** |
| Varianza del intercepto por objetivo / residual | 0,031 / 0,172 | 0,040 / 0,180 |
| **Secundario:** logístico mixto bayesiano, log-odds [media ± 1,96 DE] | +2,10 [+1,35, +2,86] | +1,73 [+0,94, +2,53] |
| Razón de odds [intervalo] | 8,19 [3,85, 17,44] | 5,65 [2,55, 12,54] |
| Convergencia y advertencias | Convergió; sin advertencias | Convergió; sin advertencias |

Comparación con el bootstrap del análisis principal (mediana de las diferencias por objetivo, IC 95 %):
+0,333 [+0,167, +0,833] con 34 pares y +0,333 [0,0, +0,667] con 30 pares.

## Lectura

- Con la regla de la §4.6, ninguno de los dos modelos incluye 0 en ninguno de los dos conjuntos. A diferencia del
  bootstrap, la sensibilidad sin los dos objetivos incompletos **no** depende de ellos para excluir 0 en el modelo
  mixto.
- Las dos técnicas estiman cosas distintas: el bootstrap, la **mediana** de las diferencias por objetivo (valores en
  tercios, muy discretos con 10–12 objetivos); el modelo lineal, la diferencia **media** en probabilidad, ajustada
  por objetivo. Con un diseño balanceado, el efecto lineal coincide con la diferencia bruta de proporciones
  (22/34 − 7/34 = 0,441).
- El protocolo fija el bootstrap como análisis principal; este resultado es de sensibilidad y no lo reemplaza.

## Limitaciones

- **Pocos conglomerados.** Con 10–12 objetivos, los IC de Wald del modelo lineal pueden ser demasiado estrechos.
- **Modelo lineal sobre un resultado 0/1.** Es un modelo de probabilidad lineal; el secundario logístico se agrega
  por eso.
- **Correlación dentro del par.** El modelo solo tiene intercepto por objetivo; no modela la correlación entre los
  dos brazos de una misma repetición.
- **Secundario débil.** En el ajuste bayesiano variacional, el logaritmo de la DE del intercepto quedó en ≈ 0,0003,
  prácticamente en su valor inicial: el ajuste no estimó la variación entre objetivos. Además no es reproducible
  bit a bit: una segunda ejecución con el mismo código cambió sus cifras desde la sexta cifra significativa, sin
  alterar ningún valor redondeado de esta tabla. El modelo principal sí se reprodujo de forma idéntica.
- Las limitaciones del A/B siguen vigentes (`E-13`): un solo modelo (`deepseek-flash`), árbol sucio en
  `cec8273`, política de reintentos fijada tras la primera pasada y 2 de 36 pares faltantes.

## Reproducción

Desde la raíz del repositorio, con el extra `analysis` instalado:

```bash
.venv/bin/python prototypes/reference_implementation/scripts/analyze_mixed_model.py \
    --selection data/results/ab_2026-10-22_paired_selection.json \
    --output data/results/ab_2026-10-22_mixed_model_2026-10-28/primary_34_pairs.json

.venv/bin/python prototypes/reference_implementation/scripts/analyze_mixed_model.py \
    --selection data/results/ab_2026-10-22_paired_selection.json \
    --exclude-objective science-carbon-cycle-10mo --exclude-objective science-climate-10mo \
    --output data/results/ab_2026-10-22_mixed_model_2026-10-28/sensitivity_30_pairs.json
```
