# Selección de modelos: análisis descriptivo y pareado

- Caminos: 108; objetivos: 12; línea base: `deepseek:deepseek-flash`
- ¿Listo para inferencia (≥ 10 objetivos)?: sí

| Modelo | Caminos | Validez final | Primera pasada | SM-G1 | Respuestas cortadas | Costo mediano (USD) | Latencia mediana (ms) |
| :--- | ---: | ---: | ---: | :--- | ---: | ---: | ---: |
| `deepseek:deepseek-flash` | 36 | 36/36 | 13/36 | pasa | 0 | 0.024111 | 165799.0 |
| `gemini:gemini-3.8-flash` | 36 | 36/36 | 26/36 | pasa | 0 | 0.081296 | 159033.0 |
| `openai:gpt-6-luna` | 36 | 36/36 | 36/36 | pasa | 0 | 0.005007 | 62375.0 |

## `gemini:gemini-3.8-flash` − `deepseek:deepseek-flash`

| Métrica | Estadístico | n objetivos | Estimación | IC 95 % | ¿Excluye 0? |
| :--- | :--- | ---: | ---: | :--- | :--- |
| `path_first_pass` | mean | 12 | 0.361111 | [0.055556, 0.638889] | sí |
| `path_valid` | mean | 12 | 0.0 | [0.0, 0.0] | no (no concluyente) |
| `cost_usd` | median | 12 | 0.056314 | [0.046033, 0.062499] | sí |
| `wall_ms` | median | 12 | -13969.0 | [-30558.0, 10321.5] | no (no concluyente) |
| `tokens` | median | 12 | -26534.5 | [-33485.0, -15149.5] | sí |
| `reasoning_tokens` | median | 12 | -6440.0 | [-9337.5, -4667.0] | sí |
| `skeleton_wall_ms` | median | 12 | 4702.0 | [2082.0, 6055.5] | sí |
| `slowest_node_ms` | median | 12 | -12705.0 | [-17765.0, 6671.5] | no (no concluyente) |
| `words` | median | 12 | -979.5 | [-1145.0, -666.0] | sí |
| `artifact_count` | median | 12 | -3.5 | [-5.5, -3.0] | sí |
| `cost_per_1k_words` | median | 12 | 0.056373 | [0.046158, 0.065145] | sí |
| `cost_per_artifact` | median | 12 | 0.009614 | [0.008465, 0.010769] | sí |
| `cache_hit_rate` | median | 12 | -0.260193 | [-0.273338, -0.236854] | sí |

## `openai:gpt-6-luna` − `deepseek:deepseek-flash`

| Métrica | Estadístico | n objetivos | Estimación | IC 95 % | ¿Excluye 0? |
| :--- | :--- | ---: | ---: | :--- | :--- |
| `path_first_pass` | mean | 12 | 0.638889 | [0.472222, 0.805556] | sí |
| `path_valid` | mean | 12 | 0.0 | [0.0, 0.0] | no (no concluyente) |
| `cost_usd` | median | 12 | -0.019828 | [-0.032664, -0.014589] | sí |
| `wall_ms` | median | 12 | -97518.5 | [-111128.5, -87745.0] | sí |
| `tokens` | median | 12 | -39406.0 | [-47791.0, -33329.0] | sí |
| `reasoning_tokens` | median | 12 | -16217.5 | [-17990.0, -14761.5] | sí |
| `skeleton_wall_ms` | median | 12 | -3705.5 | [-7744.0, -2463.5] | sí |
| `slowest_node_ms` | median | 12 | -33958.5 | [-39359.5, -27769.0] | sí |
| `words` | median | 12 | -1385.5 | [-1628.0, -1012.0] | sí |
| `artifact_count` | median | 12 | -3.0 | [-4.5, -1.0] | sí |
| `cost_per_1k_words` | median | 12 | -0.008026 | [-0.009666, -0.003432] | sí |
| `cost_per_artifact` | median | 12 | -0.002219 | [-0.002879, -0.001339] | sí |
| `cache_hit_rate` | median | 12 | -0.375288 | [-0.410398, -0.357121] | sí |

> SM-P5, SM-P6, SM-G2 y SM-G3 dependen del juez calibrado (R3, R4).
