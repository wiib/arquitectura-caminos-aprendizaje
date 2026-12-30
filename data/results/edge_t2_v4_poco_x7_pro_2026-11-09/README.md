# Humo de `T2` con la instrucción v4 en el POCO X7 Pro (2026-11-09)

Corrida de **diagnóstico**: no entra en la muestra (`VR4`). Sin el presupuesto de 8 s. Se sigue el plan de humo de `T2`
en otros teléfonos (`PLAN-t2-telefonos.md`, F1–F2) y se compara con la corrida del HONOR X7b
([`edge_t2_v4_honor_x7b_2026-11-08`](../edge_t2_v4_honor_x7b_2026-11-08/README.md)).

| Campo | Valor |
| :--- | :--- |
| Teléfono | Xiaomi POCO X7 Pro `2412DPC0AG` (MT6899, Android 16, API 36), 11 584 MB de `MemTotal`, `asimddp` en los 8 núcleos (`ficha.txt`) |
| APK | `apk_armv82` de `feature/slm-prompt-correccion` en `d9f1ecb`, la misma de la v8 en este teléfono (`prompt_correccion_v8_poco_x7_pro_20261109`) |
| Instrucción | `t2_reformulacion_v4_borrador`, pendiente de aprobación del autor |
| Modelos | `Ternary-Bonsai-2-2B-Q2_0.gguf`, `gemma-4-E2B-it.litertlm` (CPU) y `Ternary-Bonsai-2-4B-PQ2_0.gguf`, con los SHA-256 comprobados en el teléfono (`comprobacion.txt`) |
| Calibración | La que guardó la v8: Bonsai 2B `tg 6h@todos p0 · pp 6h@todos`, Gemma hilos por defecto y Bonsai 2 4B `tg 6h@todos p50 · pp 6h@todos` |
| Bundle | `data/results/node_v5_smoke_2026-11-07/math-inequalities-q-9no/run_1/openai__gpt-6-luna/bundle_skeleton_first.json` tal como está en git (LF), SHA-256 `42d0c975e840660dce2db158dc128c0925e22da5c6d83b82183711d8c1dbce19`, copiado como `files/bundle_node_v5.json`. En un checkout de Windows con `core.autocrlf` el archivo tiene CRLF y otro SHA-256, así que se subió el contenido de `git show`. |
| Semillas | Las de siempre: 42 + caso en el camino y 42 en los ejercicios |
| Enfriamiento | Antes de cada prueba, la batería a 29,0 °C o menos (`dumpsys battery`) |

Comandos por configuración (`m` = `Bonsai-2-2B-Q2_0`, `gemma`, `Bonsai-2-4B`):

```bash
adb shell am instrument -w -e bundle bundle_node_v5.json -e modelo $m -e presupuesto no -e class ec.edu.ucuenca.tesis.edge.OnDeviceInferenceTest#bundleFeedbackSmoke ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
adb shell am instrument -w -e n 10 -e modelo $m -e presupuesto no -e class ec.edu.ucuenca.tesis.edge.OnDeviceInferenceTest#exerciseFeedbackSmoke ec.edu.ucuenca.tesis.edge.test/androidx.test.runner.AndroidJUnitRunner
```

## Archivos

| Configuración | Camino (11 casos) | Ejercicios (10 casos) |
| :--- | :--- | :--- |
| Bonsai 2 2B `Q2_0`, CPU | `edge_bench_bundle_20261109_104422.csv` | `edge_bench_ejercicios_20261109_104509.csv` |
| Gemma 4 E2B, CPU | `edge_bench_bundle_20261109_110109.csv` | `edge_bench_ejercicios_20261109_110232.csv` |
| Bonsai 2 4B `PQ2_0`, CPU | `edge_bench_bundle_20261109_110852.csv` | `edge_bench_ejercicios_20261109_111809.csv` |

Además: `ficha.txt`, `comprobacion.txt`, `registro.txt`, la salida y el logcat de cada prueba (`<prueba>_<modelo>.txt`
y `.logcat.txt`), `SHA256SUMS` (CSV) y `MANIFEST.csv` (todos los archivos).

## Resultados

