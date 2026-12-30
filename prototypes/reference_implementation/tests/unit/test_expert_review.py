"""
Pruebas de la selección y del análisis de la revisión con expertos (`ER-R3`).

Trabajan sobre un banco falso en `tmp_path`; no leen el banco real ni llaman a ningún modelo (invariante 10).
"""

import csv
import hashlib
import json
import random
import sys
from argparse import Namespace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import expert_review as er  # noqa: E402

OBJECTIVES = [f"math-obj-{letter}" for letter in "abcdef"]


def text(role, value):
    return {"kind": "TEXT", "block_id": "b", "role": role, "text": value}


def explanation(artifact_id="exp", artifact_type="THEORETICAL_EXPLANATION"):
    return {
        "artifact_id": artifact_id,
        "artifact_type": artifact_type,
        "content_payload": {"text_content": "Explicación.", "hints": [], "blocks": [text("EXPLANATION", "Una explicación.")]},
    }


def assessment(artifact_id="fa", statement="¿Cuánto vale x?"):
    option = lambda t, ok: {  # noqa: E731
        "option_id": t, "text": t, "is_correct": ok, "pedagogical_explanation": f"Porque {t}.",
        "misconception_type": "NEGATIVE_SIGN_ERROR",
    }
    return {
        "artifact_id": artifact_id,
        "artifact_type": er.ASSESSMENT,
        "content_payload": {
            "text_content": statement,
            "hints": ["Una pista."],
            "blocks": [
                text("PROBLEM", statement),
                {"kind": "QUESTION", "block_id": "q", "rubric": {"question_prompt": "¿x?", "options": [option("2", True), option("3", False)]}},
            ],
        },
    }


def practice(artifact_id="pe", statement="Practica esto."):
    return {"artifact_id": artifact_id, "artifact_type": er.PRACTICE, "content_payload": {"text_content": statement, "blocks": []}}


def node(node_id, artifacts, bloom="APPLY"):
    return {"node_id": node_id, "title": f"Título {node_id}", "bloom_level": bloom, "artifacts": artifacts}


def bundle(nodes=None):
    return {
        "curriculum_metadata": {"learning_objective": "Resolver ecuaciones.", "target_level": "EGB_SUPERIOR_9NO"},
        "nodes": nodes or [node("n1", [explanation()], "UNDERSTAND"), node("n2", [explanation("e2", "WORKED_EXAMPLE"), practice(), assessment()])],
    }


def image_block(block_id, asset_id=None):
    return {
        "kind": "MEDIA", "block_id": block_id, "media_kind": "IMAGE",
        "request": {"description": f"Una ilustración {block_id}.", "purpose": "Ayudar a entender."},
        "asset": {"asset_id": asset_id} if asset_id else None,
    }


VIDEO_BYTES = b"mp4-de-prueba"


