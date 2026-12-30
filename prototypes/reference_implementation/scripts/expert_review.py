#!/usr/bin/env python3
"""
Selección del material y análisis de la revisión con expertos (EXPERT_REVIEW_PROTOCOL.md, `ER-R3`). Sin llamadas a
modelos.

1. ``build``: aplica la regla de la §4.1 con una semilla fija y escribe en un directorio nuevo el material que ven los
   expertos (``material.json``, sin modelo ni proveedor), el orden de presentación (``orden.json``), las imágenes del
   camino de demostración (``imagenes/``, §4.3), las plantillas de respuesta, de pasos y de notas del observador, y el
   manifiesto del equipo (``manifest.json``, con la procedencia de cada unidad).
2. ``coding-sheet``: lista cada comentario libre de los expertos y cada nota del observador sobre los caminos
   (``comentarios.csv``, con un identificador estable) y escribe las hojas de codificación en blanco de los dos
   codificadores (``codificacion_A.csv``, ``codificacion_B.csv``) y la conciliada (``codificacion_conciliada.csv``),
   según la §6, punto 8 (`RD-22`). Los problemas del recorrido por el portal no entran: tratan del portal.
3. ``analyze``: comprueba las respuestas y calcula lo que fija la §6, sin ICC, sin kappa y sin veredicto sobre RNF-09.
   Con las tres hojas de codificación añade los conteos del punto 8 y la tabla de triangulación del punto 9
   (`RD-21`, ``triangulacion.csv``), que no cambia el indicador.

Con ``--trial``, ``build`` usa otra repetición del banco, ajena a la muestra, para la prueba cronometrada (`ER-R6`).

Cada fila de una hoja de codificación es un par (comentario, categoría) con su gravedad. Para codificar un comentario
en una segunda categoría se duplica su fila y se cambia la categoría.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/expert_review.py build --showcase <camino de demostración> --output-dir <carpeta nueva>
    ../../.venv/bin/python scripts/expert_review.py coding-sheet --review-dir <carpeta del build> \
        --responses respuestas.csv --notas notas_demostracion.csv [--perfil perfil.csv] --output-dir <carpeta nueva>
    ../../.venv/bin/python scripts/expert_review.py analyze --review-dir <carpeta del build> \
        --responses respuestas.csv --portal portal.csv --notas notas_demostracion.csv --output-dir <carpeta nueva> \
        [--perfil perfil.csv --codificacion-a codificacion_A.csv --codificacion-b codificacion_B.csv \
         --codificacion-conciliada codificacion_conciliada.csv \
         --error-review <sm_p6.json> --bank <banco> --judge-items <items.jsonl>]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import random
import re
import statistics
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from analyze_model_selection import path_metrics  # noqa: E402
from manual_skeleton_first_eval import _git_state, _now  # noqa: E402

RESULTS = REPO_ROOT / "data" / "results"
DEFAULT_BANK = RESULTS / "model_selection_2026-11-03"
DEFAULT_GOLDEN = RESULTS / "golden_set_2026-10-21.json"
DEFAULT_JUDGE_ITEMS = RESULTS / "judge_2026-11-04" / "items.jsonl"
DEFAULT_ERROR_REVIEW = RESULTS / "error_review_2026-11-04_analysis" / "sm_p6.json"
DEFAULT_SEEDS = ROOT / "src" / "cloud_generation_service" / "rag" / "curriculum_data" / "seed_math_egb.json"

SEED = 20261105
MODEL_ID = "openai:gpt-6-luna"
MODEL_DIR = "openai__gpt-6-luna"
REPETITIONS = (1, 2, 3)
OBJECTIVE_COUNT = 6
BUNDLE_NAME = "bundle_skeleton_first.json"

ASSESSMENT = "FORMATIVE_ASSESSMENT"
PRACTICE = "PRACTICE_EXERCISE"
SHEET_SOURCES = ("THEORETICAL_EXPLANATION", "WORKED_EXAMPLE")

BLOOM_LABELS = {
    "REMEMBER": "Recordar",
    "UNDERSTAND": "Comprender",
    "APPLY": "Aplicar",
    "ANALYZE": "Analizar",
    "EVALUATE": "Evaluar",
    "CREATE": "Crear",
}
GRADE_LABELS = {"EGB_SUPERIOR_8VO": "8.º EGB", "EGB_SUPERIOR_9NO": "9.º EGB", "EGB_SUPERIOR_10MO": "10.º EGB"}
# Mismas etiquetas que TEXT_ROLE_LABELS del portal.
ROLE_LABELS = {
    "INTRO": "Introducción",
    "CONTEXT": "Situación cotidiana",
    "DEFINITION": "Definición",
    "EXPLANATION": "Explicación",
    "PROBLEM": "Enunciado del problema",
    "COMMON_MISTAKE": "Error frecuente",
    "SUMMARY": "Resumen",
}

# Mismas etiquetas que ARTIFACT_TYPE_OPTIONS del portal.
ARTIFACT_LABELS = {
    "THEORETICAL_EXPLANATION": "Explicación",
    "CONTEXTUAL_ANALOGY": "Analogía",
    "WORKED_EXAMPLE": "Ejemplo resuelto",
    "PRACTICE_EXERCISE": "Ejercicio",
    "FORMATIVE_ASSESSMENT": "Evaluación",
    "VIDEO_LESSON": "Video",
}
# Camino de demostración (§4.3 y PLAN-expert-review-showcase.md).
SHOWCASE_OWNER = "docente.demo"
SHOWCASE_PARTS = ("drafts", "media", "plans")  # materials/ solo si hay video final (CD-17)
SHOWCASE_IMAGES_DIR = "imagenes"

EXPERTS = ("E1", "E2", "E3")
# §11 del protocolo (2026-12-01), fijado antes de recibir respuestas de E2 y E3: E2 responde a distancia, sin recorrido
# por el portal ni SUS; E3 hace la sesión completa con una copia del formulario de E1 y, por eso, con su orden.
REMOTE_EXPERTS = ("E2",)
ORDER_SOURCE = {"E3": "E1"}
REMOTE_NOTE = "No aplica: respondió a distancia, sin recorrido por el portal ni SUS (§11 del protocolo, 2026-12-01)."
NOT_RATED = "NPV"
MAP_ITEMS = ("1.1", "1.2a", "1.2b")
SHEET_SCALE_ITEMS = ("2.1", "2.2", "2.3", "2.4", "2.5")
ERROR_ITEM = "2.6"
IMAGE_DECISION_ITEM = "3.1"
IMAGE_SCALE_ITEM = "3.2"
VIDEO_DECISION_ITEM = "3.3"
VIDEO_SCALE_ITEM = "3.4"
SCALE_ITEMS = MAP_ITEMS + SHEET_SCALE_ITEMS + (IMAGE_SCALE_ITEM, VIDEO_SCALE_ITEM)
ITEM_NAMES = {
    "1.1": "Alineación (mapa)",
    "1.2a": "Progresión cognitiva (mapa)",
    "1.2b": "Correspondencia de los niveles declarados (mapa)",
    "2.1": "Claridad",
    "2.2": "Evaluación formativa",
    "2.3": "Errores conceptuales",
    "2.4": "Disposición para el uso en el aula",
    "2.5": "Alineación (ficha)",
    "3.2": "Apoyo al propósito (imagen)",
    "3.4": "Apoyo al propósito (video)",
}
RNF10_ITEMS = {"alineacion": "1.1", "gradacion": "1.2a", "claridad": "2.1"}
RNF10_REFERENCE = 4.0
IMAGE_DECISIONS = ("ACEPTAR", "ACEPTAR_CON_AJUSTES", "REEMPLAZAR", "QUITAR")
ERROR_ANSWERS = ("NO", "SI")
SUS_UNIT = "SUS"
SUS_ITEMS = tuple(f"s{number}" for number in range(1, 11))

PORTAL_STEPS = (
    "crear_plan",
    "revisar_estructura",
    "aprobar_estructura",
    "materializar",
    "revisar_contenido",
    "aprobar",
)
PORTAL_RESULTS = ("SIN_AYUDA", "CON_AYUDA", "NO_COMPLETADO")
PORTAL_TEACHER_ANSWERS = ("SI", "CON_DIFICULTAD", "NO")

RESPONSE_FIELDS = ["experto", "unidad", "item", "valor", "comentario"]
PORTAL_FIELDS = ["experto", "paso", "resultado", "segundos", "docente_podria", "problemas"]
ERROR_FIELDS = ["experto", "unidad", "comentario", "clasificacion"]
NOTE_FIELDS = ["experto", "elemento", "comentario"]
NOTE_ELEMENTS = ("VIDEO", "FIGURA", "OTRO")

# Codificación de comentarios (§6, punto 8, `RD-22`).
PROFILE_FIELDS = ["experto", "pregunta", "respuesta"]
# Preguntas abiertas del cierre que recibe ``perfil.csv`` (mismos títulos que en expert_review_forms.py). La pregunta
# sobre el portal no entra: trata del portal, no de los caminos.
CLOSING_COMMENTS = {
    "c4": "¿Hubo algo que le impidiera valorar bien el material?",
    "c5": "¿Qué cambiaría primero en estos caminos antes de usarlos en clase?",
}
CLOSING_UNIT = "CIERRE"
OBSERVER_UNIT = "DEMOSTRACION"
SOURCE_EXPERT = "EXPERTO"
SOURCE_OBSERVER = "OBSERVADOR"
COMMENT_FIELDS = ["id", "fuente", "experto", "unidad", "item", "texto"]
CODING_FIELDS = COMMENT_FIELDS + ["categoria", "gravedad"]
CODERS = ("A", "B")
CATEGORIES = {
    "ALINEACION": "Alineación",
    "GRADACION": "Gradación",
    "CLARIDAD": "Claridad",
    "ERROR_CONTENIDO": "Error de contenido",
    "OTRO": "Otro",
}
SEVERITIES = {
    "LEVE": "No impide usar el material.",
    "MODERADA": "Hay que corregirlo antes de usarlo en el aula.",
    "GRAVE": "Error de contenido o desalineación que impide usarlo.",
}

# Triangulación (§6, punto 9, `RD-21`).
NOT_APPLICABLE = "no aplica"
NOT_COVERED = "no cubierto"
ARM = "skeleton_first"
VALIDITY_NOTE_ROW = "nota_validez"
TRIANGULATION_ROWS = {
    # fila: (categoría de comentario, ítems de la §5.1 con el del indicador primero, ¿entra en el indicador?)
    "alineacion": ("ALINEACION", ("1.1", "2.5"), True),
    "gradacion": ("GRADACION", ("1.2a", "1.2b"), True),
    "claridad": ("CLARIDAD", ("2.1",), True),
    "error_contenido": ("ERROR_CONTENIDO", (), False),
}
TRIANGULATION_FIELDS = [
    "fila", "en_indicador", "puntuaciones_expertos", "comentarios_codificados", "revision_de_errores",
    "comprobaciones_automaticas",
]
KEY_CHECK_VALUES = ("coincide", "no_coincide", "no_calculable", "no_aplica")


class ExpertReviewError(ValueError):
    """El banco, el material o las respuestas no cumplen lo que fija el protocolo."""


# ------------------------------------------------------------------ fuentes
def judged_runs(items_path: Path, model_id: str = MODEL_ID) -> Dict[str, int]:
    """Repetición juzgada de cada objetivo para el modelo: la muestra de la revisión (§4)."""
    runs: Dict[str, int] = {}
    with items_path.open(encoding="utf-8") as handle:
        for line in handle:
            item = json.loads(line)
            if item["model"] == model_id:
                runs[item["objective_id"]] = int(item["run_index"])
    return runs


def trial_run(judged: int) -> int:
    """Repetición ajena a la muestra para la prueba cronometrada."""
    return next(run for run in REPETITIONS if run != judged)


def math_objectives(golden_path: Path) -> Dict[str, Dict[str, Any]]:
    golden = json.loads(golden_path.read_text(encoding="utf-8"))
    objectives = {o["objective_id"]: o for o in golden["objectives"] if o["subject"] == "MATHEMATICS"}
    if len(objectives) != OBJECTIVE_COUNT:
        raise ExpertReviewError(f"Se esperaban {OBJECTIVE_COUNT} objetivos de Matemática; hay {len(objectives)}.")
    return objectives


def skill_texts(seeds_path: Path) -> Dict[str, str]:
    """Texto de cada destreza, sin el criterio de evaluación que lo acompaña en el corpus."""
    texts: Dict[str, str] = {}
    for fragment in json.loads(seeds_path.read_text(encoding="utf-8")):
        match = re.search(
            r"Destreza con Criterio de Desempeño [^:]+:\s*(.*?)\s*Criterio de evaluación", fragment["content_text"], re.S
        )
        if match is None:
            raise ExpertReviewError(f"No se reconoce el texto de la destreza {fragment['curriculum_standard_code']}.")
        texts[fragment["curriculum_standard_code"]] = match.group(1)
    return texts


def load_path(bank: Path, objective_id: str, run: int) -> Tuple[Dict[str, Any], str, str]:
    path = bank / objective_id / f"run_{run}" / MODEL_DIR / BUNDLE_NAME
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest(), path.relative_to(bank).as_posix()


# ------------------------------------------------------------------ presentación
def render_artifact(artifact: Mapping[str, Any]) -> Dict[str, Any]:
    """Texto del artefacto como lo vería el estudiante, más respuesta y retroalimentación; sin campos internos."""
    payload = artifact["content_payload"]
    blocks = payload.get("blocks")
    if not blocks:
        raise ExpertReviewError(f"El artefacto {artifact['artifact_id']} no tiene bloques.")
    rendered: List[Dict[str, Any]] = []
    for block in blocks:
        kind = block["kind"]
        if kind == "TEXT":
            rendered.append({"tipo": "texto", "etiqueta": ROLE_LABELS[block["role"]], "texto": block["text"]})
        elif kind == "STEPS":
            rendered.append(
                {
                    "tipo": "pasos",
                    "pasos": [
                        {"titulo": step["label"], "texto": step["text"], "expresion": step.get("expression")}
                        for step in block["steps"]
                    ],
                    "resultado": block.get("final_answer"),
                }
            )
        elif kind == "QUESTION":
            rubric = block["rubric"]
            rendered.append(
                {
                    "tipo": "pregunta",
                    "enunciado": rubric["question_prompt"],
                    "opciones": [
                        {
                            "texto": option["text"],
                            "correcta": option["is_correct"],
                            "retroalimentacion": option["pedagogical_explanation"],
                        }
                        for option in rubric["options"]
                    ],
                }
            )
        else:
            # La §4.1 declara que la muestra no contiene VISUAL ni MEDIA: si aparece uno, el protocolo está mal.
            raise ExpertReviewError(f"Bloque {kind} en {artifact['artifact_id']}: el protocolo no prevé mostrarlo.")
    return {"bloques": rendered, "pistas": list(payload.get("hints") or [])}


def _first_of_type(node: Mapping[str, Any], artifact_type: str) -> Optional[Mapping[str, Any]]:
    return next((a for a in node["artifacts"] if a["artifact_type"] == artifact_type), None)


def node_exercise(node: Mapping[str, Any]) -> Optional[Dict[str, str]]:
    """Enunciado de la primera evaluación del nodo o, si no tiene, de su primera práctica (§4)."""
    for artifact_type, label in ((ASSESSMENT, "Evaluación"), (PRACTICE, "Práctica")):
        artifact = _first_of_type(node, artifact_type)
        if artifact is not None:
            return {"tipo": label, "enunciado": artifact["content_payload"]["text_content"]}
    return None


def _header(bundle: Mapping[str, Any], objective: Mapping[str, Any], skills: Mapping[str, str]) -> Dict[str, str]:
    metadata = bundle["curriculum_metadata"]
    return {
        "objetivo": metadata["learning_objective"],
        "grado_materia": f"{GRADE_LABELS[metadata['target_level']]}, Matemática",
        "destreza": skills[objective["curriculum_standard_code"]],
    }


def build_map(code: str, bundle: Mapping[str, Any], objective: Mapping[str, Any], skills: Mapping[str, str]) -> Dict[str, Any]:
    return {
        "codigo": code,
        **_header(bundle, objective, skills),
        "nodos": [
            {"titulo": node["title"], "bloom": BLOOM_LABELS[node["bloom_level"]], "ejercicio": node_exercise(node)}
            for node in bundle["nodes"]
        ],
    }


# ------------------------------------------------------------------ selección (§4.1)
def sheet_candidates(bundle: Mapping[str, Any]) -> List[Tuple[Mapping[str, Any], Mapping[str, Any], List[Mapping[str, Any]]]]:
    """Cada evaluación con el nodo más cercano, el suyo o uno anterior, que tenga explicación o ejemplo resuelto."""
    nodes = bundle["nodes"]
    candidates = []
    for index, node in enumerate(nodes):
        for artifact in node["artifacts"]:
            if artifact["artifact_type"] != ASSESSMENT:
                continue
            for earlier in range(index, -1, -1):
                sources = [a for a in nodes[earlier]["artifacts"] if a["artifact_type"] in SHEET_SOURCES]
                if sources:
                    candidates.append((artifact, nodes[earlier], sources))
                    break
    return candidates


def select_sheet(bundle: Mapping[str, Any], rng: random.Random) -> Tuple[Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]]:
    candidates = sheet_candidates(bundle)
    if not candidates:
        raise ExpertReviewError("Un camino no tiene ninguna evaluación con explicación o ejemplo resuelto.")
    assessment, source_node, sources = rng.choice(candidates)
    return assessment, source_node, rng.choice(sources)


def _showcase_draft(showcase_dir: Path) -> Tuple[Path, Dict[str, Any]]:
    for part in SHOWCASE_PARTS:
        if not (showcase_dir / part).is_dir():
            raise ExpertReviewError(f"Al camino de demostración le falta {part}/.")
    drafts = sorted((showcase_dir / "drafts").glob("*.json"))
    if len(drafts) != 1:
        raise ExpertReviewError(f"El camino de demostración debe tener un solo borrador; tiene {len(drafts)}.")
    draft = json.loads(drafts[0].read_text(encoding="utf-8"))
    if draft.get("owner_id") != SHOWCASE_OWNER:
        raise ExpertReviewError(f"El borrador de demostración debe pertenecer a {SHOWCASE_OWNER} (CD-11).")
    if draft.get("status") == "APPROVED":
        raise ExpertReviewError("El borrador de demostración no debe estar aprobado.")
    return drafts[0], draft


def _showcase_video(showcase_dir: Path, draft_id: str, material_id: str, where: str) -> Tuple[Dict[str, Any], Path]:
    """Video final subido con «Subir video final» (CD-17): material FINAL de video del borrador, sin cambios."""
    meta_path = showcase_dir / "materials" / material_id / "meta.json"
    if not meta_path.exists():
        raise ExpertReviewError(f"Falta el material del video del {where}.")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta["role"] != "FINAL" or meta["kind"] != "VIDEO" or meta.get("draft_id") != draft_id:
        raise ExpertReviewError(f"El material del {where} no es un video final de este borrador.")
    video_file = showcase_dir / "materials" / material_id / meta["filename"]
    if hashlib.sha256(video_file.read_bytes()).hexdigest() != meta["sha256"]:
        raise ExpertReviewError(f"El video del {where} no coincide con su resumen.")
    return meta, video_file


def load_showcase(showcase_dir: Path) -> Tuple[List[Dict[str, str]], Dict[str, Any], List[Path], List[Dict[str, str]]]:
    """Imágenes y videos del camino de demostración en orden de nodos, con su procedencia y los archivos de imagen.

    Cada espacio de imagen debe tener una imagen generada (no subida), aceptada por regla (CD-8) y que coincida con
    su resumen SHA-256. Un video es unidad del formulario solo si el docente subió el video final (CD-15); la guía sola
    y la figura se cuentan para el manifiesto y no se valoran.
    """
    draft_path, draft = _showcase_draft(showcase_dir)
    images: List[Dict[str, str]] = []
    video_units: List[Dict[str, str]] = []
    sources: List[Dict[str, Any]] = []
    video_sources: List[Dict[str, Any]] = []
    files: List[Path] = []
    videos = figures = 0
    for node_index, node in enumerate(draft["bundle"]["nodes"], start=1):
        for artifact in node["artifacts"]:
            payload = artifact["content_payload"]
            if artifact["artifact_type"] == "VIDEO_LESSON" and payload.get("video_brief"):
                videos += 1
            if artifact["artifact_type"] == "VIDEO_LESSON" and payload.get("media_material_id"):
                code = f"V{len(video_units) + 1}"
                meta, video_file = _showcase_video(
                    showcase_dir, draft["draft_id"], payload["media_material_id"], f"nodo {node_index}"
                )
                video_units.append(
                    {"codigo": code, "nodo": f"{node_index}. {node['title']}", "recurso": ARTIFACT_LABELS["VIDEO_LESSON"]}
                )
                video_sources.append(
                    {
                        "codigo": code,
                        "material_id": meta["material_id"],
                        "node_id": node["node_id"],
                        "artifact_id": artifact["artifact_id"],
                        "archivo": meta["filename"],
                        "sha256": meta["sha256"],
                        "size_bytes": meta["size_bytes"],
                    }
                )
            for block in payload.get("blocks") or []:
                if block["kind"] == "VISUAL":
                    figures += 1
                if block["kind"] != "MEDIA" or block["media_kind"] != "IMAGE":
                    continue
                code = f"I{len(images) + 1}"
                where = f"nodo {node_index}, {block.get('block_id')}"
                if not block.get("asset"):
                    raise ExpertReviewError(f"El espacio de imagen del {where} no tiene imagen.")
                asset_id = block["asset"]["asset_id"]
                meta = json.loads((showcase_dir / "media" / asset_id / "meta.json").read_text(encoding="utf-8"))
                if meta["status"] != "ACCEPTED":
                    raise ExpertReviewError(f"La imagen del {where} no está aceptada: {meta['status']} (CD-8).")
                if meta["origin"] != "AI_GENERATED":
                    raise ExpertReviewError(f"La imagen del {where} no es generada: {meta['origin']} (CD-4).")
                image_file = showcase_dir / "media" / asset_id / meta["filename"]
                digest = hashlib.sha256(image_file.read_bytes()).hexdigest()
                if digest != meta["sha256"]:
                    raise ExpertReviewError(f"La imagen del {where} no coincide con su resumen.")
                images.append(
                    {
                        "codigo": code,
                        "archivo": f"{code}{image_file.suffix}",
                        "nodo": f"{node_index}. {node['title']}",
                        "recurso": ARTIFACT_LABELS.get(artifact["artifact_type"], artifact["artifact_type"]),
                    }
                )
                sources.append(
                    {
                        "codigo": code,
                        "asset_id": asset_id,
                        "node_id": node["node_id"],
                        "artifact_id": artifact["artifact_id"],
                        "block_id": block.get("block_id"),
                        "descripcion": block["request"]["description"],
                        "proposito": block["request"]["purpose"],
                        "sha256": digest,
                        "provenance": meta.get("provenance"),
                    }
                )
                files.append(image_file)
    if not images:
        raise ExpertReviewError("El camino de demostración no tiene imágenes.")
    provenance = {
        "directorio": showcase_dir.name,
        "draft_id": draft["draft_id"],
        "borrador_sha256": sha256_file(draft_path),
        "contenido": {
            "imagenes": len(images), "guias_de_video": videos, "videos_subidos": len(video_units), "figuras": figures
        },
        "imagenes": sources,
        "videos": video_sources,
    }
    return images, provenance, files, video_units


def presentation_order(material: Mapping[str, Any], seed: int) -> Dict[str, Dict[str, List[str]]]:
    """Orden aleatorio de mapas y fichas para `E1`; `E2` recibe el inverso. Las imágenes van en el orden de los nodos,
    el mismo para los dos, porque se ven en el portal (§4.2)."""
    rng = random.Random(f"{seed}:orden")
    first: Dict[str, List[str]] = {}
    for section in ("mapas", "fichas"):
        codes = [unit["codigo"] for unit in material[section]]
        rng.shuffle(codes)
        first[section] = codes
    fixed = {section: [unit["codigo"] for unit in material[section]] for section in ("imagenes", "videos")}
    return {
        "E1": {**first, **fixed},
        "E2": {**{section: list(reversed(codes)) for section, codes in first.items()}, **{s: list(c) for s, c in fixed.items()}},
    }


def build_material(
    objectives: Mapping[str, Mapping[str, Any]],
    runs: Mapping[str, int],
    bank: Path,
    skills: Mapping[str, str],
    images: Sequence[Mapping[str, str]],
    seed: int,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Material de los expertos y procedencia para el equipo, por separado."""
    ids = sorted(objectives)
    loaded = {objective: load_path(bank, objective, runs[objective]) for objective in ids}

    rng = random.Random(seed)
    shuffled = list(ids)
    rng.shuffle(shuffled)
    sheet_objectives, task_objective = shuffled[:2], shuffled[2]

    map_codes = {objective: f"M{index:02d}" for index, objective in enumerate(ids, start=1)}
    maps = [build_map(map_codes[o], loaded[o][0], objectives[o], skills) for o in ids]

    sheets: List[Dict[str, Any]] = []
    sheet_sources: List[Dict[str, Any]] = []
    for index, objective in enumerate(sheet_objectives, start=1):
        bundle = loaded[objective][0]
        assessment, source_node, source = select_sheet(bundle, rng)
        code = f"F{index}"
        sheets.append(
            {
                "codigo": code,
                **_header(bundle, objectives[objective], skills),
                "contenido": render_artifact(source),
                "evaluacion": render_artifact(assessment),
            }
        )
        sheet_sources.append(
            {
                "codigo": code,
                "objective_id": objective,
                "assessment_artifact_id": assessment["artifact_id"],
                "source_artifact_id": source["artifact_id"],
                "source_node_id": source_node["node_id"],
            }
        )

    material = {
        "mapas": maps,
        "fichas": sheets,
        "imagenes": [dict(image) for image in images],
        # La tarea lleva el código de la destreza: el asistente del portal la busca en el currículo oficial.
        "tarea_portal": {
            **_header(loaded[task_objective][0], objectives[task_objective], skills),
            "codigo_destreza": objectives[task_objective]["curriculum_standard_code"],
        },
    }
    provenance = {
        "mapas": {map_codes[o]: {"objective_id": o, "run": runs[o]} for o in ids},
        "fichas": sheet_sources,
        "tarea_portal_objective_id": task_objective,
        "caminos": {o: {"ruta": loaded[o][2], "sha256": loaded[o][1]} for o in ids},
    }
    return material, provenance