Tiempo total = `timestamp_fin − timestamp_inicio` de cada fila. Las seis pruebas terminaron con `OK`, con 21 filas por
configuración, `version_prompt = t2_reformulacion_v4_borrador`, backend CPU, `timeout = false` y el estado térmico en
`NONE`.

| Medida (21 casos) | Bonsai 2 2B `Q2_0` | Gemma 4 E2B, CPU | Bonsai 2 4B `PQ2_0` | X7b: Bonsai 2 2B `PQ2_0` | X7b: Gemma, CPU |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Pasan los guardrails | 12 | 16 | 13 | 13 | 16 |
| Rechazos | R-GD01 7, R-GD02 1, R-GD03 1 | R-GD02 2, R-GD03 2, R-GD04 1 | R-GD02 5, R-GD03 2, R-GD04 1 | R-GD01 6, R-GD02 1, R-GD03 1 | R-GD02 2, R-GD03 2, R-GD04 1 |
| Tiempo total, mín.–máx. (ms) | 2 773 – 6 919 | 6 312 – 7 980 | 6 849 – 15 080 | 11 207 – 28 321 | 22 967 – 33 738 |
| Mediana (ms) | 4 300 | 6 892 | 9 549 | — | — |
| Casos ≤ 8 s | **21** | **21** | 5 | 0 | 0 |
| Aprobados ante respuesta incorrecta | 10 | 10 | 9 | 12 | 10 |
| … que cambian el sentido (lectura del analista) | 3 | 1 (+1 dudoso) | 2 | 1 | 1 |
| `config_cpu` | `tg 6h@todos p0 · pp 6h@todos` | hilos por defecto | `tg 6h@todos p50 · pp 6h@todos` | `tg 4h@todos p50 · pp 4h@todos` | hilos por defecto |
| `temp_bateria_c` | 29,0 → 30,9 °C | 28,9 → 30,1 °C | 29,9 → 31,0 °C | — | — |

Las columnas del X7b son las de su §2e (`PLAN-t2-telefonos.md` F3). El recuento de «aprobados ante respuesta
incorrecta» del X7b es el del plan, que puede usar otro criterio que la columna de aquí (con el script de este análisis,
Bonsai del X7b da 11).

- **Gemma da exactamente los mismos 21 textos que en el X7b** (misma semilla, CPU, LiteRT-LM), aunque el X7b usa la
  compilación `armv80`. Como en `T1-H` entre el Realme 7 y el POCO, la calidad no cambia con el teléfono, y solo cambia la
  latencia: aquí todos los casos llegan en ≤ 8 s, contra ninguno en el X7b.
- **Bonsai 2B** usa aquí el archivo `Q2_0` y en el X7b el `PQ2_0` (T2T-D4), así que sus textos no se comparan uno a uno.
  Todos llegan en ≤ 8 s (mediana 4,3 s).
- **Bonsai 2 4B:** 5 de 21 en ≤ 8 s (mediana 9,5 s). No tiene referencia en el X7b.

**Lectura del analista** (sin rúbrica; criterio de la §2d: mensaje aprobado ante respuesta incorrecta que cambia el
sentido de la plantilla):

- Bonsai 2B:
  - «Observa que el coeficiente de x es positivo» (`art_02_02/opt_2`), cuando es negativo;
  - «Sigue el conjunto hacia el valor mayor» (`art_03_02/opt_3`), que convierte el error en instrucción;
  - «Tu representación es correcta» (`art_03_02/opt_4`), un elogio ante respuesta incorrecta que R-GD03 no detectó.
- Gemma:
  - «Dirige el conjunto hacia los valores mayores» (`art_03_02/opt_3`), el mismo caso que en el X7b;
  - dudoso: «seguir aplicando la integración» (`art_04_01/opt_3`), que lee «aplicación integrada» como integración.
  - Abre con «¡Hola!» 6 veces ante respuesta incorrecta, como en el X7b.
- Bonsai 2 4B:
  - «dirige el conjunto hacia los valores mayores» (`art_03_02/opt_3`);
  - «Multiplica 3 por el numerador y el denominador» (`corta_propiedad_distributiva/opt_both`), el error como
    instrucción.
