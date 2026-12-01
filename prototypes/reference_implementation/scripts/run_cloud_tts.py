#!/usr/bin/env python3
"""
Síntesis en la nube de la condición ``N`` con Gemini 3.8 Flash TTS (AUDIO_SYNTHESIS_PROTOCOL.md §2.2, §2.6 y §8;
prerrequisito ``AR3``; thesis/PLAN-audio-cloud-synthesis.md). Separado del servicio.

Subcomandos:

- ``create-voice``: crea la voz con *Voice Design* a partir de la descripción aprobada (§2.2) y guarda su
  identificador, su ``usage`` y el audio de muestra (``audio/voice_sample.wav``) con su SHA-256.
- ``synthesize``: sintetiza el texto verbalizado de cada ítem de un ``corpus.json`` (o de un archivo con la misma
  forma, como los ítems del humo), con repeticiones en orden barajado por una semilla fija (§2.5), una petición
  tras otra (decisión 6). ``--jobs ítem:repetición,…`` sintetiza solo esos pares, en el mismo orden barajado, para
  completar una corrida que quedó incompleta. Escribe ``audio/<ítem>_r<repetición>.wav``, ``attempts.jsonl`` (una línea por síntesis,
  con el registro de la §8 y todos sus intentos), ``MANIFEST.csv`` (SHA-256 de cada WAV) y ``manifest.json``.

Por defecto **simula**: escribe en ``--output-dir`` los cuerpos exactos de las peticiones y, en ``synthesize``, la
estimación de costo, sin llamar a la API. ``--execute`` llama a la API real (cuesta dinero), exige
``GEMINI_API_KEY`` (en ``.env``) y un directorio nuevo; ``synthesize`` exige además ``--voice`` y
``--spend-cap-usd``, y se detiene antes de una petición cuyo peor caso superaría el tope (decisión 10).

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/run_cloud_tts.py create-voice --output-dir <dir>
    ../../.venv/bin/python scripts/run_cloud_tts.py create-voice --output-dir ../../data/results/audio_voice_<fecha> --execute
    ../../.venv/bin/python scripts/run_cloud_tts.py synthesize \\
        --corpus ../../data/results/audio_corpus_<fecha>/corpus.json --output-dir <dir>
    ../../.venv/bin/python scripts/run_cloud_tts.py synthesize \\
        --corpus <corpus.json> --voice <voice.json> --output-dir ../../data/results/audio_synthesis_<fecha> \\
        --execute --spend-cap-usd 3
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.cloud_generation_service.config import settings  # noqa: E402  (carga .env: GEMINI_API_KEY)
from build_audio_corpus import _sha256_file  # noqa: E402
from cloud_tts import (  # noqa: E402
    DELIVERY_STYLE, MODEL, PRICE_SOURCE, SAMPLE_RATE, VOICE_DESCRIPTION, VOICE_DISPLAY_NAME, AngleBracketError, AudioError,
    GeminiTTSClient, _now, estimated_input_tokens, estimated_output_tokens, interaction_audio, sha256_bytes,
    sha256_text, speech_request_body, tariff_for, usage_cost, voice_request_body, voice_sample, wav_info,
    worst_case_cost,
)
from manual_skeleton_first_eval import _git_state  # noqa: E402

PROTOCOL = "thesis/AUDIO_SYNTHESIS_PROTOCOL.md"
PLAN = "thesis/PLAN-audio-cloud-synthesis.md"
SCRIPTS = (ROOT / "scripts" / "run_cloud_tts.py", ROOT / "scripts" / "cloud_tts.py")
DEFAULT_SEED = 20261101
DEFAULT_REPETITIONS = 2  # §2.5
DEFAULT_WORDS_PER_MINUTE = 150.0  # supuesto de la §7.1; el humo mide la tasa real
SIMULATED_VOICE_ID = "voice_SIMULADA"
EXPECTED_FORMAT = {"sample_rate": SAMPLE_RATE, "channels": 1, "sample_width_bytes": 2}  # AU-D8


def _write_json(path: Path, payload: Any) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def _scripts() -> dict[str, str]:
    return {path.relative_to(ROOT).as_posix(): _sha256_file(path) for path in SCRIPTS}


def _texts() -> dict[str, Any]:
    return {
        "voice_description": {"text": VOICE_DESCRIPTION, "sha256": sha256_text(VOICE_DESCRIPTION)},
        "delivery_style": {"text": DELIVERY_STYLE, "sha256": sha256_text(DELIVERY_STYLE)},
    }


def _client(http_client: httpx.Client | None, sleep: Callable[[float], None]) -> GeminiTTSClient | None:
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        print("El modo real exige GEMINI_API_KEY (en prototypes/reference_implementation/.env).", file=sys.stderr)
        return None
    return GeminiTTSClient(api_key, base_url=settings.gemini_base_url, http_client=http_client, sleep=sleep)


def create_voice(args: argparse.Namespace, http_client: httpx.Client | None, sleep: Callable[[float], None]) -> int:
    language_code = getattr(args, "language_code", None)
    display_name = f"{VOICE_DISPLAY_NAME} [{language_code}]" if language_code else VOICE_DISPLAY_NAME
    body = voice_request_body(display_name=display_name, language_code=language_code)
    record: dict[str, Any] = {
        "protocol": PROTOCOL,
        "plan": PLAN,
        "mode": "execute" if args.execute else "dry_run",
        "code": _git_state(),  # antes de crear el directorio, que de otro modo ensuciaría el árbol
        "scripts": _scripts(),
        "model_requested": MODEL,
        "language_code": language_code,
        "texts": _texts(),
        "request": {"endpoint": "POST /v1beta/voices", "body": body},
    }

    if not args.execute:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        _write_json(args.output_dir / "dry_run_create_voice.json", {**record, "written_at": _now()})
        print(f"Simulación en {args.output_dir / 'dry_run_create_voice.json'}; no se llamó a la API.")
        return 0

    if args.output_dir.exists():
        print(f"Ya existe {args.output_dir}; use un directorio nuevo.", file=sys.stderr)
        return 2
    client = _client(http_client, sleep)
    if client is None:
        return 2
    args.output_dir.mkdir(parents=True)

    outcome = client.create_voice(body)
    record.update(finished_at=_now(), attempts=outcome["attempts"], ok=outcome["ok"])
    status = 0
    if outcome["ok"]:
        voice = outcome["json"]
        record["voice"] = {key: voice.get(key) for key in ("id", "display_name", "model", "type", "expire_time")}
        record["usage"] = voice.get("usage")
        try:
            data, mime_type = voice_sample(voice)
            info = wav_info(data)
        except AudioError as exc:
            record["sample"] = {"error": str(exc)}
            status = 1
        else:
            (args.output_dir / "audio").mkdir()
            (args.output_dir / "audio" / "voice_sample.wav").write_bytes(data)  # audio/ queda fuera de git (§8)
            record["sample"] = {"file": "audio/voice_sample.wav", "mime_type": mime_type, "bytes": len(data),
                                "sha256": sha256_bytes(data), **info}
    else:
        status = 1
    _write_json(args.output_dir / "voice.json", record)

    if outcome["ok"]:
        print(f"Voz {record['voice']['id']} creada → {args.output_dir / 'voice.json'}")
    else:
        print(f"No se creó la voz (HTTP {outcome['status_code']}); intentos en {args.output_dir / 'voice.json'}",
              file=sys.stderr)
    return status


class InputError(ValueError):
    """Corpus, voz o filtro de ítems inválidos; nada se envía."""


def load_corpus(path: Path, item_ids: list[str] | None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Ítems del corpus con su texto verbalizado verificado contra su SHA-256; ``item_ids`` filtra y ordena."""
    corpus = json.loads(path.read_text(encoding="utf-8"))
    items = corpus.get("items") or []
    by_id = {item["item_id"]: item for item in items}
    if len(by_id) != len(items):
        raise InputError("El corpus repite identificadores de ítem.")
    if item_ids:
        unknown = [item_id for item_id in item_ids if item_id not in by_id]
        if unknown:
            raise InputError(f"Ítems que no están en el corpus: {', '.join(unknown)}.")
        items = [by_id[item_id] for item_id in item_ids]
    if not items:
        raise InputError("El corpus no tiene ítems.")
    for item in items:
        if sha256_text(item["verbalized"]) != item.get("verbalized_sha256"):
            raise InputError(f"{item['item_id']}: el texto verbalizado no coincide con su SHA-256.")
    return corpus, items


