# Celdas de GPU de Gemma 4 E2B (protocolo v1.0)

- **Fecha:** 2026-11-23, 15:41–16:50, un teléfono a la vez por cable USB ADB, desde el commit `b74dbab`.
- **Por qué:** el protocolo [`EDGE_VIABILITY_PROTOCOL.md`](../../../../thesis/EDGE_VIABILITY_PROTOCOL.md) v1.0 pide
  «1–2 celdas de LiteRT-LM (CPU y GPU si el teléfono la soporta)» por teléfono (§2.4 y §7), y las sesiones del
  2026-11-22/23 corrieron solo la celda de CPU. Estas celdas completan la muestra un día después y después de todas las
  celdas de CPU, fuera del orden aleatorizado; la desviación está en la §12 del protocolo.
- **Método:** `correr_gpu_v10.sh <serial> <teléfono>`. Primero un sondeo de 3 casos con `-e gpu true` (fuera de la
  muestra, `sondeo/`): LiteRT-LM intenta la GPU y, si no puede, usa la CPU, y el CSV registra el backend usado. Si el
  backend es `GPU`, siguen 2 sesiones formales de `T2` (45 casos, semillas 42 y 28617, tope de 8 000 ms) con las mismas
  condiciones que las de CPU: modo avión, pantalla encendida y desbloqueada, reposo térmico `NONE` antes de cada sesión,
  batería ≥ 50 %, y los ajustes del teléfono restaurados al final. Pesos: `gemma-4-E2B-it.litertlm` con SHA-256
  `18193810…b97139a63c` verificado en los tres teléfonos; en el Galaxy A21s la app había sido desinstalada y se
  reinstaló la misma compilación (`armv80`, sin cambios en `app/` desde las sesiones de CPU) y se copió el archivo.
- **Resultado del sondeo:** los tres teléfonos usaron la GPU (3/3 casos con `backend = GPU`), así que los tres tienen
  celda de GPU. 270 casos formales, `precondiciones_ok` en 270/270, 0 cierres.

| Teléfono | Carga del modelo (sondeo; sesiones) | En ≤ 8 s | Aceptadas | Por sesión (s42 / s28617) | RAM pico |
| :--- | :--- | :---: | :---: | :---: | :---: |
| Galaxy Note 20 Ultra | 5,4 s; 4,3 y 3,3 s | 31/90 | 29/90 (IC 95 % [24,4 %; 38,9 %]) | 29 / 0 | 2 299 MB |
| HONOR X7b | 32,7 s; 11,2 y 25,9 s | 0/90 | 0/90 | 0 / 0 | 1 952 MB |
| Galaxy A21s | 174,0 s; 170,0 y 11,4 s | 0/90 | 0/90 | 0 / 0 | 2 008 MB |

- **Activación:** ninguna celda de GPU activa el módulo (`EV-G3` y `EV-G5` no cumplen en las tres). La memoria cumple el
  veredicto B (≤ 60 % de `MemTotal`) en las tres y no el A (≤ 1,2 GB).
- **Note 20 Ultra:** es la mejor celda de toda la muestra. En la sesión de la semilla 42, el primer token llegó con una
  mediana de 3,9 s y se aceptaron 29 de 45 reformulaciones; en la de la semilla 28617, con 6,9 s, y ningún caso terminó
  antes del tope (0 de 45). Las dos sesiones se corrieron con 1,5 min de diferencia y estado térmico `NONE` al inicio
  (en la primera hubo 6 casos en `LIGHT`); los datos no permiten atribuir la diferencia. Se informan las dos, como
  fija el protocolo, sin repetir ninguna.
- **HONOR X7b:** ningún token antes del tope en los 90 casos; el motor respondió a la cancelación (mediana de 8,1–8,4 s
  por caso).
- **Galaxy A21s:** ningún token antes del tope. En la sesión de la semilla 28617 el motor no respondió a la cancelación
  en el quinto caso y la app desactivó el módulo en los 40 restantes, como en la celda de CPU.
- **Análisis:** [`../analisis_consolidado_con_gpu/`](../analisis_consolidado_con_gpu/README.md), con las celdas de CPU
  sin cambios.