def make_showcase(directory, *, status="ACCEPTED", origin="AI_GENERATED", owner=er.SHOWCASE_OWNER, video=True):
    """Camino de demostración falso: 3 imágenes en 2 nodos, una guía de video con su video final y una figura."""
    slots = [("n1", "b1", "a-1"), ("n2", "b2", "a-2"), ("n2", "b3", "a-3")]
    for part in er.SHOWCASE_PARTS:
        (directory / part).mkdir(parents=True)
    for _, _, asset_id in slots:
        data = f"png-{asset_id}".encode()
        (directory / "media" / asset_id).mkdir()
        (directory / "media" / asset_id / "image.png").write_bytes(data)
        meta = {
            "asset_id": asset_id, "filename": "image.png", "sha256": hashlib.sha256(data).hexdigest(),
            "status": status, "origin": origin, "provenance": {"model": "gpt-image-de-prueba"},
        }
        (directory / "media" / asset_id / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    first = explanation("x1")
    first["content_payload"]["blocks"].append(image_block("b1", "a-1"))
    second = explanation("x2", "CONTEXTUAL_ANALOGY")
    second["content_payload"]["blocks"] += [image_block("b2", "a-2"), image_block("b3", "a-3")]
    example = explanation("x3", "WORKED_EXAMPLE")
    example["content_payload"]["blocks"].append({"kind": "VISUAL", "block_id": "v1"})
    lesson = {"artifact_id": "vid", "artifact_type": "VIDEO_LESSON", "content_payload": {"video_brief": {"title": "Video"}, "blocks": []}}
    if video:
        (directory / "materials" / "m-1").mkdir(parents=True)
        (directory / "materials" / "m-1" / "clase.mp4").write_bytes(VIDEO_BYTES)
        material = {
            "material_id": "m-1", "role": "FINAL", "kind": "VIDEO", "filename": "clase.mp4", "draft_id": "d-1",
            "sha256": hashlib.sha256(VIDEO_BYTES).hexdigest(), "size_bytes": len(VIDEO_BYTES),
        }
        (directory / "materials" / "m-1" / "meta.json").write_text(json.dumps(material), encoding="utf-8")
        lesson["content_payload"]["media_material_id"] = "m-1"
    draft = {
        "draft_id": "d-1", "owner_id": owner, "status": "PENDING_REVIEW",
        "bundle": {"nodes": [node("n1", [first, lesson]), node("n2", [second, example])]},
    }
    (directory / "drafts" / "d-1.json").write_text(json.dumps(draft), encoding="utf-8")
    return directory


@pytest.fixture
def sources(tmp_path):
    bank = tmp_path / "banco"
    for objective in OBJECTIVES:
        for run in er.REPETITIONS:
            directory = bank / objective / f"run_{run}" / er.MODEL_DIR
            directory.mkdir(parents=True)
            (directory / er.BUNDLE_NAME).write_text(json.dumps(bundle()), encoding="utf-8")

    golden = tmp_path / "golden.json"
    golden.write_text(
        json.dumps(
            {
                "objectives": [
                    *({"objective_id": o, "subject": "MATHEMATICS", "curriculum_standard_code": "M.1"} for o in OBJECTIVES),
                    {"objective_id": "science-x", "subject": "NATURAL_SCIENCES", "curriculum_standard_code": "CN.1"},
                ]
            }
        ),
        encoding="utf-8",
    )
    seeds = tmp_path / "seeds.json"
    seeds.write_text(
        json.dumps([{"curriculum_standard_code": "M.1", "content_text": "Destreza con Criterio de Desempeño M.1: Resolver cosas. Criterio de evaluación CE.1: Otra cosa."}]),
        encoding="utf-8",
    )
    items = tmp_path / "items.jsonl"
    items.write_text(
        "\n".join(json.dumps({"model": er.MODEL_ID, "objective_id": o, "run_index": "2"}) for o in OBJECTIVES)
        + "\n" + json.dumps({"model": "deepseek:otro", "objective_id": OBJECTIVES[0], "run_index": "3"}) + "\n",
        encoding="utf-8",
    )
    showcase = make_showcase(tmp_path / "demostracion")
    return Namespace(bank=bank, golden=golden, seeds=seeds, judge_items=items, showcase=showcase, seed=7, trial=False, output_dir=tmp_path / "salida")


# ------------------------------------------------------------------ selección
def test_only_the_judged_runs_of_the_selected_model_are_read(sources):
    assert er.judged_runs(sources.judge_items) == {o: 2 for o in OBJECTIVES}


def test_math_objectives_exclude_other_subjects_and_require_six(sources):
    assert sorted(er.math_objectives(sources.golden)) == OBJECTIVES

    sources.golden.write_text(json.dumps({"objectives": [{"objective_id": "m", "subject": "MATHEMATICS"}]}), encoding="utf-8")
    with pytest.raises(er.ExpertReviewError, match="objetivos"):
        er.math_objectives(sources.golden)


def test_skill_text_drops_the_evaluation_criterion(sources):
    assert er.skill_texts(sources.seeds) == {"M.1": "Resolver cosas."}


def test_unrecognized_skill_text_fails(tmp_path):
    seeds = tmp_path / "s.json"
    seeds.write_text(json.dumps([{"curriculum_standard_code": "M.2", "content_text": "Sin el formato."}]), encoding="utf-8")

    with pytest.raises(er.ExpertReviewError, match="M.2"):
        er.skill_texts(seeds)


def test_node_exercise_prefers_the_assessment_then_practice_then_none():
    assert er.node_exercise(node("n", [practice(), assessment(statement="Evalúa.")])) == {"tipo": "Evaluación", "enunciado": "Evalúa."}
    assert er.node_exercise(node("n", [practice(statement="Practica.")])) == {"tipo": "Práctica", "enunciado": "Practica."}
    assert er.node_exercise(node("n", [explanation()])) is None


def test_node_exercise_uses_the_first_of_the_type():
    chosen = er.node_exercise(node("n", [assessment("a1", "Primera."), assessment("a2", "Segunda.")]))

    assert chosen["enunciado"] == "Primera."


def test_sheet_uses_the_same_node_when_it_has_a_source():
    path = bundle([node("n1", [explanation("e1")]), node("n2", [explanation("e2"), assessment()])])

    _, source_node, source = er.select_sheet(path, random.Random(1))

    assert source_node["node_id"] == "n2" and source["artifact_id"] == "e2"


def test_sheet_falls_back_to_the_nearest_earlier_node():
    path = bundle([node("n1", [explanation("e1")]), node("n2", [explanation("e2")]), node("n3", [practice()]), node("n4", [assessment()])])

    _, source_node, source = er.select_sheet(path, random.Random(1))

    assert source_node["node_id"] == "n2" and source["artifact_id"] == "e2"


def test_assessment_without_any_earlier_source_is_not_a_candidate():
    path = bundle([node("n1", [assessment("sin")]), node("n2", [explanation("e2"), assessment("con")])])

    assert [candidate[0]["artifact_id"] for candidate in er.sheet_candidates(path)] == ["con"]


def test_path_without_candidates_fails():
    with pytest.raises(er.ExpertReviewError, match="evaluación"):
        er.select_sheet(bundle([node("n1", [assessment()])]), random.Random(1))


def test_render_shows_the_answer_but_no_internal_fields():
    rendered = er.render_artifact(assessment())

    question = rendered["bloques"][1]
    assert [option["correcta"] for option in question["opciones"]] == [True, False]
    assert rendered["pistas"] == ["Una pista."] and rendered["bloques"][0]["etiqueta"] == "Enunciado del problema"
    dumped = json.dumps(rendered)
    assert "NEGATIVE_SIGN_ERROR" not in dumped and "misconception" not in dumped and "block_id" not in dumped


def test_render_includes_steps():
    artifact = explanation()
    artifact["content_payload"]["blocks"] = [
        {"kind": "STEPS", "steps": [{"label": "Paso", "text": "Hacer.", "expression": "x = 1"}], "final_answer": "x = 1"}
    ]

    assert er.render_artifact(artifact)["bloques"][0] == {
        "tipo": "pasos", "pasos": [{"titulo": "Paso", "texto": "Hacer.", "expresion": "x = 1"}], "resultado": "x = 1",
    }


@pytest.mark.parametrize("kind", ["VISUAL", "MEDIA"])
def test_blocks_the_protocol_does_not_show_fail_loudly(kind):
    artifact = explanation()
    artifact["content_payload"]["blocks"] = [{"kind": kind}]

    with pytest.raises(er.ExpertReviewError, match=kind):
        er.render_artifact(artifact)


def test_showcase_images_follow_node_order_with_node_and_resource(sources):
    images, provenance, files, videos = er.load_showcase(sources.showcase)

    assert images == [
        {"codigo": "I1", "archivo": "I1.png", "nodo": "1. Título n1", "recurso": "Explicación"},
        {"codigo": "I2", "archivo": "I2.png", "nodo": "2. Título n2", "recurso": "Analogía"},
        {"codigo": "I3", "archivo": "I3.png", "nodo": "2. Título n2", "recurso": "Analogía"},
    ]
    assert provenance["contenido"] == {"imagenes": 3, "guias_de_video": 1, "videos_subidos": 1, "figuras": 1}
    assert videos == [{"codigo": "V1", "nodo": "1. Título n1", "recurso": "Video"}]
    assert provenance["videos"][0]["material_id"] == "m-1"
    assert [source["asset_id"] for source in provenance["imagenes"]] == ["a-1", "a-2", "a-3"]
    assert [path.parent.name for path in files] == ["a-1", "a-2", "a-3"]


@pytest.mark.parametrize(
    "change, message",
    [
        (dict(status="PENDING_REVIEW"), "no está aceptada"),
        (dict(origin="TEACHER_MANUAL"), "no es generada"),
        (dict(owner="otro.docente"), "docente.demo"),
    ],
)
def test_showcase_rejects_images_or_drafts_outside_the_plan(tmp_path, change, message):
    showcase = make_showcase(tmp_path / "demostracion", **change)

    with pytest.raises(er.ExpertReviewError, match=message):
        er.load_showcase(showcase)


def test_showcase_rejects_an_empty_slot_a_changed_file_or_an_approved_draft(sources):
    draft_path = sources.showcase / "drafts" / "d-1.json"
    original = draft_path.read_text(encoding="utf-8")

    draft = json.loads(original)
    draft["bundle"]["nodes"][0]["artifacts"][0]["content_payload"]["blocks"][-1]["asset"] = None
    draft_path.write_text(json.dumps(draft), encoding="utf-8")
    with pytest.raises(er.ExpertReviewError, match="no tiene imagen"):
        er.load_showcase(sources.showcase)

    draft = json.loads(original)
    draft["status"] = "APPROVED"
    draft_path.write_text(json.dumps(draft), encoding="utf-8")
    with pytest.raises(er.ExpertReviewError, match="aprobado"):
        er.load_showcase(sources.showcase)

    draft_path.write_text(original, encoding="utf-8")
    (sources.showcase / "media" / "a-2" / "image.png").write_bytes(b"otra")
    with pytest.raises(er.ExpertReviewError, match="nodo 2"):
        er.load_showcase(sources.showcase)


def test_showcase_needs_exactly_one_draft_and_every_part(sources):
    (sources.showcase / "drafts" / "d-2.json").write_text("{}", encoding="utf-8")
    with pytest.raises(er.ExpertReviewError, match="un solo borrador"):
        er.load_showcase(sources.showcase)

    (sources.showcase / "drafts" / "d-2.json").unlink()
    (sources.showcase / "plans").rmdir()
    with pytest.raises(er.ExpertReviewError, match="plans/"):
        er.load_showcase(sources.showcase)


def test_showcase_without_an_uploaded_video_has_no_video_unit(tmp_path):
    _, provenance, _, videos = er.load_showcase(make_showcase(tmp_path / "demostracion", video=False))
    assert videos == [] and provenance["contenido"]["videos_subidos"] == 0


@pytest.mark.parametrize(
    "change, message",
    [
        ({"role": "REFERENCE"}, "no es un video final"),
        ({"kind": "TEXT"}, "no es un video final"),
        ({"draft_id": "otro"}, "no es un video final"),
        ({"sha256": "0" * 64}, "no coincide"),
    ],
)
def test_showcase_rejects_a_video_that_is_not_this_drafts_final_video(sources, change, message):
    meta_path = sources.showcase / "materials" / "m-1" / "meta.json"
    meta_path.write_text(json.dumps({**json.loads(meta_path.read_text(encoding="utf-8")), **change}), encoding="utf-8")

    with pytest.raises(er.ExpertReviewError, match=message):
        er.load_showcase(sources.showcase)


def test_showcase_rejects_a_missing_video_material(sources):
    for path in (sources.showcase / "materials" / "m-1").iterdir():
        path.unlink()
    (sources.showcase / "materials" / "m-1").rmdir()

    with pytest.raises(er.ExpertReviewError, match="Falta el material del video"):
        er.load_showcase(sources.showcase)


def test_build_copies_the_showcase_images_with_their_codes(sources):
    er.build(sources)

    copied = sorted(p.name for p in (sources.output_dir / er.SHOWCASE_IMAGES_DIR).iterdir())
    assert copied == ["I1.png", "I2.png", "I3.png"]
    assert (sources.output_dir / er.SHOWCASE_IMAGES_DIR / "I2.png").read_bytes() == b"png-a-2"


def test_build_writes_the_full_sample(sources):
    er.build(sources)

    material = json.loads((sources.output_dir / "material.json").read_text(encoding="utf-8"))
    assert [unit["codigo"] for unit in material["mapas"]] == [f"M0{i}" for i in range(1, 7)]
    assert [unit["codigo"] for unit in material["fichas"]] == ["F1", "F2"]
    assert len(material["imagenes"]) == 3
    assert material["mapas"][0]["destreza"] == "Resolver cosas." and material["mapas"][0]["grado_materia"] == "9.º EGB, Matemática"
    assert material["mapas"][0]["nodos"][0] == {"titulo": "Título n1", "bloom": "Comprender", "ejercicio": None}


def test_material_never_names_the_model(sources):
    er.build(sources)

    dumped = (sources.output_dir / "material.json").read_text(encoding="utf-8").lower()
    for term in ("gpt", "luna", "deepseek", "openai", "gemini", "model_dir", "asset", "ilustración"):
        assert term not in dumped


def test_build_is_deterministic(sources, tmp_path):
    er.build(sources)
    first = (sources.output_dir / "material.json").read_bytes()
    second = Namespace(**{**vars(sources), "output_dir": tmp_path / "otra"})
    er.build(second)

    assert first == (second.output_dir / "material.json").read_bytes()


def test_sheets_and_task_use_different_objectives(sources):
    result = er.build(sources)

    sheet_objectives = [sheet["objective_id"] for sheet in result["manifest"]["fichas"]]
    assert len({*sheet_objectives, result["manifest"]["tarea_portal_objective_id"]}) == 3


def test_task_carries_the_skill_code_the_wizard_searches(sources):
    result = er.build(sources)

    task = json.loads((sources.output_dir / "material.json").read_text(encoding="utf-8"))["tarea_portal"]
    assert task["codigo_destreza"].startswith("M.")
    assert set(task) == {"objetivo", "grado_materia", "destreza", "codigo_destreza"}
    assert result["manifest"]["tarea_portal_objective_id"]


def test_build_records_the_sample_run_and_trial_uses_another(sources, tmp_path):
    assert {v["run"] for v in er.build(sources)["manifest"]["mapas"].values()} == {2}

    trial = Namespace(**{**vars(sources), "trial": True, "output_dir": tmp_path / "ensayo"})
    manifest = er.build(trial)["manifest"]
    assert {v["run"] for v in manifest["mapas"].values()} == {1} and manifest["trial"] is True


def test_build_refuses_an_existing_directory(sources):
    sources.output_dir.mkdir()

    with pytest.raises(er.ExpertReviewError, match="ya existe"):
        er.build(sources)


def test_second_expert_receives_the_reverse_order_except_images(sources):
    er.build(sources)

    order = json.loads((sources.output_dir / "orden.json").read_text(encoding="utf-8"))
    for section in ("mapas", "fichas"):
        assert order["E2"][section] == list(reversed(order["E1"][section]))
    assert order["E1"]["imagenes"] == order["E2"]["imagenes"] == ["I1", "I2", "I3"]
    assert order["E1"]["videos"] == order["E2"]["videos"] == ["V1"]


def test_template_lists_every_item_for_both_experts(sources):
    er.build(sources)

    with (sources.output_dir / "plantilla_respuestas.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    per_expert = 6 * 3 + 2 * 6 + 3 * 2 + 1 * 2 + 10
    # E2 responde a distancia, sin SUS (§11 del protocolo, 2026-12-01).
    assert len(rows) == 3 * per_expert - 10
    assert not any(row["experto"] == "E2" and row["unidad"] == er.SUS_UNIT for row in rows)
    assert all(row["valor"] == "" for row in rows)


# ------------------------------------------------------------------ análisis
@pytest.fixture
def material(sources):
    return er.build(sources)["material"]


def responses(material, overrides=None, default="4"):
    overrides = overrides or {}
    rows = []
    for expert in er.EXPERTS:
        for key, kind in er._expected_items(material).items():
            unit, item = key
            if expert in er.REMOTE_EXPERTS and unit == er.SUS_UNIT:
                continue
            value = {"scale": default, "sus": "3", "decision": "ACEPTAR", "error": "NO"}[kind]
            value = overrides.get((expert, unit, item), value)
            rows.append({"experto": expert, "unidad": unit, "item": item, "valor": value, "comentario": ""})
    return rows


def portal_rows():
    return [{**row, "resultado": "SIN_AYUDA", "segundos": "30", "docente_podria": "SI"} for row in er.portal_template()]


def result_of(material, overrides=None, default="4"):
    return er.analyze(er.check_responses(responses(material, overrides, default), material), er.check_portal(portal_rows()), material)


def test_indicator_is_the_mean_of_the_three_proposal_criteria(material):
    overrides = {(e, f"M0{i}", "1.2a"): "2" for e in er.EXPERTS for i in range(1, 7)}

    indicator = result_of(material, overrides)["indicador_rnf10"]

    assert indicator["medias"] == {"alineacion": 4.0, "gradacion": 2.0, "claridad": 4.0}
    assert indicator["indicador"] == pytest.approx(10 / 3, abs=1e-3)
    assert indicator["referencia"] == 4.0 and indicator["diferencia"] == pytest.approx(10 / 3 - 4, abs=1e-3)


def test_other_items_do_not_enter_the_indicator(material):
    overrides = {(e, f"F{i}", item): "1" for e in er.EXPERTS for i in (1, 2) for item in ("2.2", "2.3", "2.4", "2.5")}
    overrides.update({(e, f"M0{i}", "1.2b"): "1" for e in er.EXPERTS for i in range(1, 7)})

    assert result_of(material, overrides)["indicador_rnf10"]["indicador"] == 4.0


def test_indicator_is_not_reported_as_a_verdict(material):
    dumped = json.dumps(result_of(material)["indicador_rnf10"], ensure_ascii=False).lower()

    assert "cumple" not in dumped and "no es un veredicto" in dumped


def test_not_rated_is_excluded_and_counted(material):
    summary = result_of(material, {("E1", "M01", "1.1"): er.NOT_RATED})["items"]["1.1"]

    assert summary["por_experto"]["E1"]["n"] == 5 and summary["por_experto"]["E1"]["no_puedo_valorar"] == 1
    assert summary["acuerdo"]["E1-E2"]["unidades"] == 5 and summary["acuerdo"]["E2-E3"]["unidades"] == 6


def test_missing_answers_are_counted_and_not_imputed(material):
    item = result_of(material, {("E2", "M01", "1.1"): ""})["items"]["1.1"]

    assert item["por_experto"]["E2"]["sin_respuesta"] == 1 and item["por_experto"]["E2"]["n"] == 5


def test_agreement_counts_exact_and_within_one(material):
    overrides = {("E2", "M01", "1.1"): "5", ("E2", "M02", "1.1"): "2"}

    agreement = result_of(material, overrides)["items"]["1.1"]["acuerdo"]

    assert agreement["E1-E2"] == {"unidades": 6, "exacto": 4, "a_un_punto_o_menos": 5}
    assert agreement["E1-E3"] == {"unidades": 6, "exacto": 6, "a_un_punto_o_menos": 6}
    assert agreement["E2-E3"] == {"unidades": 6, "exacto": 4, "a_un_punto_o_menos": 5}


def test_summary_reports_distribution_median_and_range(material):
    summary = result_of(material, {("E1", "M01", "1.1"): "1", ("E1", "M02", "1.1"): "5"})["items"]["1.1"]["por_experto"]["E1"]

    assert summary["distribucion"] == {"1": 1, "2": 0, "3": 0, "4": 4, "5": 1}
    assert (summary["mediana"], summary["minimo"], summary["maximo"]) == (4.0, 1, 5)


def test_item_with_no_answers_has_no_mean(material):
    overrides = {(e, f"M0{i}", "1.1"): "" for e in er.EXPERTS for i in range(1, 7)}

    result = result_of(material, overrides)

    assert result["items"]["1.1"]["media"] is None and result["indicador_rnf10"]["indicador"] is None


def test_errors_are_listed_for_the_team_to_classify(material):
    rows = responses(material, {("E1", "F1", "2.6"): "SI"})
    next(r for r in rows if (r["experto"], r["unidad"], r["item"]) == ("E1", "F1", "2.6"))["comentario"] = "Signo mal."

    result = er.analyze(er.check_responses(rows, material), er.check_portal(portal_rows()), material)

    assert result["errores_observados"] == [{"experto": "E1", "unidad": "F1", "comentario": "Signo mal.", "clasificacion": ""}]


def test_images_are_reported_per_image_without_their_source(material):
    result = result_of(material, {("E1", "I1", "3.1"): "QUITAR", ("E1", "I1", "3.2"): "2"})

    assert result["imagenes"]["I1"]["E1"] == {"decision": "QUITAR", "apoyo": "2", "comentario": ""}
    dumped = json.dumps(result).lower()
    assert "luna" not in dumped and "deepseek" not in dumped


def test_video_is_reported_with_its_own_items(material):
    result = result_of(material, {("E2", "V1", "3.3"): "REEMPLAZAR", ("E2", "V1", "3.4"): "3"})

    assert result["videos"]["V1"]["E2"] == {"decision": "REEMPLAZAR", "apoyo": "3"}
    assert result["items"]["3.4"]["nombre"] == "Apoyo al propósito (video)"
    assert "3.4" not in er.RNF10_ITEMS.values()


def test_analysis_has_no_reliability_coefficient_or_portal_success_rate(material):
    result = result_of(material)

    dumped = json.dumps(result, ensure_ascii=False).lower()
    assert "kappa" not in dumped and "icc" not in dumped
    assert set(result["portal"]) == {"pasos", "sus_por_experto", "sin_recorrido", "rnf_09"}
    assert "No evaluado" in result["portal"]["rnf_09"]


def test_sus_uses_the_standard_scoring():
    best = {f"s{n}": ("5" if n % 2 else "1") for n in range(1, 11)}
    worst = {f"s{n}": ("1" if n % 2 else "5") for n in range(1, 11)}

    assert er.sus_score(best) == 100 and er.sus_score(worst) == 0 and er.sus_score({f"s{n}": "3" for n in range(1, 11)}) == 50


def test_incomplete_sus_is_not_scored():
    assert er.sus_score({**{f"s{n}": "3" for n in range(1, 10)}, "s10": ""}) is None


def test_portal_keeps_each_step_and_expert(material):
    step = result_of(material)["portal"]["pasos"]["materializar"]["E3"]

    assert step == {"resultado": "SIN_AYUDA", "segundos": 30.0, "docente_podria": "SI", "problemas": ""}


@pytest.mark.parametrize(
    "row, message",
    [
        ({"experto": "E4", "unidad": "M01", "item": "1.1", "valor": "4", "comentario": ""}, "Experto"),
        ({"experto": "E2", "unidad": "SUS", "item": "s1", "valor": "3", "comentario": ""}, "a distancia"),
        ({"experto": "E1", "unidad": "M09", "item": "1.1", "valor": "4", "comentario": ""}, "desconocido"),
        ({"experto": "E1", "unidad": "M01", "item": "2.1", "valor": "4", "comentario": ""}, "desconocido"),
        ({"experto": "E1", "unidad": "M01", "item": "1.1", "valor": "6", "comentario": ""}, "no admitido"),
        ({"experto": "E1", "unidad": "I1", "item": "3.1", "valor": "4", "comentario": ""}, "no admitido"),
        ({"experto": "E1", "unidad": "SUS", "item": "s1", "valor": er.NOT_RATED, "comentario": ""}, "no admitido"),
    ],
)
def test_impossible_responses_are_rejected(material, row, message):
    with pytest.raises(er.ExpertReviewError, match=message):
        er.check_responses([row], material)


def test_duplicate_responses_are_rejected(material):
    row = {"experto": "E1", "unidad": "M01", "item": "1.1", "valor": "4", "comentario": ""}

    with pytest.raises(er.ExpertReviewError, match="duplicada"):
        er.check_responses([row, row], material)


@pytest.mark.parametrize(
    "change, message",
    [({"paso": "volar"}, "desconocido"), ({"resultado": "QUIZA"}, "no admitido"), ({"docente_podria": "TAL_VEZ"}, "no admitida"), ({"segundos": "-1"}, "no admitido")],
)
def test_impossible_portal_rows_are_rejected(change, message):
    row = {**portal_rows()[0], **change}

    with pytest.raises(er.ExpertReviewError, match=message):
        er.check_portal([row])


def test_analyze_command_writes_new_directory_with_input_hashes(sources, tmp_path):
    er.build(sources)
    material = json.loads((sources.output_dir / "material.json").read_text(encoding="utf-8"))
    answers, steps, notes = tmp_path / "respuestas.csv", tmp_path / "portal.csv", tmp_path / "notas_demostracion.csv"
    er.write_csv(answers, er.RESPONSE_FIELDS, responses(material))
    er.write_csv(steps, er.PORTAL_FIELDS, portal_rows())
    er.write_csv(notes, er.NOTE_FIELDS, [{"experto": "E3", "elemento": "VIDEO", "comentario": "La guía es larga."}])
    out = tmp_path / "analisis"
    arguments = [
        "analyze", "--review-dir", str(sources.output_dir), "--responses", str(answers), "--portal", str(steps),
        "--notas", str(notes), "--output-dir", str(out),
    ]

    assert er.main(arguments) == 0
    assert sorted(p.name for p in out.iterdir()) == ["analisis.json", "errores_por_clasificar.csv", "manifest.json"]
    hashes = json.loads((out / "manifest.json").read_text(encoding="utf-8"))["entradas_sha256"]
    assert {"respuestas.csv", "notas_demostracion.csv"} <= set(hashes)
    analysis = json.loads((out / "analisis.json").read_text(encoding="utf-8"))
    assert analysis["notas_demostracion"] == [{"experto": "E3", "elemento": "VIDEO", "comentario": "La guía es larga."}]
    assert er.main(arguments) == 1


def test_build_writes_an_empty_notes_template(sources):
    er.build(sources)

    assert (sources.output_dir / "notas_demostracion.csv").read_text(encoding="utf-8").strip() == "experto,elemento,comentario"


@pytest.mark.parametrize(
    "row, message",
    [
        ({"experto": "E4", "elemento": "VIDEO", "comentario": "x"}, "desconocido"),
        ({"experto": "E2", "elemento": "VIDEO", "comentario": "x"}, "desconocido"),
        ({"experto": "E1", "elemento": "IMAGEN", "comentario": "x"}, "desconocido"),
        ({"experto": "E1", "elemento": "FIGURA", "comentario": "  "}, "vacía"),
    ],
)
def test_impossible_notes_are_rejected(row, message):
    with pytest.raises(er.ExpertReviewError, match=message):
        er.check_notes([row])


def test_a_wrong_header_is_rejected(tmp_path):
    path = tmp_path / "x.csv"
    path.write_text("a,b\n1,2\n", encoding="utf-8")

    with pytest.raises(er.ExpertReviewError, match="columnas"):
        er.read_csv(path, er.RESPONSE_FIELDS)


# ------------------------------------------------------------------ codificación de comentarios (§6, punto 8)
def commented(material, comments=None, overrides=None):
    """Respuestas válidas con comentarios en las filas indicadas: {(experto, unidad, ítem): texto}."""
    rows = responses(material, overrides or None)
    for row in rows:
        row["comentario"] = (comments or {}).get((row["experto"], row["unidad"], row["item"]), "")
    return er.check_responses(rows, material)


COMMENTS = {
    ("E1", "F1", "2.6"): "El signo del resultado está mal.",
    ("E2", "I1", "3.1"): "La imagen no ayuda.",
    ("E2", "F2", "2.6"): "  ",
    ("E1", "SUS", "s1"): "No debería contarse.",
}
NOTES = [
    {"experto": "E1", "elemento": "VIDEO", "comentario": "El video es corto."},
    {"experto": "E1", "elemento": "FIGURA", "comentario": "La figura confunde."},
]
PROFILE = [
    {"experto": "E2", "pregunta": er.CLOSING_COMMENTS["c5"], "respuesta": "Ordenaría mejor los nodos."},
    {"experto": "E2", "pregunta": "¿Qué cambiaría primero en el portal?", "respuesta": "El botón de aprobar."},
    {"experto": "E1", "pregunta": er.CLOSING_COMMENTS["c4"], "respuesta": ""},
]


def test_comments_have_stable_ids_and_skip_empty_sus_and_portal(material):
    comments = er.collect_comments(commented(material, COMMENTS), NOTES, PROFILE)

    assert [c["id"] for c in comments] == ["E1-F1-2.6", "E2-CIERRE-c5", "E2-I1-3.1", "E1-OBS-1", "E1-OBS-2"]
    assert comments[0] == {
        "id": "E1-F1-2.6", "fuente": "EXPERTO", "experto": "E1", "unidad": "F1", "item": "2.6", "texto": "El signo del resultado está mal.",
    }
    assert comments[3]["fuente"] == "OBSERVADOR" and comments[3]["unidad"] == "DEMOSTRACION" and comments[3]["item"] == "VIDEO"
    dumped = json.dumps(comments, ensure_ascii=False)
    assert "botón de aprobar" not in dumped and "No debería contarse" not in dumped


def test_comment_ids_do_not_depend_on_row_order_or_on_other_comments(material):
    rows = commented(material, COMMENTS)
    first = er.collect_comments(rows, NOTES, PROFILE)

    assert er.collect_comments(list(reversed(rows)), NOTES, list(reversed(PROFILE))) == first
    more = er.collect_comments(commented(material, {**COMMENTS, ("E1", "F1", "2.1"): "Otra cosa."}), NOTES, PROFILE)
    assert {c["id"]: c["texto"] for c in first}.items() <= {c["id"]: c["texto"] for c in more}.items()


def test_closing_comment_titles_match_the_form():
    source = (ROOT / "scripts" / "expert_review_forms.py").read_text(encoding="utf-8")

    assert all(f'_paragraph("{title}")' in source for title in er.CLOSING_COMMENTS.values())


def test_profile_rejects_unknown_expert_or_duplicate_question():
    with pytest.raises(er.ExpertReviewError, match="desconocido"):
        er.check_profile([{"experto": "E4", "pregunta": "p", "respuesta": "r"}])
    with pytest.raises(er.ExpertReviewError, match="duplicada"):
        er.check_profile([{"experto": "E1", "pregunta": "p", "respuesta": "r"}] * 2)


def test_coding_template_has_one_blank_row_per_comment(material):
    comments = er.collect_comments(commented(material, COMMENTS), NOTES)

    template = er.coding_template(comments)
    assert [row["id"] for row in template] == [c["id"] for c in comments]
    assert all(row["categoria"] == row["gravedad"] == "" for row in template) and list(template[0]) == er.CODING_FIELDS


def code(comments, codes):
    """Hoja codificada: {id: [(categoría, gravedad), ...]}; los demás comentarios van como OTRO/LEVE."""
    rows = []
    for comment in comments:
        for category, severity in codes.get(comment["id"], [("OTRO", "LEVE")]):
            rows.append({**{f: comment[f] for f in er.COMMENT_FIELDS}, "categoria": category, "gravedad": severity})
    return rows


@pytest.fixture
def comments(material):
    return er.collect_comments(commented(material, COMMENTS), NOTES, PROFILE)


def test_a_comment_coded_in_two_categories_counts_in_both(comments):
    rows = code(comments, {"E1-F1-2.6": [("ERROR_CONTENIDO", "GRAVE"), ("CLARIDAD", "LEVE")]})

    coded = er.check_coding(rows, comments, "hoja")
    summary = er.coding_summary(comments, coded, coded, coded)

    assert coded["E1-F1-2.6"] == {"ERROR_CONTENIDO": "GRAVE", "CLARIDAD": "LEVE"}
    assert summary["categoria_por_gravedad"]["ERROR_CONTENIDO"] == {"LEVE": 0, "MODERADA": 0, "GRAVE": 1}
    assert summary["categoria_por_gravedad"]["CLARIDAD"] == {"LEVE": 1, "MODERADA": 0, "GRAVE": 0}
    assert summary["categoria_por_gravedad"]["OTRO"] == {"LEVE": 4, "MODERADA": 0, "GRAVE": 0}
    assert (summary["comentarios"], summary["filas_codificadas"], summary["comentarios_en_dos_o_mas_categorias"]) == (5, 6, 1)
    assert summary["por_fuente"] == {"EXPERTO": 3, "OBSERVADOR": 2}


def test_disagreements_are_plain_counts(comments):
    first = er.check_coding(code(comments, {"E1-F1-2.6": [("ERROR_CONTENIDO", "GRAVE")], "E2-I1-3.1": [("CLARIDAD", "LEVE")]}), comments, "A")
    second = er.check_coding(
        code(comments, {"E1-F1-2.6": [("ERROR_CONTENIDO", "MODERADA")], "E2-I1-3.1": [("CLARIDAD", "LEVE"), ("OTRO", "LEVE")]}),
        comments, "B",
    )

    disagreements = er.coding_summary(comments, first, second, first)["desacuerdos"]

    assert disagreements["categorias_distintas"] == 1 and disagreements["ids_categorias_distintas"] == ["E2-I1-3.1"]
    assert disagreements["mismas_categorias_gravedad_distinta"] == 1 and disagreements["ids_gravedad_distinta"] == ["E1-F1-2.6"]
    assert disagreements["sin_desacuerdo"] == 3


@pytest.mark.parametrize(
    "change, message",
    [
        (lambda rows: rows.append({**rows[0], "id": "E9-X-1"}), "desconocido"),
        (lambda rows: rows[0].update(categoria="ESTILO"), "categoría no admitida"),
        (lambda rows: rows[0].update(gravedad="MEDIA"), "gravedad no admitida"),
        (lambda rows: rows[0].update(gravedad=""), "sin codificar"),
        (lambda rows: rows[0].update(categoria=""), "sin codificar"),
        (lambda rows: rows.append(dict(rows[0])), "duplicada"),
        (lambda rows: rows.pop(1), "faltan comentarios: E2-CIERRE-c5"),
        (lambda rows: rows[0].update(texto="Otro texto."), "no coincide"),
    ],
)
def test_impossible_coding_sheets_are_rejected(comments, change, message):
    rows = code(comments, {})
    change(rows)

    with pytest.raises(er.ExpertReviewError, match=message):
        er.check_coding(rows, comments, "codificacion_A.csv")


def test_coding_tolerates_whitespace_changes_in_the_copied_text(comments):
    rows = code(comments, {})
    rows[0]["texto"] = "El signo del  resultado\nestá mal. "

    assert er.check_coding(rows, comments, "hoja")["E1-F1-2.6"] == {"OTRO": "LEVE"}


# ------------------------------------------------------------------ triangulación (§6, punto 9)
@pytest.fixture
def triangulation_sources(sources, material, tmp_path):
    """Fuentes falsas de la revisión de errores, la validez y la clave sobre los seis caminos del manifiesto."""
    manifest = json.loads((sources.output_dir / "manifest.json").read_text(encoding="utf-8"))
    paths = er.sample_paths(manifest)
    per_path, items = {}, []
    for index, path in enumerate(paths):
        per_path[path["path_key"]] = {
            "verifiable": 5, "confirmed_errors": int(index == 0), "model": er.MODEL_ID, "arm": er.ARM,
            "objective_id": path["objective_id"], "run_index": path["run"], "sm_p6": 0.8 if index == 0 else 1.0,
        }
        results = {
            "config": {"model": er.MODEL_ID, "objective_id": path["objective_id"], "run_index": path["run"]},
            "skeleton_first": {"ok": True},
            "comparison": {"available": True, "skeleton_first": {"path_first_pass": index != 1}},
        }
        (sources.bank / path["ruta"]).parent.joinpath("results.json").write_text(json.dumps(results), encoding="utf-8")
        items.append(
            {
                "kind": "node", "path_key": path["path_key"], "model": er.MODEL_ID,
                "deterministic": [
                    {"artefacto": "N1.A1", "computed": "no_aplica"},
                    {"artefacto": "N1.A2", "single_correct_option": index != 2, "computed": "coincide" if index == 3 else "no_calculable"},
                ],
            }
        )
        items.append({"kind": "path", "path_key": path["path_key"], "model": er.MODEL_ID})
    review = tmp_path / "sm_p6.json"
    review.write_text(json.dumps({"per_path": per_path, "limitation": "Cota superior."}), encoding="utf-8")
    judge = tmp_path / "judge_items.jsonl"
    judge.write_text("".join(json.dumps(item) + "\n" for item in items), encoding="utf-8")
    return Namespace(manifest=manifest, paths=paths, review=review, judge=judge, bank=sources.bank)


TABLE_CODES = {
    "E1-F1-2.6": [("ERROR_CONTENIDO", "GRAVE"), ("CLARIDAD", "MODERADA")],
    "E2-CIERRE-c5": [("GRADACION", "LEVE")],
    "E2-I1-3.1": [("CLARIDAD", "GRAVE")],  # Camino de demostración: fuera de la tabla.
    "E1-OBS-2": [("CLARIDAD", "LEVE")],  # Nota del observador: fuera de la tabla.
}


# 2.6: E1 marca Sí en F1 y No en F2; E2 marca No en F1 y deja F2 sin respuesta.
ERROR_ANSWERS = {("E1", "F1", "2.6"): "SI", ("E2", "F2", "2.6"): ""}


def table_of(material, comments, triangulation_sources, review=None, codes=TABLE_CODES):
    reconciled = er.check_coding(code(comments, codes), comments, "conciliada")
    rows = commented(material, COMMENTS, ERROR_ANSWERS)
    result = er.analyze(rows, er.check_portal(portal_rows()), material)
    return er.triangulation(
        result["items"], rows, comments, reconciled, material, triangulation_sources.manifest,
        review or json.loads(triangulation_sources.review.read_text(encoding="utf-8")),
        triangulation_sources.bank, triangulation_sources.judge,
    )


def test_triangulation_has_four_rows_and_marks_sources_that_do_not_apply(material, comments, triangulation_sources):
    table = table_of(material, comments, triangulation_sources)
    rows = table["filas"]

    assert list(rows) == ["alineacion", "gradacion", "claridad", "error_contenido"]
    assert [rows[name]["en_indicador"] for name in rows] == [True, True, True, False]
    assert rows["error_contenido"]["puntuaciones_expertos"]["indicador"] is False
    for name in ("alineacion", "gradacion", "claridad"):
        assert rows[name]["revision_de_errores"] == er.NOT_APPLICABLE
        assert rows[name]["comprobaciones_automaticas"] == er.NOT_APPLICABLE
    assert rows["error_contenido"]["comprobaciones_automaticas"]["comprobacion"] == "clave determinista"
    assert table["nota_validez"]["comprobacion"] == "validez"
    assert [p["codigo"] for p in table["caminos"]] == [f"M0{i}" for i in range(1, 7)]


def test_triangulation_scores_come_from_the_proposal_items(material, comments, triangulation_sources):
    rows = table_of(material, comments, triangulation_sources)["filas"]

    alignment = rows["alineacion"]["puntuaciones_expertos"]["items"]
    assert [(i["item"], i["indicador"], i["unidad"], len(i["caminos"])) for i in alignment] == [("1.1", True, "mapa", 6), ("2.5", False, "ficha", 2)]
    assert [i["item"] for i in rows["gradacion"]["puntuaciones_expertos"]["items"]] == ["1.2a", "1.2b"]
    clarity = rows["claridad"]["puntuaciones_expertos"]["items"]
    assert [i["item"] for i in clarity] == ["2.1"] and clarity[0]["media"] == 4.0 and clarity[0]["por_experto"]["E1"]["n"] == 2


def test_triangulation_counts_only_comments_on_the_six_paths(material, comments, triangulation_sources):
    rows = table_of(material, comments, triangulation_sources)["filas"]

    assert rows["claridad"]["comentarios_codificados"]["por_gravedad"] == {"LEVE": 0, "MODERADA": 1, "GRAVE": 0}
    assert rows["claridad"]["comentarios_codificados"]["ids"] == ["E1-F1-2.6"]
    assert rows["error_contenido"]["comentarios_codificados"]["por_gravedad"] == {"LEVE": 0, "MODERADA": 0, "GRAVE": 1}
    assert rows["gradacion"]["comentarios_codificados"]["ids"] == ["E2-CIERRE-c5"]
    assert rows["alineacion"]["comentarios_codificados"]["comentarios"] == 0


def test_error_row_reports_the_yes_no_error_question_not_a_score(material, comments, triangulation_sources):
    cell = table_of(material, comments, triangulation_sources)["filas"]["error_contenido"]["puntuaciones_expertos"]

    assert cell["pregunta"].startswith("2.6") and "no es una puntuación 1–5" in cell["tipo"] and cell["indicador"] is False
    assert cell["fichas"] == 2
    e1, e2 = cell["por_experto"]["E1"], cell["por_experto"]["E2"]
    assert (e1["si"], e1["no"], e1["sin_respuesta"]) == (1, 1, 0)
    assert (e2["si"], e2["no"], e2["sin_respuesta"]) == (0, 1, 1)
    assert [(s["ficha"], s["respuesta"]) for s in e2["por_ficha"]] == [("F1", "NO"), ("F2", None)]
    assert all(s["camino"].startswith("M0") for s in e1["por_ficha"])
    assert "en esta columna y en la de comentarios" in cell["nota"]
    assert "2.6" not in er.RNF10_ITEMS.values()


def test_closing_comments_both_enter_the_table(material, triangulation_sources):
    profile = PROFILE + [{"experto": "E2", "pregunta": er.CLOSING_COMMENTS["c4"], "respuesta": "Faltaba la destreza en un mapa."}]
    comments = er.collect_comments(commented(material, COMMENTS), NOTES, profile)
    codes = {**TABLE_CODES, "E2-CIERRE-c4": [("ALINEACION", "MODERADA")]}

    rows = table_of(material, comments, triangulation_sources, codes=codes)["filas"]

    assert rows["alineacion"]["comentarios_codificados"]["ids"] == ["E2-CIERRE-c4"]
    assert rows["alineacion"]["comentarios_codificados"]["por_gravedad"] == {"LEVE": 0, "MODERADA": 1, "GRAVE": 0}
    assert rows["gradacion"]["comentarios_codificados"]["ids"] == ["E2-CIERRE-c5"]


def test_validity_is_a_table_note_not_evidence_for_a_criterion(material, comments, triangulation_sources):
    table = table_of(material, comments, triangulation_sources)

    note = table["nota_validez"]
    assert (note["validos"], note["validos_en_primera_pasada"], note["caminos_cubiertos"]) == (6, 5, 6)
    assert len(note["por_camino"]) == 6 and "No es evidencia sobre la alineación, la gradación ni la claridad" in note["nota"]
    assert all("validez" not in json.dumps(row["comprobaciones_automaticas"]) for row in table["filas"].values())


def test_triangulation_reads_the_error_review_and_key_checks(material, comments, triangulation_sources):
    rows = table_of(material, comments, triangulation_sources)["filas"]

    review = rows["error_contenido"]["revision_de_errores"]
    assert (review["caminos_cubiertos"], review["verificables"], review["errores_confirmados"]) == (6, 30, 1)
    assert review["por_camino"][0] == {"codigo": "M01", "objective_id": "math-obj-a", "run": 2, "verificables": 5, "errores_confirmados": 1, "sm_p6": 0.8}
    key = rows["error_contenido"]["comprobaciones_automaticas"]
    assert key["clave"] == {"coincide": 1, "no_coincide": 0, "no_calculable": 5, "no_aplica": 6}
    assert (key["evaluaciones"], key["sin_opcion_correcta_unica"]) == (6, 1)


def test_a_path_missing_from_a_source_is_reported_not_counted_as_zero(material, comments, triangulation_sources):
    review = json.loads(triangulation_sources.review.read_text(encoding="utf-8"))
    del review["per_path"][triangulation_sources.paths[2]["path_key"]]
    (triangulation_sources.bank / triangulation_sources.paths[4]["ruta"]).parent.joinpath("results.json").unlink()

    table = table_of(material, comments, triangulation_sources, review)
    rows = table["filas"]

    errors = rows["error_contenido"]["revision_de_errores"]
    assert errors["caminos_cubiertos"] == 5 and errors["caminos_no_cubiertos"] == ["M03"]
    assert errors["por_camino"][2] == {"codigo": "M03", "objective_id": "math-obj-c", "run": 2, "estado": "no cubierto"}
    assert errors["verificables"] == 25
    validity = table["nota_validez"]
    assert validity["caminos_no_cubiertos"] == ["M05"] and validity["validos"] == 5
    assert validity["por_camino"][4]["estado"] == "no cubierto"
    assert rows["error_contenido"]["comprobaciones_automaticas"]["caminos_cubiertos"] == 6


def test_triangulation_rejects_sources_that_do_not_match_the_sample(material, comments, triangulation_sources):
    review = json.loads(triangulation_sources.review.read_text(encoding="utf-8"))
    review["per_path"][triangulation_sources.paths[0]["path_key"]]["model"] = "deepseek:otro"
    with pytest.raises(er.ExpertReviewError, match="M01"):
        table_of(material, comments, triangulation_sources, review)

    (triangulation_sources.bank / triangulation_sources.paths[1]["ruta"]).write_text("{}", encoding="utf-8")
    with pytest.raises(er.ExpertReviewError, match="M02"):
        table_of(material, comments, triangulation_sources)


def test_triangulation_csv_writes_no_aplica_in_cells_without_a_source(material, comments, triangulation_sources):
    rows = {row["fila"]: row for row in er.triangulation_rows(table_of(material, comments, triangulation_sources))}

    assert list(rows) == [*er.TRIANGULATION_ROWS, er.VALIDITY_NOTE_ROW]
    assert all(list(row) == er.TRIANGULATION_FIELDS for row in rows.values())
    assert rows["error_contenido"]["puntuaciones_expertos"].startswith("2.6 ¿Notó algún error")
    assert "E1 sí=1 no=1 sin respuesta=0 (sí en F1/" in rows["error_contenido"]["puntuaciones_expertos"]
    assert "E2 sí=0 no=1 sin respuesta=1" in rows["error_contenido"]["puntuaciones_expertos"]
    assert rows["claridad"]["revision_de_errores"] == rows["claridad"]["comprobaciones_automaticas"] == "no aplica"
    assert rows["gradacion"]["comprobaciones_automaticas"] == "no aplica"
    assert rows["error_contenido"]["revision_de_errores"].startswith("1 errores confirmados de 30 verificables; 6/6")
    assert rows["error_contenido"]["en_indicador"] == "no"
    note = rows[er.VALIDITY_NOTE_ROW]
    assert note["comprobaciones_automaticas"].startswith("validez: 6 válidos, 5 en primera pasada")
    assert note["puntuaciones_expertos"] == note["comentarios_codificados"] == note["revision_de_errores"] == "no aplica"


# ------------------------------------------------------------------ comandos con codificación
def coding_run(sources, material, triangulation_sources, tmp_path, codes=TABLE_CODES):
    """Escribe respuestas, notas y perfil, corre coding-sheet y llena las tres hojas."""
    answers, notes, profile = tmp_path / "respuestas.csv", tmp_path / "notas_demostracion.csv", tmp_path / "perfil.csv"
    er.write_csv(answers, er.RESPONSE_FIELDS, commented(material, COMMENTS))
    er.write_csv(notes, er.NOTE_FIELDS, NOTES)
    er.write_csv(profile, er.PROFILE_FIELDS, PROFILE)
    sheets = tmp_path / "hojas"
    assert er.main([
        "coding-sheet", "--review-dir", str(sources.output_dir), "--responses", str(answers), "--notas", str(notes),
        "--perfil", str(profile), "--output-dir", str(sheets),
    ]) == 0
    with (sheets / "comentarios.csv").open(encoding="utf-8", newline="") as handle:
        listed = list(csv.DictReader(handle))
    for name in ("codificacion_A.csv", "codificacion_B.csv", "codificacion_conciliada.csv"):
        er.write_csv(sheets / name, er.CODING_FIELDS, code(listed, codes))
    steps = tmp_path / "portal.csv"
    er.write_csv(steps, er.PORTAL_FIELDS, portal_rows())
    base = [
        "analyze", "--review-dir", str(sources.output_dir), "--responses", str(answers), "--portal", str(steps),
        "--notas", str(notes), "--perfil", str(profile),
        "--codificacion-a", str(sheets / "codificacion_A.csv"), "--codificacion-b", str(sheets / "codificacion_B.csv"),
        "--codificacion-conciliada", str(sheets / "codificacion_conciliada.csv"),
        "--error-review", str(triangulation_sources.review), "--bank", str(triangulation_sources.bank),
        "--judge-items", str(triangulation_sources.judge),
    ]
    return sheets, base


def test_coding_sheet_command_writes_the_list_and_three_blank_sheets(sources, material, triangulation_sources, tmp_path):
    sheets, _ = coding_run(sources, material, triangulation_sources, tmp_path)

    assert sorted(p.name for p in sheets.iterdir()) == [
        "codificacion_A.csv", "codificacion_B.csv", "codificacion_conciliada.csv", "comentarios.csv", "manifest.json",
    ]
    manifest = json.loads((sheets / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["comentarios"] == 5 and set(manifest["categorias"]) == set(er.CATEGORIES)
    assert {"respuestas.csv", "notas_demostracion.csv", "perfil.csv", "material.json"} <= set(manifest["entradas_sha256"])
    assert er.main(["coding-sheet", "--review-dir", str(sources.output_dir), "--responses", str(tmp_path / "respuestas.csv"),
                    "--notas", str(tmp_path / "notas_demostracion.csv"), "--output-dir", str(sheets)]) == 1


def test_analyze_command_with_coding_writes_the_triangulation(sources, material, triangulation_sources, tmp_path):
    _, base = coding_run(sources, material, triangulation_sources, tmp_path)
    out = tmp_path / "analisis_codificado"

    assert er.main(base + ["--output-dir", str(out)]) == 0
    assert sorted(p.name for p in out.iterdir()) == ["analisis.json", "errores_por_clasificar.csv", "manifest.json", "triangulacion.csv"]
    analysis = json.loads((out / "analisis.json").read_text(encoding="utf-8"))
    assert analysis["codificacion"]["comentarios"] == 5 and analysis["codificacion"]["desacuerdos"]["sin_desacuerdo"] == 5
    assert analysis["triangulacion"]["filas"]["claridad"]["revision_de_errores"] == "no aplica"
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert {"codificacion_A", "codificacion_B", "codificacion_conciliada", "perfil"} <= set(manifest["entradas_sha256"])
    assert {"manifest.json", "sm_p6.json", "judge_items.jsonl"} <= set(manifest["fuentes_triangulacion_sha256"])
    with (out / "triangulacion.csv").open(encoding="utf-8", newline="") as handle:
        assert [row["fila"] for row in csv.DictReader(handle)] == [*er.TRIANGULATION_ROWS, er.VALIDITY_NOTE_ROW]


def test_coding_does_not_change_the_indicator_or_the_existing_output(sources, material, triangulation_sources, tmp_path):
    _, base = coding_run(sources, material, triangulation_sources, tmp_path)
    plain = base[: base.index("--perfil")]
    er.main(plain + ["--output-dir", str(tmp_path / "sin")])
    er.main(base + ["--output-dir", str(tmp_path / "con")])

    without, with_coding = (json.loads((tmp_path / d / "analisis.json").read_text(encoding="utf-8")) for d in ("sin", "con"))
    assert set(with_coding) - set(without) == {"codificacion", "triangulacion"}
    assert {k: with_coding[k] for k in without} == without
    assert with_coding["indicador_rnf10"]["indicador"] == 4.0


@pytest.mark.parametrize("drop", ["--codificacion-b", "--codificacion-conciliada"])
def test_analyze_needs_all_three_coding_sheets(sources, material, triangulation_sources, tmp_path, drop, capsys):
    _, base = coding_run(sources, material, triangulation_sources, tmp_path)
    index = base.index(drop)
    arguments = base[:index] + base[index + 2:]

    assert er.main(arguments + ["--output-dir", str(tmp_path / "x")]) == 1
    assert "tres hojas" in capsys.readouterr().err and not (tmp_path / "x").exists()


def test_analyze_rejects_a_sheet_without_the_profile_comments(sources, material, triangulation_sources, tmp_path, capsys):
    _, base = coding_run(sources, material, triangulation_sources, tmp_path)
    index = base.index("--perfil")
    arguments = base[:index] + base[index + 2:]

    assert er.main(arguments + ["--output-dir", str(tmp_path / "x")]) == 1
    assert "desconocido: E2-CIERRE-c5" in capsys.readouterr().err


def test_coded_analysis_has_no_reliability_coefficient(sources, material, triangulation_sources, tmp_path):
    _, base = coding_run(sources, material, triangulation_sources, tmp_path)
    er.main(base + ["--output-dir", str(tmp_path / "con")])

    dumped = (tmp_path / "con" / "analisis.json").read_text(encoding="utf-8").lower()
    assert "kappa" not in dumped and "icc" not in dumped and "alpha" not in dumped


# ------------------------------------------------------------------ tres expertos (§11 del protocolo, 2026-12-01)
def test_third_expert_gets_the_order_of_the_first():
    order = {"E1": {"mapas": ["M02", "M01"]}, "E2": {"mapas": ["M01", "M02"]}}

    assert er.expert_order(order, "E3") is order["E1"] and er.expert_order(order, "E2") is order["E2"]
    with pytest.raises(er.ExpertReviewError, match="orden"):
        er.expert_order(order, "E4")


def test_remote_expert_has_no_walkthrough_or_sus(material):
    result = result_of(material)

    assert set(result["portal"]["sus_por_experto"]) == {"E1", "E3"}
    assert "a distancia" in result["portal"]["sin_recorrido"]["E2"]
    assert all("E2" not in experts for experts in result["portal"]["pasos"].values())
    assert {row["experto"] for row in er.portal_template()} == {"E1", "E3"}


def test_blank_remote_rows_of_the_first_session_are_skipped():
    blank = {"experto": "E2", "paso": "crear_plan", "resultado": "", "segundos": "", "docente_podria": "", "problemas": ""}

    assert er.check_portal([blank]) == []
    with pytest.raises(er.ExpertReviewError, match="a distancia"):
        er.check_portal([{**blank, "resultado": "SIN_AYUDA"}])


def test_indicator_uses_every_expert_who_rated(material):
    overrides = {("E3", f"M0{i}", "1.1"): "1" for i in range(1, 7)}

    indicator = result_of(material, overrides)["indicador_rnf10"]

    assert indicator["medias"]["alineacion"] == pytest.approx(3.0)


def test_an_expert_who_did_not_answer_is_reported_without_imputation(material):
    rows = [row for row in responses(material) if row["experto"] != "E2"]

    result = er.analyze(er.check_responses(rows, material), er.check_portal(portal_rows()), material)

    assert result["items"]["1.1"]["por_experto"]["E2"]["n"] == 0
    assert result["items"]["1.1"]["acuerdo"]["E1-E2"]["unidades"] == 0 and result["items"]["1.1"]["media"] == 4.0