# ------------------------------------------------------------------ plantillas
def expert_order(order: Mapping[str, Mapping[str, List[str]]], expert: str) -> Mapping[str, List[str]]:
    """Orden de presentación de un experto; E3 no está en ``orden.json`` (congelado) y recibe el de E1."""
    if expert in order:
        return order[expert]
    source = ORDER_SOURCE.get(expert)
    if source is None or source not in order:
        raise ExpertReviewError(f"{expert} no tiene orden de presentación.")
    return order[source]


def session_experts() -> Tuple[str, ...]:
    """Expertos con sesión, recorrido por el portal y SUS."""
    return tuple(expert for expert in EXPERTS if expert not in REMOTE_EXPERTS)


def response_template(material: Mapping[str, Any], order: Mapping[str, Mapping[str, List[str]]]) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    for expert in EXPERTS:
        expert_units = expert_order(order, expert)
        units: List[Tuple[str, Sequence[str]]] = [
            *((code, MAP_ITEMS) for code in expert_units["mapas"]),
            *((code, SHEET_SCALE_ITEMS + (ERROR_ITEM,)) for code in expert_units["fichas"]),
            *((code, (IMAGE_DECISION_ITEM, IMAGE_SCALE_ITEM)) for code in expert_units["imagenes"]),
            *((code, (VIDEO_DECISION_ITEM, VIDEO_SCALE_ITEM)) for code in expert_units["videos"]),
        ]
        if expert not in REMOTE_EXPERTS:
            units.append((SUS_UNIT, SUS_ITEMS))
        for unit, items in units:
            rows.extend({"experto": expert, "unidad": unit, "item": item, "valor": "", "comentario": ""} for item in items)
    return rows


