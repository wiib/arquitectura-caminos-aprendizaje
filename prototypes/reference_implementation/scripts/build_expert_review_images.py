#!/usr/bin/env python3
"""
Genera las imágenes del bloque de medios de la revisión con expertos (EXPERT_REVIEW_PROTOCOL.md, v0.3).

La selección es determinista y no depende de leer los candidatos: un espacio `MEDIA` de GPT6 Luna y tres de
DeepSeek, de objetivos de Matemática distintos entre sí y distintos del de Luna. Cada espacio recibe un solo
intento: la imagen que salga, buena o mala, es la que ven los expertos. Solo se repite una llamada cuando el
proveedor no llegó a producir nada por un fallo de transporte o de disponibilidad.

Sin --execute no llama a ningún proveedor ni escribe archivos: imprime la selección.
"""

import argparse
import hashlib
import json
import random
import sys
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Sequence

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from src.cloud_generation_service.config import settings  # noqa: E402
from src.cloud_generation_service.llm.client_factory import build_image_generator  # noqa: E402
from src.cloud_generation_service.llm.image_base import (  # noqa: E402
    ImageGenerationError,
    ImageGenerator,
    ImageProviderTransientError,
)
from src.cloud_generation_service.llm.image_prompt import (  # noqa: E402
    IMAGE_PROMPT_VERSION,
    build_image_prompt,
    prompt_sha256,
)
from manual_skeleton_first_eval import _git_state, _now  # noqa: E402

DEFAULT_BANK = REPO_ROOT / "data" / "results" / "model_selection_2026-11-03"
DEFAULT_SEED = 20261105
PRIMARY_MODEL_DIR = "openai__gpt-6-luna"
SECONDARY_MODEL_DIR = "deepseek__deepseek-flash"
SECONDARY_COUNT = 3
MAX_ATTEMPTS = 3
# Costo supuesto antes de la primera respuesta: la mediana del cribado E-17.
INITIAL_COST_ESTIMATE_USD = 0.014
BUNDLE_NAME = "bundle_skeleton_first.json"
AUDITED_SOURCES = (
    "scripts/build_expert_review_images.py",
    "src/cloud_generation_service/llm/image_prompt.py",
    "src/cloud_generation_service/llm/openai_image_client.py",
)


@dataclass(frozen=True)
class Slot:
    objective_id: str
    run: int
    model_dir: str
    node_id: str
    node_title: str
    artifact_id: str
    block_id: str
    target_level: str
    description: str
    purpose: str
    alt_text: str
    bundle_sha256: str


def collect_slots(bank: Path, model_dir: str) -> List[Slot]:
    """Espacios `MEDIA` de imagen de los caminos de Matemática de un modelo, en orden estable."""
    slots: List[Slot] = []
    for path in sorted(bank.glob(f"math-*/run_*/{model_dir}/{BUNDLE_NAME}")):
        raw = path.read_bytes()
        bundle = json.loads(raw)
        digest = hashlib.sha256(raw).hexdigest()
        for node in bundle["nodes"]:
            for artifact in node["artifacts"]:
                for block in artifact["content_payload"].get("blocks") or []:
                    if block["kind"] != "MEDIA" or block["media_kind"] != "IMAGE":
                        continue
                    slots.append(
                        Slot(
                            objective_id=path.parts[-4],
                            run=int(path.parts[-3].removeprefix("run_")),
                            model_dir=model_dir,
                            node_id=node["node_id"],
                            node_title=node["title"],
                            artifact_id=artifact["artifact_id"],
                            block_id=block["block_id"],
                            target_level=bundle["curriculum_metadata"]["target_level"],
                            description=block["request"]["description"],
                            purpose=block["request"]["purpose"],
                            alt_text=block["accessibility"]["alt_text"],
                            bundle_sha256=digest,
                        )
                    )
    return slots


def select_slots(primary: Sequence[Slot], secondary: Sequence[Slot], seed: int) -> List[Slot]:
    """Un espacio del modelo elegido y tres de otro finalista, en objetivos distintos, en orden aleatorio."""
    if not primary:
        raise ValueError("El modelo principal no tiene espacios de imagen en Matemática.")
    rng = random.Random(seed)
    chosen = rng.choice(list(primary))

    by_objective: Dict[str, List[Slot]] = defaultdict(list)
    for slot in secondary:
        if slot.objective_id != chosen.objective_id:
            by_objective[slot.objective_id].append(slot)
    if len(by_objective) < SECONDARY_COUNT:
        raise ValueError(f"Se necesitan {SECONDARY_COUNT} objetivos con espacios; hay {len(by_objective)}.")

    selected = [chosen]
    for objective in rng.sample(sorted(by_objective), SECONDARY_COUNT):
        selected.append(rng.choice(by_objective[objective]))
    rng.shuffle(selected)
    return selected


