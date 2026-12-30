# Perfil de hardware de los teléfonos de la muestra (descriptivo)

Contexto por teléfono para leer los resultados de la muestra formal Edge v1.0. **No es una clasificación:** la gama
sigue la regla de `MemTotal` del [protocolo](../../../../thesis/EDGE_VIABILITY_PROTOCOL.md) (§2.2, `VE-D1`) y los
resultados se informan por teléfono (`EA-D4`). Decisión y fuentes en
`FINDINGS-perfil-hardware-telefonos.md`.

- [`perfil_hardware.md`](perfil_hardware.md) y [`perfil_hardware.csv`](perfil_hardware.csv): SoC, CPU, `asimddp`, GPU,
  `MemTotal`, variante de RAM compatible y prellenado/decodificación de la calibración `VR8` (Bonsai 2 2B y Qwen3 1.7B).
- [`construir_perfil.py`](construir_perfil.py): genera las dos tablas desde las fichas `VR2`, la calibración y
  [`gsmarena_2026-11-23.json`](gsmarena_2026-11-23.json) (`python3 construir_perfil.py`).
- [`extraer_gsmarena.py`](extraer_gsmarena.py): extrae los campos de una página de GSMArena guardada como HTML; el JSON
  guarda esos campos y el SHA-256 de cada página (guardadas por el autor el 2026-11-23; las páginas no están en el
  repositorio).