def notes_template() -> List[Dict[str, str]]:
    """Sin filas: el observador añade una por comentario sobre el video, la figura u otra cosa (guía §7)."""
    return []


def portal_template() -> List[Dict[str, str]]:
    return [
        {"experto": expert, "paso": step, "resultado": "", "segundos": "", "docente_podria": "", "problemas": ""}
        for expert in session_experts()
        for step in PORTAL_STEPS
    ]


def write_csv(path: Path, fields: Sequence[str], rows: Sequence[Mapping[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: Path, fields: Sequence[str]) -> List[Dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if list(reader.fieldnames or []) != list(fields):
            raise ExpertReviewError(f"{path.name}: las columnas deben ser {', '.join(fields)}.")
        return [dict(row) for row in reader]


def write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(args: argparse.Namespace) -> Dict[str, Any]:
    if args.output_dir.exists():
        raise ExpertReviewError(f"{args.output_dir} ya existe; cada construcción va a un directorio nuevo.")
    objectives = math_objectives(args.golden)
    judged = judged_runs(args.judge_items)
    missing = sorted(set(objectives) - set(judged))
    if missing:
        raise ExpertReviewError(f"Objetivos sin repetición juzgada: {', '.join(missing)}.")
    runs = {o: trial_run(judged[o]) if args.trial else judged[o] for o in objectives}

    images, image_provenance, image_files, videos = load_showcase(args.showcase)
    material, provenance = build_material(objectives, runs, args.bank, skill_texts(args.seeds), images, args.seed)
    material["videos"] = videos
    order = presentation_order(material, args.seed)

    args.output_dir.mkdir(parents=True)
    (args.output_dir / SHOWCASE_IMAGES_DIR).mkdir()
    for image, source in zip(images, image_files):
        (args.output_dir / SHOWCASE_IMAGES_DIR / image["archivo"]).write_bytes(source.read_bytes())
    write_json(args.output_dir / "material.json", material)
    write_json(args.output_dir / "orden.json", order)
    write_csv(args.output_dir / "plantilla_respuestas.csv", RESPONSE_FIELDS, response_template(material, order))
    write_csv(args.output_dir / "plantilla_portal.csv", PORTAL_FIELDS, portal_template())
    write_csv(args.output_dir / "notas_demostracion.csv", NOTE_FIELDS, notes_template())
    manifest = {
        "protocol": "EXPERT_REVIEW_PROTOCOL.md v1.0",
        "created_at": _now(),
        "seed": args.seed,
        "trial": args.trial,
        "model": MODEL_ID,
        "code": _git_state(),
        "python": platform.python_version(),
        "script_sha256": sha256_file(Path(__file__).resolve()),
        "camino_de_demostracion": image_provenance,
        **provenance,
    }
    write_json(args.output_dir / "manifest.json", manifest)
    return {"material": material, "manifest": manifest}


# ------------------------------------------------------------------ análisis (§6)
def _expected_items(material: Mapping[str, Any]) -> Dict[Tuple[str, str], str]:
    """Clase de respuesta admitida por cada par (unidad, ítem)."""
    expected: Dict[Tuple[str, str], str] = {}
    for unit in material["mapas"]:
        expected.update({(unit["codigo"], item): "scale" for item in MAP_ITEMS})
    for unit in material["fichas"]:
        expected.update({(unit["codigo"], item): "scale" for item in SHEET_SCALE_ITEMS})
        expected[(unit["codigo"], ERROR_ITEM)] = "error"
    for unit in material["imagenes"]:
        expected[(unit["codigo"], IMAGE_DECISION_ITEM)] = "decision"
        expected[(unit["codigo"], IMAGE_SCALE_ITEM)] = "scale"
    for unit in material.get("videos", []):
        expected[(unit["codigo"], VIDEO_DECISION_ITEM)] = "decision"
        expected[(unit["codigo"], VIDEO_SCALE_ITEM)] = "scale"
    expected.update({(SUS_UNIT, item): "sus" for item in SUS_ITEMS})
    return expected


def _valid(kind: str, value: str) -> bool:
    if kind == "scale":
        return value in {"1", "2", "3", "4", "5", NOT_RATED}
    if kind == "sus":
        return value in {"1", "2", "3", "4", "5"}
    if kind == "decision":
        return value in IMAGE_DECISIONS
    return value in ERROR_ANSWERS


def check_responses(rows: Sequence[Mapping[str, str]], material: Mapping[str, Any]) -> List[Dict[str, str]]:
    """Rechaza filas imposibles; una fila con el valor vacío significa que no se recibió respuesta."""
    expected = _expected_items(material)
    seen: set = set()
    clean: List[Dict[str, str]] = []
    for row in rows:
        key = (row["experto"], row["unidad"], row["item"])
        if row["experto"] not in EXPERTS:
            raise ExpertReviewError(f"Experto desconocido: {row['experto']}.")
        kind = expected.get((row["unidad"], row["item"]))
        if kind is None:
            raise ExpertReviewError(f"Unidad o ítem desconocido: {row['unidad']} {row['item']}.")
        if row["experto"] in REMOTE_EXPERTS and row["unidad"] == SUS_UNIT:
            raise ExpertReviewError(f"{row['experto']} respondió a distancia y no tiene SUS: {' '.join(key)}.")
        if key in seen:
            raise ExpertReviewError(f"Respuesta duplicada: {' '.join(key)}.")
        seen.add(key)
        value = row["valor"].strip()
        if value and not _valid(kind, value):
            raise ExpertReviewError(f"Valor no admitido en {' '.join(key)}: {value}.")
        clean.append({**row, "valor": value})
    return clean


def check_portal(rows: Sequence[Mapping[str, str]]) -> List[Dict[str, str]]:
    seen: set = set()
    clean: List[Dict[str, str]] = []
    for row in rows:
        key = (row["experto"], row["paso"])
        if row["experto"] not in EXPERTS or row["paso"] not in PORTAL_STEPS:
            raise ExpertReviewError(f"Experto o paso desconocido: {' '.join(key)}.")
        if key in seen:
            raise ExpertReviewError(f"Paso duplicado: {' '.join(key)}.")
        seen.add(key)
        if row["experto"] in REMOTE_EXPERTS:
            # portal.csv de la sesión de E1 conserva las filas vacías de E2 de la plantilla; se omiten.
            if any(row[field].strip() for field in ("resultado", "segundos", "docente_podria", "problemas")):
                raise ExpertReviewError(f"{row['experto']} respondió a distancia y no tiene recorrido: {' '.join(key)}.")
            continue
        result, answer = row["resultado"].strip(), row["docente_podria"].strip()
        if result and result not in PORTAL_RESULTS:
            raise ExpertReviewError(f"Resultado no admitido en {' '.join(key)}: {result}.")
        if answer and answer not in PORTAL_TEACHER_ANSWERS:
            raise ExpertReviewError(f"Respuesta no admitida en {' '.join(key)}: {answer}.")
        seconds = row["segundos"].strip()
        if seconds:
            try:
                if float(seconds) < 0:
                    raise ValueError
            except ValueError:
                raise ExpertReviewError(f"Tiempo no admitido en {' '.join(key)}: {seconds}.") from None
        clean.append({**row, "resultado": result, "docente_podria": answer, "segundos": seconds})
    return clean


def check_notes(rows: Sequence[Mapping[str, str]]) -> List[Dict[str, str]]:
    clean: List[Dict[str, str]] = []
    for row in rows:
        if row["experto"] not in session_experts() or row["elemento"] not in NOTE_ELEMENTS:
            raise ExpertReviewError(f"Nota con experto o elemento desconocido: {row['experto']} {row['elemento']}.")
        if not row["comentario"].strip():
            raise ExpertReviewError(f"Nota vacía de {row['experto']} sobre {row['elemento']}.")
        clean.append({**row, "comentario": row["comentario"].strip()})
    return clean


def _expert_summary(rows: Sequence[Mapping[str, str]]) -> Dict[str, Any]:
    numbers = [int(row["valor"]) for row in rows if row["valor"] not in ("", NOT_RATED)]
    counts = Counter(numbers)
    return {
        "n": len(numbers),
        "distribucion": {str(score): counts.get(score, 0) for score in range(1, 6)},
        "mediana": statistics.median(numbers) if numbers else None,
        "minimo": min(numbers) if numbers else None,
        "maximo": max(numbers) if numbers else None,
        "no_puedo_valorar": sum(row["valor"] == NOT_RATED for row in rows),
        "sin_respuesta": sum(row["valor"] == "" for row in rows),
    }


def _agreement(rows: Sequence[Mapping[str, str]]) -> Dict[str, Any]:
    """Acuerdo por cada par de expertos, sobre las unidades que los dos puntuaron (§11, 2026-12-01)."""
    by_unit: Dict[str, Dict[str, int]] = defaultdict(dict)
    for row in rows:
        if row["valor"] not in ("", NOT_RATED):
            by_unit[row["unidad"]][row["experto"]] = int(row["valor"])
    agreement: Dict[str, Any] = {}
    for first, second in combinations(EXPERTS, 2):
        both = [scores for scores in by_unit.values() if first in scores and second in scores]
        agreement[f"{first}-{second}"] = {
            "unidades": len(both),
            "exacto": sum(s[first] == s[second] for s in both),
            "a_un_punto_o_menos": sum(abs(s[first] - s[second]) <= 1 for s in both),
        }
    return agreement


def _mean(values: Sequence[int]) -> Optional[float]:
    return round(statistics.fmean(values), 4) if values else None


def _item_values(rows: Sequence[Mapping[str, str]]) -> List[int]:
    return [int(row["valor"]) for row in rows if row["valor"] not in ("", NOT_RATED)]


def sus_score(answers: Mapping[str, str]) -> Optional[float]:
    """Puntuación estándar del SUS; sin las diez respuestas no se calcula, porque el protocolo no imputa (§6)."""
    if any(not answers.get(item) for item in SUS_ITEMS):
        return None
    total = sum(
        int(answers[item]) - 1 if number % 2 == 1 else 5 - int(answers[item])
        for number, item in enumerate(SUS_ITEMS, start=1)
    )
    return total * 2.5


def analyze(
    rows: Sequence[Mapping[str, str]],
    portal: Sequence[Mapping[str, str]],
    material: Mapping[str, Any],
    notes: Sequence[Mapping[str, str]] = (),
) -> Dict[str, Any]:
    by_item: Dict[str, List[Mapping[str, str]]] = defaultdict(list)
    for row in rows:
        by_item[row["item"]].append(row)

    items: Dict[str, Any] = {}
    for item in SCALE_ITEMS:
        item_rows = by_item.get(item, [])
        items[item] = {
            "nombre": ITEM_NAMES[item],
            "por_experto": {e: _expert_summary([r for r in item_rows if r["experto"] == e]) for e in EXPERTS},
            "acuerdo": _agreement(item_rows),
            "media": _mean(_item_values(item_rows)),
        }

    means = {name: items[item]["media"] for name, item in RNF10_ITEMS.items()}
    indicator = round(statistics.fmean(means.values()), 4) if all(v is not None for v in means.values()) else None

    errors = [
        {"experto": r["experto"], "unidad": r["unidad"], "comentario": r["comentario"], "clasificacion": ""}
        for r in by_item.get(ERROR_ITEM, [])
        if r["valor"] == "SI"
    ]

    image_rows = [r for r in rows if r["item"] in (IMAGE_DECISION_ITEM, IMAGE_SCALE_ITEM)]
    images: Dict[str, Any] = {
        unit["codigo"]: {e: {"decision": None, "apoyo": None, "comentario": ""} for e in EXPERTS} for unit in material["imagenes"]
    }
    for row in image_rows:
        if row["valor"]:
            field = "decision" if row["item"] == IMAGE_DECISION_ITEM else "apoyo"
            images[row["unidad"]][row["experto"]][field] = row["valor"]
        if row["item"] == IMAGE_DECISION_ITEM and row.get("comentario"):
            images[row["unidad"]][row["experto"]]["comentario"] = row["comentario"]

    video_rows = [r for r in rows if r["item"] in (VIDEO_DECISION_ITEM, VIDEO_SCALE_ITEM)]
    videos: Dict[str, Any] = {
        unit["codigo"]: {e: {"decision": None, "apoyo": None} for e in EXPERTS} for unit in material.get("videos", [])
    }
    for row in video_rows:
        if row["valor"]:
            field = "decision" if row["item"] == VIDEO_DECISION_ITEM else "apoyo"
            videos[row["unidad"]][row["experto"]][field] = row["valor"]

    steps: Dict[str, Any] = {step: {} for step in PORTAL_STEPS}
    for row in portal:
        steps[row["paso"]][row["experto"]] = {
            "resultado": row["resultado"] or None,
            "segundos": float(row["segundos"]) if row["segundos"] else None,
            "docente_podria": row["docente_podria"] or None,
            "problemas": row["problemas"],
        }
    sus = {
        expert: sus_score({r["item"]: r["valor"] for r in rows if r["unidad"] == SUS_UNIT and r["experto"] == expert})
        for expert in session_experts()
    }

    return {
        "items": items,
        "indicador_rnf10": {
            "medias": means,
            "indicador": indicator,
            "referencia": RNF10_REFERENCE,
            "diferencia": None if indicator is None else round(indicator - RNF10_REFERENCE, 4),
            "nota": "Resultado exploratorio, sin intervalo de confianza; no es un veredicto de cumplimiento.",
        },
        "errores_observados": errors,
        "imagenes": images,
        "videos": videos,
        "notas_demostracion": [dict(note) for note in notes],
        "portal": {
            "pasos": steps,
            "sus_por_experto": sus,
            "sin_recorrido": {expert: REMOTE_NOTE for expert in REMOTE_EXPERTS},
            "rnf_09": "No evaluado con su población objetivo; no se calcula la tasa de éxito.",
        },
    }


# ------------------------------------------------------------------ codificación de comentarios (§6, punto 8)
def check_profile(rows: Sequence[Mapping[str, str]]) -> List[Dict[str, str]]:
    """``perfil.csv`` de ``expert_review_forms.py convert``: una respuesta por experto y pregunta."""
    seen: set = set()
    clean: List[Dict[str, str]] = []
    for row in rows:
        if row["experto"] not in EXPERTS:
            raise ExpertReviewError(f"Perfil con experto desconocido: {row['experto']}.")
        key = (row["experto"], row["pregunta"])
        if key in seen:
            raise ExpertReviewError(f"Pregunta del perfil duplicada para {row['experto']}: {row['pregunta']}")
        seen.add(key)
        clean.append(dict(row))
    return clean


def collect_comments(
    rows: Sequence[Mapping[str, str]], notes: Sequence[Mapping[str, str]], profile: Sequence[Mapping[str, str]] = ()
) -> List[Dict[str, str]]:
    """
    Comentarios que se codifican: el comentario no vacío de cada respuesta (salvo el SUS), las preguntas abiertas
    del cierre sobre el material y cada nota del observador. Los problemas por paso del portal no entran.

    El identificador sale de la propia fila, de modo que no cambia si se añaden otros comentarios: ``E1-F1-2.6`` para
    una respuesta, ``E1-CIERRE-c5`` para el cierre y ``E1-OBS-2`` para la segunda nota del observador sobre `E1`, en el
    orden de ``notas_demostracion.csv``.
    """
    comments: List[Tuple[Tuple[Any, ...], Dict[str, str]]] = []
    for row in rows:
        text = (row.get("comentario") or "").strip()
        if row["unidad"] == SUS_UNIT or not text:
            continue
        comment = {
            "id": f"{row['experto']}-{row['unidad']}-{row['item']}", "fuente": SOURCE_EXPERT, "experto": row["experto"],
            "unidad": row["unidad"], "item": row["item"], "texto": text,
        }
        comments.append(((0, row["experto"], row["unidad"], row["item"], 0), comment))
    for row in profile:
        for code, question in CLOSING_COMMENTS.items():
            text = row["respuesta"].strip()
            if row["pregunta"] == question and text:
                comment = {
                    "id": f"{row['experto']}-{CLOSING_UNIT}-{code}", "fuente": SOURCE_EXPERT, "experto": row["experto"],
                    "unidad": CLOSING_UNIT, "item": code, "texto": text,
                }
                comments.append(((0, row["experto"], CLOSING_UNIT, code, 0), comment))
    per_expert: Counter = Counter()
    for note in notes:
        per_expert[note["experto"]] += 1
        number = per_expert[note["experto"]]
        comment = {
            "id": f"{note['experto']}-OBS-{number}", "fuente": SOURCE_OBSERVER, "experto": note["experto"],
            "unidad": OBSERVER_UNIT, "item": note["elemento"], "texto": note["comentario"].strip(),
        }
        comments.append(((1, note["experto"], "", "", number), comment))
    ordered = [comment for _, comment in sorted(comments, key=lambda pair: pair[0])]
    ids = [comment["id"] for comment in ordered]
    if len(ids) != len(set(ids)):
        raise ExpertReviewError("Hay comentarios con el mismo identificador.")
    return ordered


def coding_template(comments: Sequence[Mapping[str, str]]) -> List[Dict[str, str]]:
    """Una fila por comentario con la categoría y la gravedad en blanco; el codificador duplica la fila para otra
    categoría."""
    return [{**{field: comment[field] for field in COMMENT_FIELDS}, "categoria": "", "gravedad": ""} for comment in comments]


def _normalized(text: str) -> str:
    return " ".join(text.split())


def check_coding(
    rows: Sequence[Mapping[str, str]], comments: Sequence[Mapping[str, str]], sheet: str
) -> Dict[str, Dict[str, str]]:
    """Gravedad por comentario y categoría de una hoja; falla ante cualquier fila que no se pueda contar."""
    known = {comment["id"]: comment for comment in comments}
    coded: Dict[str, Dict[str, str]] = defaultdict(dict)
    for row in rows:
        comment = known.get(row["id"])
        if comment is None:
            raise ExpertReviewError(f"{sheet}: comentario desconocido: {row['id']}.")
        if any(_normalized(row[field]) != _normalized(comment[field]) for field in COMMENT_FIELDS[1:]):
            raise ExpertReviewError(f"{sheet}: la fila de {row['id']} no coincide con el comentario recibido.")
        category, severity = row["categoria"].strip(), row["gravedad"].strip()
        if not category or not severity:
            raise ExpertReviewError(f"{sheet}: comentario sin codificar: {row['id']}.")
        if category not in CATEGORIES:
            raise ExpertReviewError(f"{sheet}: categoría no admitida en {row['id']}: {category}.")
        if severity not in SEVERITIES:
            raise ExpertReviewError(f"{sheet}: gravedad no admitida en {row['id']}: {severity}.")
        if category in coded[row["id"]]:
            raise ExpertReviewError(f"{sheet}: categoría duplicada en {row['id']}: {category}.")
        coded[row["id"]][category] = severity
    missing = [comment["id"] for comment in comments if comment["id"] not in coded]
    if missing:
        raise ExpertReviewError(f"{sheet}: faltan comentarios: {', '.join(missing)}.")
    return dict(coded)


def _severity_counts(severities: Sequence[str]) -> Dict[str, int]:
    counts = Counter(severities)
    return {severity: counts.get(severity, 0) for severity in SEVERITIES}


def coding_summary(
    comments: Sequence[Mapping[str, str]],
    coder_a: Mapping[str, Mapping[str, str]],
    coder_b: Mapping[str, Mapping[str, str]],
    reconciled: Mapping[str, Mapping[str, str]],
) -> Dict[str, Any]:
    """Conteos del punto 8: categoría × gravedad de la hoja conciliada y desacuerdos entre los dos codificadores, como
    conteos, sin coeficiente de acuerdo."""
    different_categories: List[str] = []
    different_severity: List[str] = []
    for comment in comments:
        first, second = coder_a[comment["id"]], coder_b[comment["id"]]
        if set(first) != set(second):
            different_categories.append(comment["id"])
        elif any(first[category] != second[category] for category in first):
            different_severity.append(comment["id"])
    return {
        "comentarios": len(comments),
        "por_fuente": {source: sum(c["fuente"] == source for c in comments) for source in (SOURCE_EXPERT, SOURCE_OBSERVER)},
        "filas_codificadas": sum(len(categories) for categories in reconciled.values()),
        "comentarios_en_dos_o_mas_categorias": sum(len(categories) > 1 for categories in reconciled.values()),
        "categoria_por_gravedad": {
            category: _severity_counts([codes[category] for codes in reconciled.values() if category in codes])
            for category in CATEGORIES
        },
        "desacuerdos": {
            "categorias_distintas": len(different_categories),
            "mismas_categorias_gravedad_distinta": len(different_severity),
            "sin_desacuerdo": len(comments) - len(different_categories) - len(different_severity),
            "ids_categorias_distintas": different_categories,
            "ids_gravedad_distinta": different_severity,
        },
        "nota": "Los desacuerdos se informan como conteos antes de conciliar; no se calcula un coeficiente de acuerdo.",
    }


# ------------------------------------------------------------------ triangulación (§6, punto 9)
def sample_paths(manifest: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Los seis caminos de los mapas, con la procedencia que registró ``build``."""
    paths = []
    for code, entry in sorted(manifest["mapas"].items()):
        objective = entry["objective_id"]
        route = manifest["caminos"][objective]["ruta"]
        paths.append(
            {
                "codigo": code,
                "objective_id": objective,
                "run": entry["run"],
                "ruta": route,
                "sha256": manifest["caminos"][objective]["sha256"],
                "path_key": f"{Path(route).parent.as_posix()}::{ARM}",
            }
        )
    if len(paths) != OBJECTIVE_COUNT:
        raise ExpertReviewError(f"El manifiesto debe tener {OBJECTIVE_COUNT} caminos; tiene {len(paths)}.")
    return paths


def _path_label(path: Mapping[str, Any]) -> Dict[str, Any]:
    return {"codigo": path["codigo"], "objective_id": path["objective_id"], "run": path["run"]}


def comment_in_table(comment: Mapping[str, str], material: Mapping[str, Any]) -> bool:
    """Entran en la tabla los comentarios de los expertos sobre los mapas, las fichas y las dos preguntas abiertas del
    cierre; los de las imágenes, el video y las notas del observador se codifican pero quedan fuera."""
    if comment["fuente"] != SOURCE_EXPERT:
        return False
    units = {unit["codigo"] for unit in material["mapas"]} | {unit["codigo"] for unit in material["fichas"]}
    return comment["unidad"] in units or comment["unidad"] == CLOSING_UNIT


def _scores_cell(
    items: Sequence[str], in_indicator: bool, analysis_items: Mapping[str, Any], manifest: Mapping[str, Any]
) -> Dict[str, Any]:
    codes_by_objective = {entry["objective_id"]: code for code, entry in manifest["mapas"].items()}
    sheet_paths = sorted(codes_by_objective[sheet["objective_id"]] for sheet in manifest["fichas"])
    cell = []
    for index, item in enumerate(items):
        summary = analysis_items[item]
        on_map = item in MAP_ITEMS
        cell.append(
            {
                "item": item,
                "nombre": summary["nombre"],
                "indicador": in_indicator and index == 0,
                "unidad": "mapa" if on_map else "ficha",
                "caminos": sorted(manifest["mapas"]) if on_map else sheet_paths,
                "media": summary["media"],
                "por_experto": {
                    expert: {key: data[key] for key in ("n", "mediana", "minimo", "maximo", "no_puedo_valorar")}
                    for expert, data in summary["por_experto"].items()
                },
            }
        )
    return {"items": cell}


def error_question_cell(rows: Sequence[Mapping[str, str]], manifest: Mapping[str, Any]) -> Dict[str, Any]:
    """Respuestas Sí/No a la pregunta 2.6 por experto y ficha; no es una puntuación 1–5 ni entra en el indicador."""
    codes_by_objective = {entry["objective_id"]: code for code, entry in manifest["mapas"].items()}
    sheet_paths = {sheet["codigo"]: codes_by_objective[sheet["objective_id"]] for sheet in manifest["fichas"]}
    answers = {(r["experto"], r["unidad"]): r["valor"] for r in rows if r["item"] == ERROR_ITEM}
    per_expert: Dict[str, Any] = {}
    for expert in EXPERTS:
        sheets = [
            {"ficha": code, "camino": path, "respuesta": answers.get((expert, code)) or None}
            for code, path in sorted(sheet_paths.items())
        ]
        per_expert[expert] = {
            "si": sum(s["respuesta"] == "SI" for s in sheets),
            "no": sum(s["respuesta"] == "NO" for s in sheets),
            "sin_respuesta": sum(s["respuesta"] is None for s in sheets),
            "por_ficha": sheets,
        }
    return {
        "pregunta": f"{ERROR_ITEM} ¿Notó algún error de contenido o de redacción? (Sí/No)",
        "tipo": "Sí/No, no es una puntuación 1–5",
        "indicador": False,
        "fichas": len(sheet_paths),
        "por_experto": per_expert,
        "nota": (
            "La descripción de cada «Sí» entra también como comentario codificado, de modo que una misma observación "
            "puede aparecer en esta columna y en la de comentarios."
        ),
    }


def _comments_cell(
    category: str, comments: Sequence[Mapping[str, str]], reconciled: Mapping[str, Mapping[str, str]], material: Mapping[str, Any]
) -> Dict[str, Any]:
    ids = [c["id"] for c in comments if comment_in_table(c, material) and category in reconciled[c["id"]]]
    return {
        "categoria": category,
        "comentarios": len(ids),
        "por_gravedad": _severity_counts([reconciled[i][category] for i in ids]),
        "ids": ids,
    }


def error_review_cell(paths: Sequence[Mapping[str, Any]], review: Mapping[str, Any], model: str) -> Dict[str, Any]:
    """Revisión de errores confirmados de la selección de modelos (``sm_p6.json``, ``per_path``)."""
    per_path = []
    for path in paths:
        entry = review["per_path"].get(path["path_key"])
        if entry is None:
            per_path.append({**_path_label(path), "estado": NOT_COVERED})
            continue
        if entry["model"] != model or entry["objective_id"] != path["objective_id"] or int(entry["run_index"]) != int(path["run"]):
            raise ExpertReviewError(f"La revisión de errores no corresponde al camino {path['codigo']}.")
        per_path.append(
            {**_path_label(path), "verificables": entry["verifiable"], "errores_confirmados": entry["confirmed_errors"], "sm_p6": entry["sm_p6"]}
        )
    covered = [p for p in per_path if "estado" not in p]
    return {
        "caminos_cubiertos": len(covered),
        "caminos_no_cubiertos": [p["codigo"] for p in per_path if "estado" in p],
        "verificables": sum(p["verificables"] for p in covered),
        "errores_confirmados": sum(p["errores_confirmados"] for p in covered),
        "por_camino": per_path,
        "limite": review.get("limitation"),
    }


def validity_cell(paths: Sequence[Mapping[str, Any]], bank: Path, model: str) -> Dict[str, Any]:
    """Validez del camino en el banco (``results.json``, misma definición que ``analyze_model_selection.py``)."""
    per_path = []
    for path in paths:
        bundle_path = bank / path["ruta"]
        results_path = bundle_path.parent / "results.json"
        if not bundle_path.exists() or not results_path.exists():
            per_path.append({**_path_label(path), "estado": NOT_COVERED})
            continue
        if sha256_file(bundle_path) != path["sha256"]:
            raise ExpertReviewError(f"El camino {path['codigo']} del banco no coincide con el del manifiesto.")
        metrics = path_metrics(json.loads(results_path.read_text(encoding="utf-8")))
        if metrics["model"] != model:
            raise ExpertReviewError(f"El results.json del camino {path['codigo']} es de otro modelo.")
        per_path.append({**_path_label(path), "valido": metrics["path_valid"], "primera_pasada": metrics["path_first_pass"]})
    covered = [p for p in per_path if "estado" not in p]
    return {
        "comprobacion": "validez",
        "caminos_cubiertos": len(covered),
        "caminos_no_cubiertos": [p["codigo"] for p in per_path if "estado" in p],
        "validos": sum(p["valido"] for p in covered),
        "validos_en_primera_pasada": sum(p["primera_pasada"] for p in covered),
        "por_camino": per_path,
        "nota": (
            "La validez comprueba que el camino cumple el contrato: el esquema, un grafo de prerrequisitos sin ciclos y que "
            "algún nodo alcance el nivel de Bloom objetivo sin que otro lo supere. No es evidencia sobre la alineación, la "
            "gradación ni la claridad, y por eso no ocupa ninguna fila."
        ),
    }


def key_checks_cell(paths: Sequence[Mapping[str, Any]], items_path: Path) -> Dict[str, Any]:
    """Comprobaciones deterministas de la clave (campo ``deterministic`` de los ítems de nodo del juez)."""
    checks: Dict[str, List[Mapping[str, Any]]] = defaultdict(list)
    with items_path.open(encoding="utf-8") as handle:
        for line in handle:
            item = json.loads(line)
            if item.get("kind") == "node":
                checks[item["path_key"]].extend(item.get("deterministic") or [])
    per_path = []
    for path in paths:
        if path["path_key"] not in checks:
            per_path.append({**_path_label(path), "estado": NOT_COVERED})
            continue
        own = checks[path["path_key"]]
        computed = Counter(check.get("computed") for check in own)
        per_path.append(
            {
                **_path_label(path),
                "artefactos": len(own),
                "clave": {value: computed.get(value, 0) for value in KEY_CHECK_VALUES},
                "evaluaciones": sum("single_correct_option" in check for check in own),
                "sin_opcion_correcta_unica": sum(check.get("single_correct_option") is False for check in own),
            }
        )
    covered = [p for p in per_path if "estado" not in p]
    return {
        "comprobacion": "clave determinista",
        "caminos_cubiertos": len(covered),
        "caminos_no_cubiertos": [p["codigo"] for p in per_path if "estado" in p],
        "clave": {value: sum(p["clave"][value] for p in covered) for value in KEY_CHECK_VALUES},
        "evaluaciones": sum(p["evaluaciones"] for p in covered),
        "sin_opcion_correcta_unica": sum(p["sin_opcion_correcta_unica"] for p in covered),
        "por_camino": per_path,
    }


def triangulation(
    analysis_items: Mapping[str, Any],
    rows_checked: Sequence[Mapping[str, str]],
    comments: Sequence[Mapping[str, str]],
    reconciled: Mapping[str, Mapping[str, str]],
    material: Mapping[str, Any],
    manifest: Mapping[str, Any],
    review: Mapping[str, Any],
    bank: Path,
    items_path: Path,
) -> Dict[str, Any]:
    """
    Tabla del punto 9 sobre los seis caminos de los mapas. Fuentes por fila:

    - puntuaciones: los ítems de la §5.1 de cada criterio; en la fila de errores, las respuestas Sí/No a la 2.6;
    - comentarios: la categoría de la hoja conciliada, solo sobre los seis caminos;
    - revisión de errores: solo juzga la corrección, así que solo llena la fila de errores;
    - comprobaciones automáticas: la clave determinista revisa la corrección de las evaluaciones (fila de errores).

    La validez no es evidencia sobre ninguno de los tres criterios: se informa una vez, como nota de la tabla.
    """
    paths = sample_paths(manifest)
    model = manifest["model"]
    review_cell = error_review_cell(paths, review, model)
    rows: Dict[str, Any] = {}
    for name, (category, items, in_indicator) in TRIANGULATION_ROWS.items():
        rows[name] = {
            "en_indicador": in_indicator,
            "puntuaciones_expertos": (
                _scores_cell(items, in_indicator, analysis_items, manifest) if items else error_question_cell(rows_checked, manifest)
            ),
            "comentarios_codificados": _comments_cell(category, comments, reconciled, material),
            "revision_de_errores": review_cell if name == "error_contenido" else NOT_APPLICABLE,
            "comprobaciones_automaticas": key_checks_cell(paths, items_path) if name == "error_contenido" else NOT_APPLICABLE,
        }
    return {
        "caminos": [_path_label(path) for path in paths],
        "filas": rows,
        "nota_validez": validity_cell(paths, bank, model),
        "nota": (
            "La tabla describe si las fuentes coinciden en cada fila; no combina las fuentes en una puntuación ni cambia "
            "el indicador de RNF-10. Los comentarios sobre el camino de demostración se codifican, pero no entran."
        ),
    }


def _scores_text(cell: Mapping[str, Any]) -> str:
    parts = []
    for item in cell["items"]:
        experts = "; ".join(
            f"{expert} n={data['n']} mediana={data['mediana']} rango={data['minimo']}-{data['maximo']}"
            for expert, data in item["por_experto"].items()
        )
        role = "indicador" if item["indicador"] else "descriptivo"
        parts.append(f"{item['item']} ({role}, {len(item['caminos'])} caminos): media={item['media']}; {experts}")
    return " | ".join(parts)


def _error_question_text(cell: Mapping[str, Any]) -> str:
    parts = []
    for expert, data in cell["por_experto"].items():
        text = f"{expert} sí={data['si']} no={data['no']} sin respuesta={data['sin_respuesta']}"
        marked = [sheet["ficha"] + "/" + sheet["camino"] for sheet in data["por_ficha"] if sheet["respuesta"] == "SI"]
        parts.append(text + (f" (sí en {', '.join(marked)})" if marked else ""))
    return f"{cell['pregunta']}, {cell['tipo']}, {cell['fichas']} fichas: {'; '.join(parts)}"


def _coverage_text(cell: Mapping[str, Any]) -> str:
    missing = cell["caminos_no_cubiertos"]
    text = f"{cell['caminos_cubiertos']}/{OBJECTIVE_COUNT} caminos cubiertos"
    return text + (f" (sin datos: {', '.join(missing)})" if missing else "")


def triangulation_rows(table: Mapping[str, Any]) -> List[Dict[str, str]]:
    """Filas de ``triangulacion.csv``: un resumen de texto por celda; el detalle está en ``analisis.json``."""
    rows = []
    for name, row in table["filas"].items():
        comments = row["comentarios_codificados"]
        severities = ", ".join(f"{severity.lower()}={count}" for severity, count in comments["por_gravedad"].items())
        review = row["revision_de_errores"]
        checks = row["comprobaciones_automaticas"]
        if checks == NOT_APPLICABLE:
            checks_text = NOT_APPLICABLE
        else:
            key = ", ".join(f"{value}={count}" for value, count in checks["clave"].items())
            checks_text = (
                f"clave determinista: {key}; {checks['sin_opcion_correcta_unica']} de {checks['evaluaciones']} evaluaciones "
                f"sin opción correcta única; " + _coverage_text(checks)
            )
        rows.append(
            {
                "fila": name,
                "en_indicador": "sí" if row["en_indicador"] else "no",
                "puntuaciones_expertos": (
                    _scores_text(row["puntuaciones_expertos"]) if "items" in row["puntuaciones_expertos"]
                    else _error_question_text(row["puntuaciones_expertos"])
                ),
                "comentarios_codificados": f"{comments['comentarios']} comentarios: {severities}",
                "revision_de_errores": NOT_APPLICABLE if review == NOT_APPLICABLE else (
                    f"{review['errores_confirmados']} errores confirmados de {review['verificables']} verificables; "
                    + _coverage_text(review)
                ),
                "comprobaciones_automaticas": checks_text,
            }
        )
    validity = table["nota_validez"]
    # La nota de validez va como última fila, con «no aplica» en las columnas que no usa, para que el CSV siga
    # siendo rectangular.
    rows.append(
        {
            "fila": VALIDITY_NOTE_ROW,
            "en_indicador": "no",
            "puntuaciones_expertos": NOT_APPLICABLE,
            "comentarios_codificados": NOT_APPLICABLE,
            "revision_de_errores": NOT_APPLICABLE,
            "comprobaciones_automaticas": (
                f"validez: {validity['validos']} válidos, {validity['validos_en_primera_pasada']} en primera pasada; "
                f"{_coverage_text(validity)}. {validity['nota']}"
            ),
        }
    )
    return rows


def _read_coding_inputs(args: argparse.Namespace) -> Optional[Tuple[Path, Path, Path]]:
    sheets = (getattr(args, "codificacion_a", None), getattr(args, "codificacion_b", None), getattr(args, "codificacion_conciliada", None))
    if not any(sheets):
        if getattr(args, "perfil", None) is not None:
            raise ExpertReviewError("--perfil solo se usa junto con las hojas de codificación.")
        return None
    if not all(sheets):
        raise ExpertReviewError("La codificación necesita las tres hojas: A, B y la conciliada.")
    return sheets  # type: ignore[return-value]


def coding_sheet(args: argparse.Namespace) -> Dict[str, Any]:
    if args.output_dir.exists():
        raise ExpertReviewError(f"{args.output_dir} ya existe; cada hoja de codificación va a un directorio nuevo.")
    material_path = args.review_dir / "material.json"
    material = json.loads(material_path.read_text(encoding="utf-8"))
    rows = check_responses(read_csv(args.responses, RESPONSE_FIELDS), material)
    notes = check_notes(read_csv(args.notas, NOTE_FIELDS))
    profile = check_profile(read_csv(args.perfil, PROFILE_FIELDS)) if args.perfil else []
    comments = collect_comments(rows, notes, profile)

    args.output_dir.mkdir(parents=True)
    write_csv(args.output_dir / "comentarios.csv", COMMENT_FIELDS, comments)
    for coder in CODERS:
        write_csv(args.output_dir / f"codificacion_{coder}.csv", CODING_FIELDS, coding_template(comments))
    write_csv(args.output_dir / "codificacion_conciliada.csv", CODING_FIELDS, coding_template(comments))
    inputs = [material_path, args.responses, args.notas] + ([args.perfil] if args.perfil else [])
    write_json(
        args.output_dir / "manifest.json",
        {
            "created_at": _now(),
            "code": _git_state(),
            "script_sha256": sha256_file(Path(__file__).resolve()),
            "entradas_sha256": {path.name: sha256_file(path) for path in inputs},
            "comentarios": len(comments),
            "categorias": CATEGORIES,
            "gravedades": SEVERITIES,
        },
    )
    return {"comentarios": comments}


def run_analysis(args: argparse.Namespace) -> Dict[str, Any]:
    if args.output_dir.exists():
        raise ExpertReviewError(f"{args.output_dir} ya existe; cada análisis va a un directorio nuevo.")
    material_path = args.review_dir / "material.json"
    material = json.loads(material_path.read_text(encoding="utf-8"))
    rows = check_responses(read_csv(args.responses, RESPONSE_FIELDS), material)
    portal = check_portal(read_csv(args.portal, PORTAL_FIELDS))
    notes = check_notes(read_csv(args.notas, NOTE_FIELDS))
    result = analyze(rows, portal, material, notes)

    coding_inputs = _read_coding_inputs(args)
    sources: Dict[str, str] = {}
    if coding_inputs is not None:
        profile = check_profile(read_csv(args.perfil, PROFILE_FIELDS)) if args.perfil else []
        comments = collect_comments(rows, notes, profile)
        coder_a, coder_b, reconciled = (
            check_coding(read_csv(path, CODING_FIELDS), comments, path.name) for path in coding_inputs
        )
        manifest_path = args.review_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        review = json.loads(args.error_review.read_text(encoding="utf-8"))
        result["codificacion"] = coding_summary(comments, coder_a, coder_b, reconciled)
        result["triangulacion"] = triangulation(
            result["items"], rows, comments, reconciled, material, manifest, review, args.bank, args.judge_items
        )
        sources = {
            "manifest.json": sha256_file(manifest_path),
            args.error_review.name: sha256_file(args.error_review),
            args.judge_items.name: sha256_file(args.judge_items),
            **{
                f"{path['ruta'].rsplit('/', 1)[0]}/results.json": sha256_file(args.bank / path["ruta"].rsplit("/", 1)[0] / "results.json")
                for path in sample_paths(manifest)
                if (args.bank / path["ruta"].rsplit("/", 1)[0] / "results.json").exists()
            },
        }

    args.output_dir.mkdir(parents=True)
    write_json(args.output_dir / "analisis.json", result)
    write_csv(args.output_dir / "errores_por_clasificar.csv", ERROR_FIELDS, result["errores_observados"])
    if "triangulacion" in result:
        write_csv(args.output_dir / "triangulacion.csv", TRIANGULATION_FIELDS, triangulation_rows(result["triangulacion"]))
    inputs = {
        "material.json": sha256_file(material_path),
        args.responses.name: sha256_file(args.responses),
        args.portal.name: sha256_file(args.portal),
        args.notas.name: sha256_file(args.notas),
    }
    if coding_inputs is not None:
        # Por papel y no por nombre: las hojas de los dos codificadores pueden llamarse igual en carpetas distintas.
        roles = dict(zip(("codificacion_A", "codificacion_B", "codificacion_conciliada"), coding_inputs))
        if args.perfil:
            roles["perfil"] = args.perfil
        inputs.update({role: sha256_file(path) for role, path in roles.items()})
    manifest_out: Dict[str, Any] = {
        "created_at": _now(),
        "code": _git_state(),
        "script_sha256": sha256_file(Path(__file__).resolve()),
        "entradas_sha256": inputs,
    }
    if sources:
        manifest_out["fuentes_triangulacion_sha256"] = sources
    write_json(args.output_dir / "manifest.json", manifest_out)
    return result


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    build_parser = commands.add_parser("build", help="Selecciona el material y escribe las plantillas.")
    build_parser.add_argument("--output-dir", type=Path, required=True)
    build_parser.add_argument("--seed", type=int, default=SEED)
    build_parser.add_argument("--bank", type=Path, default=DEFAULT_BANK)
    build_parser.add_argument("--golden", type=Path, default=DEFAULT_GOLDEN)
    build_parser.add_argument("--judge-items", type=Path, default=DEFAULT_JUDGE_ITEMS)
    build_parser.add_argument(
        "--showcase", type=Path, required=True, help="Camino de demostración exportado (data/results/expert_review_showcase_<fecha>)."
    )
    build_parser.add_argument("--seeds", type=Path, default=DEFAULT_SEEDS)
    build_parser.add_argument("--trial", action="store_true", help="Usa otra repetición, para la prueba cronometrada.")

    analyze_parser = commands.add_parser("analyze", help="Comprueba las respuestas y calcula lo que fija la §6.")
    analyze_parser.add_argument("--review-dir", type=Path, required=True)
    analyze_parser.add_argument("--responses", type=Path, required=True)
    analyze_parser.add_argument("--portal", type=Path, required=True)
    analyze_parser.add_argument("--notas", type=Path, required=True, help="notas_demostracion.csv del observador.")
    analyze_parser.add_argument("--output-dir", type=Path, required=True)
    analyze_parser.add_argument("--perfil", type=Path, help="perfil.csv de expert_review_forms.py, si se usó en coding-sheet.")
    analyze_parser.add_argument("--codificacion-a", type=Path, help="Hoja del codificador A (§6, punto 8).")
    analyze_parser.add_argument("--codificacion-b", type=Path, help="Hoja del codificador B.")
    analyze_parser.add_argument("--codificacion-conciliada", type=Path, help="Hoja conciliada; activa la triangulación.")
    analyze_parser.add_argument("--error-review", type=Path, default=DEFAULT_ERROR_REVIEW, help="sm_p6.json de la revisión de errores.")
    analyze_parser.add_argument("--bank", type=Path, default=DEFAULT_BANK, help="Banco de la selección de modelos (validez).")
    analyze_parser.add_argument("--judge-items", type=Path, default=DEFAULT_JUDGE_ITEMS, help="items.jsonl del juez (clave determinista).")

    coding_parser = commands.add_parser("coding-sheet", help="Lista los comentarios y escribe las hojas de codificación.")
    coding_parser.add_argument("--review-dir", type=Path, required=True)
    coding_parser.add_argument("--responses", type=Path, required=True)
    coding_parser.add_argument("--notas", type=Path, required=True, help="notas_demostracion.csv del observador.")
    coding_parser.add_argument("--perfil", type=Path, help="perfil.csv de expert_review_forms.py, con los comentarios del cierre.")
    coding_parser.add_argument("--output-dir", type=Path, required=True)

    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            result = build(args)
            print(f"Material: {len(result['material']['mapas'])} mapas, {len(result['material']['fichas'])} fichas, "
                  f"{len(result['material']['imagenes'])} imágenes, {len(result['material']['videos'])} videos.")
        elif args.command == "coding-sheet":
            print(f"Comentarios por codificar: {len(coding_sheet(args)['comentarios'])}")
        else:
            result = run_analysis(args)
            print(f"Indicador RNF-10: {result['indicador_rnf10']['indicador']}")
    except ExpertReviewError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