def prompt_for(slot: Slot) -> str:
    """El mismo prompt que arma `MediaService.generate` para este espacio."""
    return build_image_prompt(slot.description, slot.purpose, slot.node_title, slot.target_level)


def _source_hashes() -> Dict[str, str]:
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in AUDITED_SOURCES}


def _save(manifest: Dict[str, Any], out_dir: Path) -> None:
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def generate_all(
    slots: Sequence[Slot], generator: ImageGenerator, out_dir: Path, spend_cap_usd: float, seed: int
) -> Dict[str, Any]:
    """Genera un intento por espacio, guarda cada imagen y actualiza el manifiesto después de cada una."""
    out_dir.mkdir(parents=True, exist_ok=False)
    manifest: Dict[str, Any] = {
        "protocol": "EXPERT_REVIEW_PROTOCOL.md v0.3 (borrador)",
        "started_at": _now(),
        "seed": seed,
        "code": _git_state(),
        "source_sha256": _source_hashes(),
        "prompt_version": IMAGE_PROMPT_VERSION,
        "generator": {
            "model": getattr(generator, "model", None),
            "size": getattr(generator, "size", None),
            "quality": getattr(generator, "quality", None),
        },
        "spend_cap_usd": spend_cap_usd,
        "spent_usd": 0.0,
        "images": [],
    }
    _save(manifest, out_dir)

    per_image = INITIAL_COST_ESTIMATE_USD
    spent = 0.0
    for index, slot in enumerate(slots, start=1):
        label = f"I{index}"
        prompt = prompt_for(slot)
        record: Dict[str, Any] = {
            "label": label,
            "slot": asdict(slot),
            "prompt": prompt,
            "prompt_sha256": prompt_sha256(prompt),
            "attempts": [],
            "status": "pending",
        }
        manifest["images"].append(record)

        for attempt in range(1, MAX_ATTEMPTS + 1):
            if spent + per_image > spend_cap_usd:
                record["status"] = "skipped_spend_cap"
                break
            try:
                result = generator.generate(prompt)
            except ImageProviderTransientError as exc:
                record["attempts"].append({"attempt": attempt, "at": _now(), "error": str(exc), "transient": True})
                record["status"] = "failed_transient"
                continue
            except ImageGenerationError as exc:
                record["attempts"].append({"attempt": attempt, "at": _now(), "error": str(exc), "transient": False})
                record["status"] = "failed_provider"
                break

            cost = result.estimated_cost_usd
            if cost is not None:
                spent = round(spent + cost, 6)
                per_image = max(per_image, cost)
            file_name = f"{label}.png"
            (out_dir / file_name).write_bytes(result.data)
            record["attempts"].append(
                {
                    "attempt": attempt,
                    "at": _now(),
                    "estimated_cost_usd": cost,
                    "latency_seconds": result.latency_seconds,
                    "input_tokens": result.input_tokens,
                    "output_tokens": result.output_tokens,
                }
            )
            record.update(status="generated", file=file_name, sha256=hashlib.sha256(result.data).hexdigest())
            break

        manifest["spent_usd"] = spent
        _save(manifest, out_dir)

    manifest["finished_at"] = _now()
    _save(manifest, out_dir)
    return manifest


def main(argv: Sequence[str] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--bank", type=Path, default=DEFAULT_BANK)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output-dir", type=Path, help="Directorio nuevo; la corrida no sobrescribe evidencia.")
    parser.add_argument("--spend-cap-usd", type=float, default=0.10)
    parser.add_argument("--execute", action="store_true", help="Llama al proveedor; cuesta dinero.")
    args = parser.parse_args(argv)

    selected = select_slots(
        collect_slots(args.bank, PRIMARY_MODEL_DIR), collect_slots(args.bank, SECONDARY_MODEL_DIR), args.seed
    )
    for index, slot in enumerate(selected, start=1):
        print(f"I{index}: {slot.model_dir} {slot.objective_id} run_{slot.run} {slot.block_id}")
    if not args.execute:
        print("Sin --execute no se llamó al proveedor.")
        return 0

    if args.output_dir is None:
        parser.error("--execute requiere --output-dir")
    if args.output_dir.exists():
        parser.error(f"{args.output_dir} ya existe; las corridas van a un directorio nuevo.")
    generator = build_image_generator(settings)
    if generator is None:
        parser.error("Falta OPENAI_IMAGE_MODEL u OPENAI_API_KEY.")

    manifest = generate_all(selected, generator, args.output_dir, args.spend_cap_usd, args.seed)
    for image in manifest["images"]:
        print(image["label"], image["status"], image["attempts"][-1] if image["attempts"] else "")
    print(f"Gasto estimado: USD {manifest['spent_usd']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
