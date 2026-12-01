# Instantánea de la recuperación curricular

- Fecha (UTC): 2026-11-13T02:18:48+00:00
- Rama y commit: `feature/cobertura-curricular` @ `3dd0b20` (con cambios sin confirmar en archivos seguidos)
- Conjunto dorado: `data/results/golden_set_2026-10-21.json`
- Corpus: 30 fragmentos en `seed_math_egb.json` (16), `seed_science_egb.json` (14)
- Llamada: `retrieve_context(objetivo, top_k=3, subject, grade_level)`, igual que las rutas de generación. Sin llamadas a modelos.
- Código esperado en primer lugar: 12 de 12; en el top-3: 12; todos los recuperados dentro de `allowed_codes`: 7; primero solo por puntuación (sin preferencia de grado): 12; margen mínimo sobre el mejor código no esperado: 0.0314.

El top-3 sigue el orden que devuelve el recuperador: primero el mismo grado y luego el resto, cada grupo
por puntuación. El margen es la puntuación del código esperado menos la del mejor código no esperado de la
misma asignatura, sin umbral ni preferencia de grado.

| Objetivo | Esperado | Top-3 (puntuación) | Primero | Margen |
| :--- | :--- | :--- | :---: | ---: |
| `math-algebraic-language-8no` | `M.4.1.8` | `M.4.1.8` (0.3276); `M.4.1.10` (0.2182); `M.4.1.18` (0.1753) | sí | 0.0314 |
| `math-linear-equations-z-8no` | `M.4.1.10` | `M.4.1.10` (0.5036); `M.4.1.18` (0.2370); `M.4.1.20` (0.4423) | sí | 0.0613 |
| `math-linear-equations-q-9no` | `M.4.1.20` | `M.4.1.20` (0.5250); `M.4.1.21` (0.4559); `M.4.1.39` (0.2028) | sí | 0.0593 |
| `math-inequalities-q-9no` | `M.4.1.21` | `M.4.1.21` (0.5263); `M.4.1.20` (0.3928); `M.4.1.39` (0.2225) | sí | 0.1147 |
| `math-systems-algebraic-10mo` | `M.4.1.55` | `M.4.1.55` (0.5961); `M.4.1.56` (0.4578); `M.4.1.59` (0.2307) | sí | 0.1383 |
| `math-systems-modeling-10mo` | `M.4.1.56` | `M.4.1.56` (0.5388); `M.4.1.55` (0.4090); `M.4.1.59` (0.2344) | sí | 0.1298 |
| `science-cells-8no` | `CN.4.1.3` | `CN.4.1.3` (0.4316) | sí | 0.3029 |
| `science-density-8no` | `CN.4.3.9` | `CN.4.3.9` (0.6089) | sí | 0.4484 |
| `science-immune-9no` | `CN.4.2.3` | `CN.4.2.3` (0.6545) | sí | 0.5136 |
| `science-force-acceleration-9no` | `CN.4.3.8` | `CN.4.3.8` (0.7582) | sí | 0.5937 |
| `science-carbon-cycle-10mo` | `CN.4.4.7` | `CN.4.4.7` (0.6051) | sí | 0.4721 |
| `science-climate-10mo` | `CN.4.4.10` | `CN.4.4.10` (0.5978); `CN.4.5.5` (0.2142) | sí | 0.3836 |
