# Simulación del motor de adaptación con perfiles sintéticos (2026-12-21)

Fase 3 de `PLAN-simulacion-perfiles-sinteticos.md`
(observación M4 del informe de revisión del 2026-12-14; `D-35`, `E-33`). Muestra qué decide el motor de adaptación de
referencia ante estudiantes simulados. **No es evidencia de aprendizaje ni de eficacia pedagógica.**

```bash
cd prototypes/reference_implementation
../../.venv/bin/python scripts/simulate_student_profiles.py \
    --bundles-dir ../../data/results/simulacion_caminos_luna_2026-12-20 \
    --out ../../data/results/simulacion_perfiles_2026-12-21 --students 100 --seed 20261221 --sensitivity
```

- **Entrada:** los 36 caminos elegibles de `../simulacion_caminos_luna_2026-12-20/` (`E-32`), con el SHA-256 de cada
  uno en `manifest.json`.
- **Perfiles** (congelados el 2026-12-21, SP-D7; detalle en
  `FINDINGS-perfiles-sinteticos.md`):
  respuestas generadas con BKT, P(G) = 1/k por pregunta, P(S) = 0,05; P1 con P(L0) = 0,90 y P(T) = 0,30; P2 con 0,08 y
  0,30; P3 con 0,05 y 0,02 y siempre el mismo error conceptual. 100 estudiantes por perfil y camino (3 600 por perfil),
  semilla base `20261221`.
- **Motor:** el de la rama `feature/simulacion-perfiles-sinteticos` (ADR-023 con sus ampliaciones), sin modelo local
  ni conexión: la retroalimentación sale siempre de la plantilla. α = 0,35, umbral de cada nodo según el camino (0,70),
  aceleración en 0,95, profundidad máxima 2.
- **Sensibilidad:** α en {0,20; 0,35; 0,50} × umbral de avance en {0,60; 0,70; 0,80}, solo dentro del script.
- **Código:** `dff87f0b` más la métrica `share_personalized_feedback`, que se registra en el commit siguiente; el
  manifiesto marca `dirty: true` por eso y por archivos sin seguimiento ajenos al prototipo.
- **Reproducibilidad:** una segunda corrida con los mismos argumentos dio `trazas.csv` y `resumen.json` idénticos byte a
  byte. 37 s en Windows.
- **Corrida anterior descartada:** una primera corrida del mismo día, sin la métrica de retroalimentación, se borró con
  la aprobación del autor antes de registrarse; daba los mismos valores de navegación.

## Resultados (configuración por defecto)

| Perfil | Estudiantes | Sin terminar | Con remediación | Con ejemplo resuelto | Retroalimentación personalizada (decisión) | Respuestas (mediana) | Nodos visitados (mediana) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| P1 Dominio previo | 3 600 | 0 | 7,36 % | 3,31 % | 14,54 % | 2 | 3 |
| P2 Aprende con práctica | 3 600 | 0 | 50,50 % | 25,78 % | 56,27 % | 4 | 4 |
| P3 Dificultad persistente | 3 600 | 0 | 66,39 % | 49,58 % | 66,66 % | 5 | 4 |

Ningún recorrido tuvo aceleración: ninguno de los 36 caminos la planificó. En los 54 472 pasos, el dominio más alto
alcanzado fue 0,6464 y el más alto justo antes de un error, 0,5206.

## Sensibilidad

- **Navegación:** las 10 configuraciones (la base y las 9 combinaciones) dan resultados de navegación idénticos en
  los 36 caminos y los tres perfiles: mismas proporciones con remediación, con ejemplo resuelto y que terminan, y
  mismas medianas.
- **Motivo:** con la regla de ADR-023, un acierto avanza, de modo que el dominio solo importa después de un error, y
  ningún estudiante llegó a un error con un dominio de 0,60 o más. La aceleración (0,95) no se alcanzó ni había aristas
  para ella.
- **Retroalimentación:** α cambia la proporción de respuestas para las que el modelo de decisión (ADR-007) elige
  personalizar: P2, 58,00 % con α = 0,20, 56,27 % con 0,35 y 55,68 % con 0,50; P3, 67,31 %, 66,66 % y 66,36 %; P1,
  14,54 % en las tres. El umbral de avance no la cambia.

Lectura: en estos caminos, el motor decide la navegación por acierto, número de intentos y error repetido; la
estimación del dominio solo influye en la decisión de personalizar la retroalimentación.

## Archivos

| Archivo | Contenido |
| :--- | :--- |
| `trazas.csv` | Un paso por fila (54 472), solo de la configuración por defecto: perfil, estudiante, semilla, nodo, acción, estado BKT, opción, acierto, pistas, dominio antes y después, transición, siguiente nodo, profundidad y modalidad de retroalimentación. |
| `resumen.json` | Proporciones y medianas por configuración y perfil, y por configuración, camino y perfil. |
| `manifest.json` | Código, argumentos, perfiles, parámetros del motor, configuraciones y SHA-256 de los caminos. |
| `SHA256SUMS` | Sumas de los tres archivos anteriores. |
