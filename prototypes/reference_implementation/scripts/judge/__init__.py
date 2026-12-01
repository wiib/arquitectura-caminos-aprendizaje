"""
Juez LLM de la selección de modelos (MODEL_SELECTION_PROTOCOL.md §6; PLAN-model-selection-judge.md).

Se ejecuta fuera del servicio: renderiza caminos de forma neutral, arma los ítems de juicio, llama a los
jueces (Claude Haiku 5.5 por la API de lotes y GLM-5.3 Flash por OpenRouter), valida las respuestas y calcula el acuerdo
con las puntuaciones humanas. Las pruebas usan dobles; ninguna llama a un proveedor real.
"""
