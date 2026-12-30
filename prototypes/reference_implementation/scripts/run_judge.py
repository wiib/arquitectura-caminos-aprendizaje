#!/usr/bin/env python3
"""
Ejecuta un juez sobre un archivo de ítems (MODEL_SELECTION_PROTOCOL.md §6; PLAN-model-selection-judge.md).

Jueces:

- ``claude``: Claude Haiku 5.5 por la API de lotes de Anthropic (requiere el extra ``eval`` y credenciales de
  Anthropic). Los lotes se procesan de forma asíncrona; el script espera a que terminen.
- ``openrouter``: GLM-5.3 Flash por OpenRouter, fijado a un proveedor de inferencia (``--provider``, por defecto
  Z.AI; requiere ``OPENROUTER_API_KEY``).

Esfuerzo de razonamiento por defecto (J-D5): ``high`` para Claude y ``max`` para GLM-5.3 Flash.

Por defecto **simula**: escribe en ``--output-dir`` los parámetros de una solicitud de ejemplo y la estimación de
costo, sin llamar a nadie. ``--execute`` exige ``--spend-cap-usd`` y un directorio nuevo.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/run_judge.py --judge claude --items <items.jsonl> --output-dir <dir>
    ../../.venv/bin/python scripts/run_judge.py --judge openrouter \
        --items <items.jsonl> --output-dir <dir> --execute --spend-cap-usd 1
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.cloud_generation_service.config import settings  # noqa: E402,F401  (carga .env: ANTHROPIC_API_KEY, OPENROUTER_API_KEY)
from judge.clients import (  # noqa: E402
    CLAUDE_JUDGE_EFFORT, CLAUDE_JUDGE_MODEL, DEFAULT_MAX_TOKENS, OPENROUTER_JUDGE_EFFORT, OPENROUTER_JUDGE_MODEL, OPENROUTER_JUDGE_PROVIDER,
    OPENROUTER_JUDGE_WORKERS, ClaudeBatchJudge, OpenRouterJudge,
)
from judge.items import read_items  # noqa: E402
from judge.runner import (  # noqa: E402
    PRICES, estimate_cost, judge_manifest, run_rounds, send_concurrently, usage_cost, worst_case_request_usd, write_outputs,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--judge", choices=["claude", "openrouter"], required=True)
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--max-rounds", type=int, default=3, help="Ronda inicial más reintentos ante respuestas inválidas.")
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_MAX_TOKENS)
    parser.add_argument("--effort", default=None, choices=["low", "medium", "high", "xhigh", "max"],
                        help="Esfuerzo de razonamiento (por defecto, el de J-D5 para cada juez); GLM-5.3 Flash solo admite low, high y max.")
    parser.add_argument("--provider", default=OPENROUTER_JUDGE_PROVIDER, help="Proveedor de inferencia fijo en OpenRouter.")
    parser.add_argument("--workers", type=int, default=OPENROUTER_JUDGE_WORKERS,
                        help="Solicitudes de OpenRouter en curso a la vez (la API de lotes de Claude no lo usa).")
    parser.add_argument("--model", default=None, help="Sobrescribe el modelo del juez (registrar el motivo).")
    parser.add_argument("--input-price", type=float, default=None, help="USD por millón de tokens de entrada.")
    parser.add_argument("--output-price", type=float, default=None, help="USD por millón de tokens de salida.")
    parser.add_argument("--execute", action="store_true", help="Llama al juez real (cuesta dinero).")
    parser.add_argument("--spend-cap-usd", type=float, default=None)
    args = parser.parse_args()

    items = read_items(args.items)
    prices = dict(PRICES[args.judge])
    if args.input_price is not None:
        prices.update(input=args.input_price, source="--input-price")
    if args.output_price is not None:
        prices.update(output=args.output_price, source=f"{prices['source']}; --output-price")

    if args.judge == "claude":
        judge = ClaudeBatchJudge(model=args.model or CLAUDE_JUDGE_MODEL, effort=args.effort or CLAUDE_JUDGE_EFFORT, max_tokens=args.max_tokens)
    else:
        if not args.provider:
            print("openrouter exige --provider (proveedor de inferencia fijo, J-D4).", file=sys.stderr)
            return 2
        judge = OpenRouterJudge(provider=args.provider, model=args.model or OPENROUTER_JUDGE_MODEL, effort=args.effort or OPENROUTER_JUDGE_EFFORT,
                                max_tokens=args.max_tokens, api_key=os.getenv("OPENROUTER_API_KEY"))
    example = judge.params(items[0]["messages"])
    config = {key: value for key, value in example.items() if key not in ("messages", "system")}
    if args.judge == "openrouter":
        config["workers"] = args.workers
    estimate = estimate_cost(items, args.samples, prices, args.max_tokens)
    manifest = judge_manifest(judge=args.judge, config=config, items_path=args.items, items=items,
                              samples=args.samples, estimate=estimate, prices=prices)
    print(f"{len(items)} ítems × {args.samples} muestras = {estimate['requests']} solicitudes; "
          f"estimado USD {estimate['expected_usd']} (peor caso USD {estimate['worst_case_usd']}).")

    if not args.execute:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        (args.output_dir / "dry_run.json").write_text(
            json.dumps({**manifest, "example_request": example}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Simulación en {args.output_dir / 'dry_run.json'}; no se llamó a ningún juez.")
        return 0

    if args.spend_cap_usd is None or args.spend_cap_usd <= 0:
        print("El modo real exige --spend-cap-usd > 0.", file=sys.stderr)
        return 2
    if (args.output_dir / "manifest.json").exists():
        print(f"Ya existe {args.output_dir / 'manifest.json'}; use un directorio nuevo.", file=sys.stderr)
        return 2
    if estimate["expected_usd"] > args.spend_cap_usd:
        print(f"La estimación (USD {estimate['expected_usd']}) supera el tope; no se envía.", file=sys.stderr)
        return 2

    if args.judge == "claude":
        def send(requests):
            if manifest["spend_usd"] >= args.spend_cap_usd:  # no se envían rondas de reintento sobre el tope
                manifest["stopped_by_spend_cap"] = True
                return {}
            batch_id = judge.submit(requests)
            manifest["batches"].append(batch_id)
            judge.wait(batch_id)
            results = judge.results(batch_id)
            manifest["spend_usd"] = round(manifest["spend_usd"] + sum(usage_cost(r.get("usage") or {}, prices) for r in results.values()), 6)
            return results
    else:
        worst_case_usd = worst_case_request_usd(items, prices, args.max_tokens)
        judge.client  # se crea antes de abrir los hilos, que lo comparten

        def send(requests):
            results, manifest["spend_usd"], stopped = send_concurrently(
                requests, judge.complete_or_error, workers=args.workers,
                cost_of=lambda result: usage_cost(result.get("usage") or {}, prices),
                worst_case_usd=worst_case_usd, spend_cap_usd=args.spend_cap_usd, spent_usd=manifest["spend_usd"],
            )
            if stopped:
                manifest["stopped_by_spend_cap"] = True
            return results

    outcome = run_rounds(items, send=send, samples=args.samples, max_rounds=args.max_rounds)
    from manual_skeleton_first_eval import _now

    manifest["finished_at"] = _now()
    write_outputs(args.output_dir, manifest, outcome)
    print(f"Juicios válidos: {len(outcome['judgments'])}; sin resolver: {len(outcome['unresolved'])}; "
          f"gasto registrado USD {manifest['spend_usd']} → {args.output_dir}")
    return 0 if not outcome["unresolved"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