def load_voice(path: Path) -> dict[str, Any]:
    """Registro de ``create-voice``: la voz debe existir y haberse creado con los textos aprobados vigentes."""
    record = json.loads(path.read_text(encoding="utf-8"))
    voice_id = (record.get("voice") or {}).get("id")
    if not record.get("ok") or not voice_id:
        raise InputError(f"{path} no registra una voz creada.")
    if record.get("texts") != _texts():
        raise InputError(f"{path} se creó con otros textos de la voz o del estilo (§2.2).")
    return record


def schedule(items: list[dict[str, Any]], repetitions: int, seed: int) -> list[tuple[dict[str, Any], int]]:
    """Ítems × repeticiones en orden barajado con semilla fija (§2.5, decisión 7)."""
    jobs = [(item, repetition) for item in items for repetition in range(1, repetitions + 1)]
    random.Random(seed).shuffle(jobs)
    return jobs


def parse_jobs(spec: str) -> list[tuple[str, int]]:
    """``--jobs``: pares ``ítem:repetición`` separados por comas (p. ej. ``C-05:2,L1-07:1``), sin repetir."""
    jobs: list[tuple[str, int]] = []
    for value in (part.strip() for part in spec.split(",")):
        if not value:
            continue
        item_id, sep, repetition = value.rpartition(":")
        if not sep or not item_id or not repetition.isdigit() or int(repetition) < 1:
            raise InputError(f"--jobs: «{value}» no tiene la forma ítem:repetición.")
        if (item_id, int(repetition)) in jobs:
            raise InputError(f"--jobs repite {value}.")
        jobs.append((item_id, int(repetition)))
    if not jobs:
        raise InputError("--jobs no indica ninguna síntesis.")
    return jobs


