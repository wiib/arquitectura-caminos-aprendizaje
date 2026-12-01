# Umbral mínimo de hardware (protocolo del teléfono v1.0, §5.2 y §5.3)

Generado por `tools/umbral_hardware.py`. No se transcribe a mano. Descriptivo y por teléfono (`EA-D4`).

## Procedencia

- fecha_utc: `2026-11-24T01:50:22Z`
- commit: `a1a3b6f3a51760490fab4c70cf959cf06aced669`
- analisis: `analisis_consolidado_con_gpu/analisis.json (SHA-256 b880c78206c940a1ff2b0c261c7d1e62b8bf0571f7b84d75413f3364321ddf2a)`
- perfil: `perfil_hardware/perfil_hardware.csv (SHA-256 4cc05e9cf64af0bbd109577eaa6bb19cfb41fc7b071653967b01c90067c89a6a)`
- umbrales: `umbrales_viabilidad.json (SHA-256 e21a0e5afe68025c311a65b4c78aa891783aeac6ed9637a7719df3d81798efb7, congelado (v1.0))`

## 1. Umbral de activación (RF-19)

- Celdas que activan el módulo: 0
- Resultado: ninguna celda activa el módulo: no hay modelo elegido (§5.2) ni umbral suficiente (§5.3); RF-19 deja el módulo desactivado en todos los teléfonos medidos.

## 2. Condiciones necesarias (cotas inferiores medidas; no garantizan la activación)

### CPU con llama.cpp

Regla: §5.3: si ninguna celda armv80 pasa EV-G3, el umbral de CPU queda en ARMv8.2 con dotprod (asimddp).

| Teléfono sin `asimddp` | Modelo | En ≤ 8 s | EV-G3 | Fija el umbral (≤ 6 GB) |
| :--- | :--- | ---: | :---: | :---: |
| Samsung Galaxy A21s (SM-A217M) | Qwen3-1.7B-Q4_0.gguf | 0/90 | no cumple | sí |
| Samsung Galaxy A21s (SM-A217M) | Ternary Bonsai 2 2B | 0/90 | no cumple | sí |
| HONOR X7b (CLK-LX3) | Qwen3-1.7B-Q4_0.gguf | 0/90 | no cumple | no (se reporta) |
| HONOR X7b (CLK-LX3) | Ternary Bonsai 2 2B | 0/90 | no cumple | no (se reporta) |

**Condición:** ARMv8.2 con dotprod (asimddp).

Con `asimddp` la condición no basta:

| Teléfono con `asimddp` | Modelo | En ≤ 8 s | EV-G3 | Aceptadas | EV-G5 | Activación |
| :--- | :--- | ---: | :---: | ---: | :---: | :---: |
| Samsung Galaxy Note 20 Ultra (SM-N985F) | Qwen3-1.7B-Q4_0.gguf | 90/90 | cumple | 23/90 | no cumple | no cumple |
| Samsung Galaxy Note 20 Ultra (SM-N985F) | Ternary Bonsai 2 2B | 43/90 | no cumple | 11/90 | no cumple | no cumple |

### CPU y GPU con LiteRT-LM

La §5.3 no fija una regla de CPU para LiteRT-LM; se informa EV-G3 por celda.

| Teléfono | Backend | En ≤ 8 s | EV-G3 | Aceptadas |
| :--- | :--- | ---: | :---: | ---: |
| Samsung Galaxy A21s (SM-A217M) | CPU | 0/90 | no cumple | 0/90 |
| Samsung Galaxy A21s (SM-A217M) | GPU | 0/90 | no cumple | 0/90 |
| Samsung Galaxy Note 20 Ultra (SM-N985F) | CPU | 0/90 | no cumple | 0/90 |
| Samsung Galaxy Note 20 Ultra (SM-N985F) | GPU | 31/90 | no cumple | 29/90 |
| HONOR X7b (CLK-LX3) | CPU | 0/90 | no cumple | 0/90 |
| HONOR X7b (CLK-LX3) | GPU | 0/90 | no cumple | 0/90 |

Alguna celda pasa `EV-G3`: no; no se deriva condición de CPU ni de GPU.

### RAM

Regla: RAM disponible al cargar ≥ RAM pico × 1,25 (VE-D5). RAM total: no aplicable: la regla usa el teléfono más pequeño donde la celda activó el módulo.

| Modelo | Runtime | Backend | Pico en el teléfono ≤ 6 GB (MB) | Disponible mínima por ese pico (MB) | Pico máximo de la muestra (MB) | Disponible mínima por el pico máximo (MB) |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: |
| Gemma 4 E2B | LiteRT-LM | CPU | 1 250 ¹ | 1 562 | 1 852 | 2 315 |
| Gemma 4 E2B | LiteRT-LM | GPU | 2 008 | 2 510 | 2 299 | 2 874 |
| Qwen3-1.7B-Q4_0.gguf | llama.cpp | CPU | 1 327 ¹ | 1 659 | 2 411 | 3 014 |
| Ternary Bonsai 2 2B | llama.cpp | CPU | 759 ¹ | 949 | 855 | 1 069 |

¹ En esa celda no hubo primer token en `T2`: la RAM pico no incluye la decodificación y subestima la necesaria.

### Almacenamiento

Regla: pesos + caché del runtime (EV-S8); el margen no se fijó en VE-D5.

| Modelo | Runtime | Backend | Pesos + caché (MB) |
| :--- | :--- | :--- | ---: |
| Gemma 4 E2B | LiteRT-LM | CPU | 2 474 |
| Gemma 4 E2B | LiteRT-LM | GPU | 2 468 |
| Qwen3-1.7B-Q4_0.gguf | llama.cpp | CPU | 1 008 |
| Ternary Bonsai 2 2B | llama.cpp | CPU | 521 |

### Android

Regla: versión mínima de Android con la que el runtime funcionó (EV-G1).

- LiteRT-LM: Android 12 (API 31) (la más baja de la muestra; no se probó por debajo)
- llama.cpp: Android 12 (API 31) (la más baja de la muestra; no se probó por debajo)

## 3. Puerta de diseño de la app frente a la muestra

Fuente: HardwareProfiler.kt (SlmThresholds.forModel), valores de ADR-003.

| Teléfono | Runtime | `MemTotal` (MB) | `asimddp` | La puerta de la app lo admite por RAM total | Cumple la condición de CPU | Alguna celda activa |
| :--- | :--- | ---: | :---: | :---: | :---: | :---: |
| Samsung Galaxy A21s (SM-A217M) | llama.cpp | 3 711 | no | sí | no | no |
| Samsung Galaxy A21s (SM-A217M) | LiteRT-LM | 3 711 | no | no | — | no |
| Samsung Galaxy Note 20 Ultra (SM-N985F) | llama.cpp | 7 444 | sí | sí | sí | no |
| Samsung Galaxy Note 20 Ultra (SM-N985F) | LiteRT-LM | 7 444 | sí | sí | — | no |
| HONOR X7b (CLK-LX3) | llama.cpp | 7 656 | no | sí | no | no |
| HONOR X7b (CLK-LX3) | LiteRT-LM | 7 656 | no | sí | — | no |

La puerta de la app usa la RAM disponible en el momento de cargar, que aquí no se evalúa; la tabla compara solo la RAM total.
