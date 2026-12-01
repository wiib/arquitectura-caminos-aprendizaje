"""
Ejecución del juez sobre un archivo de ítems (MODEL_SELECTION_PROTOCOL.md §6.1–§6.2, §8).

- Tres muestras por ítem y juez; cada muestra es una solicitud independiente.
- Rondas: la primera envía todo; una respuesta inválida (JSON roto, dimensiones faltantes, rechazo o corte) se
  reenvía en la ronda siguiente, hasta ``max_rounds``. Las respuestas inválidas se conservan.
- Tope de gasto: con la API de lotes se estima antes de enviar y no se envía si la estimación esperada supera el
  tope; con OpenRouter se acumula el costo real por solicitud y no se lanza una solicitud nueva si el gasto más el
  peor caso de cada solicitud en curso superaría el tope.
- Concurrencia (OpenRouter): hasta ``workers`` solicitudes en curso a la vez (``send_concurrently``). El resultado
  no depende del orden: cada respuesta se indexa por su ``custom_id``.
- Todo queda en el directorio de salida: respuestas crudas, juicios válidos y un manifiesto con modelo,
  parámetros, huellas de prompt, lotes, tokens y gasto.
"""

from __future__ import annotations

import json
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .prompts import judge_prompt_fingerprints
from .schema import parse_node_judgment, parse_path_judgment

# Precios de referencia en USD por millón de tokens (entrada, salida), con fuente y fecha; se pueden sobrescribir.
# Claude Haiku 5.5: tabla de la API de lotes en la página de precios de Anthropic, consultada el 2026-10-27
# (prompts de hasta 100 000 tokens; los ítems rondan los 4 000).
# GLM-5.3 Flash: endpoint de Z.AI en la API de modelos de OpenRouter, consultada el 2026-10-27.
PRICES = {
    "claude": {"input": 0.05, "output": 0.25, "source": "Anthropic, claude-haiku-5-5, API de lotes (≤ 100 000 tokens), 2026-10-27"},
    "openrouter": {"input": 0.15, "output": 0.50, "source": "OpenRouter, z-ai/glm-5.3-flash, proveedor z-ai, 2026-10-27"},
}
CHARS_PER_TOKEN_ESTIMATE = 3.0  # conservador para español: sobreestima los tokens de entrada
EXPECTED_OUTPUT_TOKENS = 8000  # razonamiento + justificaciones, medido en el piloto del 2026-10-27; el peor caso usa max_tokens


def validate(item: Dict[str, Any], text: str):
    if item["kind"] == "node":
        return parse_node_judgment(text, artifact_labels=item["artifact_labels"], has_assessment=item["has_assessment"])
    return parse_path_judgment(text)


def estimate_cost(items: Sequence[Dict[str, Any]], samples: int, prices: Dict[str, float], max_tokens: int) -> Dict[str, float]:
    input_tokens = sum(len(item["messages"]["system"]) + len(item["messages"]["user"]) for item in items) / CHARS_PER_TOKEN_ESTIMATE
    requests = len(items) * samples
    cost = lambda output_tokens: round(  # noqa: E731
        (input_tokens * samples * prices["input"] + requests * output_tokens * prices["output"]) / 1_000_000, 4
    )
    return {"requests": requests, "expected_usd": cost(EXPECTED_OUTPUT_TOKENS), "worst_case_usd": cost(max_tokens)}


def worst_case_request_usd(items: Sequence[Dict[str, Any]], prices: Dict[str, float], max_tokens: int) -> float:
    """Costo máximo de una solicitud: el ítem más largo y la salida en la cota; reserva del tope en concurrencia."""
    longest = max(len(item["messages"]["system"]) + len(item["messages"]["user"]) for item in items) / CHARS_PER_TOKEN_ESTIMATE
    return (longest * prices["input"] + max_tokens * prices["output"]) / 1_000_000