def _estimate(jobs: list[tuple[dict[str, Any], int]], prices: dict[str, float], wpm: float) -> dict[str, Any]:
    input_tokens = sum(estimated_input_tokens(item["verbalized"]) for item, _ in jobs)
    output_tokens = sum(estimated_output_tokens(item["verbalized_words"], wpm) for item, _ in jobs)
    return {
        "requests": len(jobs),
        "assumed_words_per_minute": wpm,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "expected_usd": round(usage_cost({"total_input_tokens": input_tokens, "total_output_tokens": output_tokens}, prices), 6),
        "worst_case_usd": round(sum(worst_case_cost(item["verbalized"], prices) for item, _ in jobs), 6),
        "note": "Supuesto, no medido: la tasa de habla real sale del humo (AR6).",
    }


def _prices(args: argparse.Namespace) -> dict[str, Any]:
    """Tarifa vigente hoy (UTC) o la indicada por argumentos (decisión 11)."""
    tariff = tariff_for(datetime.now(timezone.utc).date())
    prices = {"tariff": tariff["name"], "input": tariff["input"], "output": tariff["output"], "source": PRICE_SOURCE}
    if args.input_price is not None:
        prices.update(input=args.input_price, source=f"{prices['source']}; --input-price")
    if args.output_price is not None:
        prices.update(output=args.output_price, source=f"{prices['source']}; --output-price")
    return prices


def _request_params(body: dict[str, Any]) -> dict[str, Any]:
    """Parámetros enviados sin el texto, que se registra por su SHA-256 (§8)."""
    content = body["input"][0]["content"][0]
    return {key: value for key, value in body.items() if key != "input"} | {"annotations": content["annotations"]}


