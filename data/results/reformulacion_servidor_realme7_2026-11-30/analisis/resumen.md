# Resumen de la reformulación en el servidor desde el teléfono

Protocolo: `thesis/SERVER_REFORMULATION_PROTOCOL.md v1.0`. Generado por `analizar_reformulacion_servidor.py`.

| Bloque | RS-P1 aceptadas | RS-P2 aceptadas en 8 s | RS-P3 total (mediana / p90 / máx, ms) | RS-S1 servidor (mediana / máx, ms) | Red y app (mediana, ms) | Plantilla máx (ms) | Costo (USD) |
| :--- | :--- | :--- | :--- | :--- | ---: | ---: | ---: |
| Semilla 42 | 43/45 (95.6 %; IC 95 % 85.2–98.8 %) | 42/45 (93.3 %; IC 95 % 82.1–97.7 %) | 3548.0 / 5706 / 9504 | 3400.0 / 9422 | 119.0 | 13 | 0.006805 |
| Semilla 28617 | 44/45 (97.8 %; IC 95 % 88.4–99.6 %) | 44/45 (97.8 %; IC 95 % 88.4–99.6 %) | 2948.0 / 4808 / 10026 | 2824.0 / 7508 | 121.0 | 11 | 0.007113 |
| Total | 87/90 (96.7 %; IC 95 % 90.7–98.9 %) | 86/90 (95.6 %; IC 95 % 89.1–98.3 %) | 3177.5 / 5382 / 10026 | 3093.0 / 9422 | 119.0 | 13 | 0.013918 |
| Sin el primer caso | 85/88 (96.6 %; IC 95 % 90.5–98.8 %) | 84/88 (95.5 %; IC 95 % 88.9–98.2 %) | 3177.5 / 5690 / 10026 | 3093.0 / 9422 | 119.0 | 13 | 0.013631 |

`RS-P2` alcanza 0,90 en ambas sesiones: **sí**.

Fallos (total): {'HTTP 503': 2, 'Red u otro: SocketTimeoutException': 1}.

Modelos: {'gpt-6-luna': 87}; niveles: {'CLOUD': 87}; palabras (mín–máx): [18, 39].