def send_concurrently(
    requests: Dict[str, Dict[str, str]],
    complete: Callable[[Dict[str, str]], Dict[str, Any]],
    *,
    workers: int,
    cost_of: Callable[[Dict[str, Any]], float],
    worst_case_usd: float,
    spend_cap_usd: float,
    spent_usd: float,
) -> Tuple[Dict[str, Dict[str, Any]], float, bool]:
    """
    Envía las solicitudes con hasta ``workers`` en curso y devuelve (resultados por ``custom_id``, gasto, cortada).

    Una solicitud nueva solo se lanza si el gasto acumulado más ``worst_case_usd`` por cada solicitud en curso,
    incluida la nueva, no supera el tope; así el tope no se rebasa aunque varias terminen a la vez. ``complete``
    no debe lanzar excepciones: devuelve un resultado con ``ok`` falso, que se reintenta en la ronda siguiente.
    """
    results: Dict[str, Dict[str, Any]] = {}
    queue = iter(requests.items())
    upcoming = next(queue, None)
    running: Dict[Any, str] = {}
    with ThreadPoolExecutor(max_workers=max(workers, 1)) as pool:
        while True:
            while upcoming is not None and len(running) < workers:
                if spent_usd + (len(running) + 1) * worst_case_usd > spend_cap_usd:
                    break
                custom_id, messages = upcoming
                running[pool.submit(complete, messages)] = custom_id
                upcoming = next(queue, None)
            if not running:
                break
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                custom_id = running.pop(future)
                results[custom_id] = future.result()
                spent_usd += cost_of(results[custom_id])
    return results, round(spent_usd, 6), upcoming is not None


def usage_cost(usage: Dict[str, int], prices: Dict[str, float]) -> float:
    return (usage.get("input_tokens", 0) * prices["input"] + usage.get("output_tokens", 0) * prices["output"]) / 1_000_000


def run_rounds(
    items: Sequence[Dict[str, Any]],
    *,
    send: Callable[[Dict[str, Dict[str, str]]], Dict[str, Dict[str, Any]]],
    samples: int = 3,
    max_rounds: int = 3,
    log: Callable[[str], None] = print,
) -> Dict[str, Any]:
    """
    Ejecuta las rondas con ``send`` (``custom_id`` → mensajes ⇒ ``custom_id`` → resultado) y valida cada respuesta.

    Devuelve los juicios válidos, todas las respuestas crudas y las muestras que quedaron sin juicio válido.
    """
    by_id = {item["item_id"]: item for item in items}
    pending: List[Tuple[str, int]] = [(item["item_id"], sample) for item in items for sample in range(1, samples + 1)]
    judgments: List[Dict[str, Any]] = []
    raw: List[Dict[str, Any]] = []
    for round_index in range(1, max_rounds + 1):
        if not pending:
            break
        ids = {f"r{round_index}-n{index}": key for index, key in enumerate(pending)}
        results = send({custom_id: by_id[item_id]["messages"] for custom_id, (item_id, _) in ids.items()})
        still_pending = []
        for custom_id, (item_id, sample) in ids.items():
            result = results.get(custom_id) or {"ok": False, "text": "", "stop_reason": "missing"}
            parsed, errors = (None, [f"Respuesta no válida: {result.get('stop_reason')}"])
            if result.get("ok"):
                parsed, errors = validate(by_id[item_id], result.get("text", ""))
            raw.append({"round": round_index, "custom_id": custom_id, "item_id": item_id, "sample": sample, "errors": errors, **result})
            if parsed is None:
                still_pending.append((item_id, sample))
                continue
            judgments.append({"item_id": item_id, "sample": sample, "round": round_index, "judgment": parsed.model_dump()})
        log(f"Ronda {round_index}: {len(ids) - len(still_pending)} válidas, {len(still_pending)} pendientes.")
        pending = still_pending
    return {"judgments": judgments, "raw": raw, "unresolved": [{"item_id": item_id, "sample": sample} for item_id, sample in pending]}


def judge_manifest(*, judge: str, config: Dict[str, Any], items_path: Path, items: Sequence[Dict[str, Any]], samples: int, estimate: Dict[str, float], prices: Dict[str, Any]) -> Dict[str, Any]:
    from manual_skeleton_first_eval import _git_state, _now  # mismo registro de código que el arnés

    return {
        "schema_version": 1,
        "protocol": "MODEL_SELECTION_PROTOCOL.md §6",
        "judge": judge,
        "config": config,
        "prompts": judge_prompt_fingerprints(),
        "items": {"path": str(items_path), "count": len(items), "nodes": sum(i["kind"] == "node" for i in items), "paths": sum(i["kind"] == "path" for i in items)},
        "samples": samples,
        "estimate": estimate,
        "prices": prices,
        "code": _git_state(),
        "started_at": _now(),
        "finished_at": None,
        "batches": [],
        "spend_usd": 0.0,
    }


def write_outputs(output_dir: Path, manifest: Dict[str, Any], outcome: Dict[str, Any]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    for name in ("raw", "judgments"):
        with (output_dir / f"{name}.jsonl").open("w", encoding="utf-8") as handle:
            for row in outcome[name]:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    manifest["unresolved"] = outcome["unresolved"]
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