def _synthesis(client: GeminiTTSClient, item: dict[str, Any], repetition: int, order: int, body: dict[str, Any],
               prices: dict[str, Any], audio_dir: Path) -> tuple[dict[str, Any], float]:
    """Una síntesis con sus intentos; devuelve el registro de la §8 y su costo para el tope."""
    record: dict[str, Any] = {
        "item_id": item["item_id"],
        "category": item.get("category"),
        "repetition": repetition,
        "order": order,
        "text_sha256": item.get("text_sha256"),
        "verbalized_sha256": item["verbalized_sha256"],
        "started_at": _now(),
    }
    outcome = client.interact(body)
    record.update(attempts=outcome["attempts"], retries=len(outcome["attempts"]) - 1, http_status=outcome["status_code"])
    payload = outcome["json"] or {}
    usage = payload.get("usage")
    record.update(interaction_id=payload.get("id"), model_served=payload.get("model"),
                  interaction_status=payload.get("status"), usage=usage, api_errors=payload.get("errors"))
    if usage:
        cost, basis = usage_cost(usage, prices), "usage"
    elif outcome["ok"]:  # respuesta sin usage: se descuenta el peor caso para no rebasar el tope
        cost, basis = worst_case_cost(item["verbalized"], prices), "worst_case"
    else:
        cost, basis = 0.0, "not_billed"
    record.update(cost_usd=round(cost, 6), cost_basis=basis)

    if not outcome["ok"]:
        record.update(result="failed", failure="http")
    elif payload.get("status") != "completed":
        record.update(result="failed", failure=f"status:{payload.get('status')}")
    else:
        try:
            data, mime_type = interaction_audio(payload)
            info = wav_info(data)
        except AudioError as exc:
            record.update(result="failed", failure="audio", failure_detail=str(exc))
        else:
            name = f"{item['item_id']}_r{repetition}.wav"
            (audio_dir / name).write_bytes(data)
            record.update(
                result="completed", request_wall_ms=outcome["attempts"][-1]["wall_ms"],
                audio={"file": f"audio/{name}", "mime_type": mime_type, "bytes": len(data), "sha256": sha256_bytes(data),
                       **info, "format_as_requested": {key: info[key] for key in EXPECTED_FORMAT} == EXPECTED_FORMAT},
            )
    record["finished_at"] = _now()
    return record, cost


def synthesize(args: argparse.Namespace, http_client: httpx.Client | None, sleep: Callable[[float], None]) -> int:
    try:
        if args.items and args.jobs:
            raise InputError("Use --items o --jobs, no los dos.")
        wanted = parse_jobs(args.jobs) if args.jobs else None
        if wanted:
            item_ids = list(dict.fromkeys(item_id for item_id, _ in wanted))
        else:
            item_ids = [value.strip() for value in args.items.split(",") if value.strip()] if args.items else None
        # Con --jobs se carga el corpus completo: el orden sale de barajar todos los ítems (§2.5), como en la
        # corrida que se completa; barajar solo los ítems pedidos daría otro orden.
        corpus, items = load_corpus(args.corpus, None if wanted else item_ids)
        if wanted:
            known = {item["item_id"] for item in items}
            unknown = [item_id for item_id in item_ids if item_id not in known]
            if unknown:
                raise InputError(f"Ítems que no están en el corpus: {', '.join(unknown)}.")
        if wanted and any(repetition > args.repetitions for _, repetition in wanted):
            raise InputError(f"--jobs pide una repetición mayor que --repetitions ({args.repetitions}).")
        voice = load_voice(args.voice) if args.voice else None
        voice_id = voice["voice"]["id"] if voice else SIMULATED_VOICE_ID
        bodies = {item["item_id"]: speech_request_body(item["verbalized"], voice_id) for item in items}
    except (InputError, AngleBracketError, KeyError, json.JSONDecodeError) as exc:
        print(f"Entrada inválida: {exc}", file=sys.stderr)
        return 2
    if args.repetitions < 1:
        print("--repetitions debe ser ≥ 1.", file=sys.stderr)
        return 2

    prices = _prices(args)
    jobs = schedule(items, args.repetitions, args.seed)
    if wanted:  # el mismo orden barajado, solo con las síntesis pedidas
        jobs = [(item, repetition) for item, repetition in jobs if (item["item_id"], repetition) in wanted]
    estimate = _estimate(jobs, prices, args.words_per_minute)
    manifest: dict[str, Any] = {
        "protocol": PROTOCOL,
        "plan": PLAN,
        "mode": "execute" if args.execute else "dry_run",
        "started_at": _now(),
        "code": _git_state(),  # antes de crear el directorio
        "scripts": _scripts(),
        "corpus": {
            "path": args.corpus.as_posix(),
            "sha256": _sha256_file(args.corpus),
            "rules_version": corpus.get("rules_version"),
            "notation_items_version": corpus.get("notation_items_version"),
            "items": len(items),
            "item_filter": None if wanted else item_ids,
            "job_filter": [f"{item_id}_r{repetition}" for item_id, repetition in wanted] if wanted else None,
        },
        "voice": {
            "id": voice_id,
            "record": args.voice.as_posix() if args.voice else None,
            "record_sha256": _sha256_file(args.voice) if args.voice else None,
            "sample_sha256": ((voice or {}).get("sample") or {}).get("sha256"),
        },
        "texts": _texts(),
        "model_requested": MODEL,
        "request_params": _request_params(next(iter(bodies.values()))),
        "repetitions": args.repetitions,
        "seed": args.seed,
        "order": [f"{item['item_id']}_r{repetition}" for item, repetition in jobs],
        "prices": prices,
        "estimate": estimate,
    }
    shape = f"{len(items)} ítems × {args.repetitions} repeticiones" if not wanted else f"--jobs en {len(item_ids)} ítems"
    print(f"{shape} = {estimate['requests']} peticiones; estimado USD "
          f"{estimate['expected_usd']} a {args.words_per_minute:g} palabras por minuto (peor caso USD {estimate['worst_case_usd']}).")

    if not args.execute:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        first = jobs[0][0]["item_id"]
        _write_json(args.output_dir / "dry_run_synthesize.json",
                    {**manifest, "example_request": {"item_id": first, "endpoint": "POST /v1beta/interactions", "body": bodies[first]}})
        print(f"Simulación en {args.output_dir / 'dry_run_synthesize.json'}; no se llamó a la API.")
        return 0

    if voice is None:
        print("El modo real exige --voice (el voice.json de create-voice).", file=sys.stderr)
        return 2
    if args.spend_cap_usd is None or args.spend_cap_usd <= 0:
        print("El modo real exige --spend-cap-usd > 0.", file=sys.stderr)
        return 2
    if estimate["expected_usd"] > args.spend_cap_usd:
        print(f"La estimación (USD {estimate['expected_usd']}) supera el tope; no se envía.", file=sys.stderr)
        return 2
    if args.output_dir.exists():
        print(f"Ya existe {args.output_dir}; use un directorio nuevo.", file=sys.stderr)
        return 2
    client = _client(http_client, sleep)
    if client is None:
        return 2

    audio_dir = args.output_dir / "audio"
    audio_dir.mkdir(parents=True)
    manifest.update(spend_cap_usd=args.spend_cap_usd, spend_usd=0.0, stopped_by_spend_cap=False, not_sent=[])
    records: list[dict[str, Any]] = []
    with (args.output_dir / "attempts.jsonl").open("w", encoding="utf-8", newline="\n") as log:
        for order, (item, repetition) in enumerate(jobs, start=1):
            if manifest["stopped_by_spend_cap"] or manifest["spend_usd"] + worst_case_cost(item["verbalized"], prices) > args.spend_cap_usd:
                manifest["stopped_by_spend_cap"] = True
                manifest["not_sent"].append(f"{item['item_id']}_r{repetition}")
                continue
            record, cost = _synthesis(client, item, repetition, order, bodies[item["item_id"]], prices, audio_dir)
            manifest["spend_usd"] = round(manifest["spend_usd"] + cost, 6)
            records.append(record)
            log.write(json.dumps(record, ensure_ascii=False) + "\n")
            log.flush()  # una corrida cortada conserva lo ya sintetizado
            print(f"[{order}/{len(jobs)}] {item['item_id']} r{repetition}: {record['result']}")

    completed = [record for record in records if record["result"] == "completed"]
    with (args.output_dir / "MANIFEST.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["file", "sha256", "bytes"])
        writer.writerows([record["audio"]["file"], record["audio"]["sha256"], record["audio"]["bytes"]] for record in completed)
    manifest.update(
        finished_at=_now(),
        counts={"completed": len(completed), "failed": len(records) - len(completed), "not_sent": len(manifest["not_sent"])},
        cost_basis={basis: sum(1 for record in records if record["cost_basis"] == basis) for basis in ("usage", "worst_case", "not_billed")},
        audio_seconds=round(sum(record["audio"]["duration_s"] or 0 for record in completed), 3),
        attempts_sha256=_sha256_file(args.output_dir / "attempts.jsonl"),
        manifest_csv_sha256=_sha256_file(args.output_dir / "MANIFEST.csv"),
    )
    _write_json(args.output_dir / "manifest.json", manifest)
    print(f"Completadas {manifest['counts']['completed']}, fallidas {manifest['counts']['failed']}, sin enviar "
          f"{manifest['counts']['not_sent']}; gasto registrado USD {manifest['spend_usd']} → {args.output_dir}")
    return 0 if manifest["counts"]["completed"] == len(jobs) else 1


def main(argv: list[str] | None = None, *, http_client: httpx.Client | None = None,
         sleep: Callable[[float], None] = time.sleep) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    voice = commands.add_parser("create-voice", help="Crea la voz con Voice Design (§2.2).")
    voice.add_argument("--output-dir", type=Path, required=True)
    voice.add_argument("--execute", action="store_true", help="Llama a la API real (cuesta dinero).")
    voice.add_argument("--language-code", default=None,
                       help="Variante V2 del humo: language_code en el nivel de voice (p. ej. es-419); por defecto no se envía.")

    synth = commands.add_parser("synthesize", help="Sintetiza los ítems de un corpus (§2.5, §2.6 y §8).")
    synth.add_argument("--corpus", type=Path, required=True, help="corpus.json de build_audio_corpus.py o un archivo de igual forma.")
    synth.add_argument("--voice", type=Path, default=None, help="voice.json de create-voice (obligatorio con --execute).")
    synth.add_argument("--output-dir", type=Path, required=True)
    synth.add_argument("--items", default=None, help="Identificadores separados por comas (por defecto, todos).")
    synth.add_argument("--jobs", default=None,
                       help="Solo estas síntesis, como ítem:repetición separados por comas (p. ej. C-05:2,L1-07:1), "
                            "para completar una corrida; excluye --items.")
    synth.add_argument("--repetitions", type=int, default=DEFAULT_REPETITIONS)
    synth.add_argument("--seed", type=int, default=DEFAULT_SEED, help="Semilla del orden (§2.5).")
    synth.add_argument("--words-per-minute", type=float, default=DEFAULT_WORDS_PER_MINUTE,
                       help="Tasa de habla supuesta para la estimación (§7.1).")
    synth.add_argument("--input-price", type=float, default=None, help="USD por millón de tokens de entrada.")
    synth.add_argument("--output-price", type=float, default=None, help="USD por millón de tokens de salida.")
    synth.add_argument("--execute", action="store_true", help="Llama a la API real (cuesta dinero).")
    synth.add_argument("--spend-cap-usd", type=float, default=None)
    args = parser.parse_args(argv)

    if args.command == "create-voice":
        return create_voice(args, http_client, sleep)
    if args.command == "synthesize":
        return synthesize(args, http_client, sleep)
    raise AssertionError(args.command)


if __name__ == "__main__":
    raise SystemExit(main())
