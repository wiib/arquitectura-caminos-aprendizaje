"""
Pruebas de los formularios de la revisión con expertos (`ER-R5`).

Trabajan con material falso en `tmp_path`: no leen el banco real, no llaman a ningún modelo (invariante 10) y no ejecutan
el Apps Script, que solo corre en Google.
"""

import csv
import json
import shutil
import subprocess
import sys
from argparse import Namespace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import expert_review as er  # noqa: E402
import expert_review_forms as forms  # noqa: E402

TEXTS = {
    "autores": "Autora y Autor",
    "tutor": "Tutor",
    "universidad": "Universidad",
    "contacto": "contacto@example.org",
    "ejemplo": "Un ejemplo puntuado.",
    "sus": [f"Afirmación {number}." for number in range(1, 11)],
}


def header():
    return {"objetivo": "Resolver ecuaciones.", "grado_materia": "9.º EGB, Matemática", "destreza": "Resolver cosas."}


def content():
    return {
        "bloques": [
            {"tipo": "texto", "etiqueta": "Explicación", "texto": "Una explicación."},
            {
                "tipo": "pasos",
                "pasos": [{"titulo": "Despejar", "texto": "Restamos 1.", "expresion": "x = 2"}, {"titulo": "Fin", "texto": "Listo.", "expresion": None}],
                "resultado": "x = 2",
            },
            {
                "tipo": "pregunta",
                "enunciado": "¿Cuánto vale x?",
                "opciones": [
                    {"texto": "2", "correcta": True, "retroalimentacion": "Bien."},
                    {"texto": "3", "correcta": False, "retroalimentacion": "Revise el signo."},
                ],
            },
        ],
        "pistas": ["Una pista."],
    }


@pytest.fixture
def material():
    return {
        "mapas": [
            {
                "codigo": f"M{index:02d}",
                **header(),
                "nodos": [
                    {"titulo": "Uno", "bloom": "Aplicar", "ejercicio": {"tipo": "Evaluación", "enunciado": "Halle x."}},
                    {"titulo": "Dos", "bloom": "Analizar", "ejercicio": None},
                ],
            }
            for index in range(1, 7)
        ],
        "fichas": [{"codigo": f"F{index}", **header(), "contenido": content(), "evaluacion": content()} for index in (1, 2)],
        "imagenes": [
            {"codigo": f"I{index}", "archivo": f"I{index}.png", "nodo": f"{index}. Potencias", "recurso": "Explicación"}
            for index in range(1, 4)
        ],
        "videos": [{"codigo": "V1", "nodo": "2. Potencias", "recurso": "Video"}],
        "tarea_portal": {**header(), "codigo_destreza": "M.4.1.20"},
    }


@pytest.fixture
def review_dir(tmp_path, material):
    return write_build(tmp_path / "build", material, trial=True)


def write_build(directory, material, trial):
    directory.mkdir()
    (directory / "material.json").write_text(json.dumps(material), encoding="utf-8")
    (directory / "orden.json").write_text(json.dumps(er.presentation_order(material, 7)), encoding="utf-8")
    (directory / "manifest.json").write_text(json.dumps({"trial": trial, "model": "secreto"}), encoding="utf-8")
    return directory


def generate_args(review_dir, output, textos=None, remoto=None, video_url=None):
    return Namespace(review_dir=review_dir, output_dir=output, textos=textos, remoto=remoto, video_url=video_url)


def titles(spec):
    return [item["titulo"] for item in spec["items"]]


def synthetic_remote(material):
    """Contexto de la parte 3 a distancia sin borrador: basta para las pruebas que no miran ese texto."""
    units = {u["codigo"]: {"nodo": u["nodo"], "bloom": "Aplicar", "recurso": u["recurso"], "texto": "Texto."} for u in material["imagenes"]}
    units.update({u["codigo"]: {"nodo": u["nodo"], "bloom": "Aplicar", "recurso": u["recurso"]} for u in material["videos"]})
    return {"camino": ["1. Potencias (Bloom: Aplicar)"], "unidades": units, "video_url": "https://example.org/video"}


def spec_for(material, expert="E1", texts=TEXTS, trial=False, remote=None):
    """Formulario de un experto; E2 recibe por omisión el formulario a distancia (§11 del protocolo, 2026-12-01)."""
    order = er.presentation_order(material, 7)
    if remote is None:
        remote = expert in er.REMOTE_EXPERTS
    context = synthetic_remote(material) if remote else None
    return forms.form_spec(expert, material, er.expert_order(order, expert), forms.resolve_texts(texts, trial), trial, context)


def scale_label(value):
    return {"NPV": forms.NOT_RATED_LABEL}.get(value, f"{value} — ancla, con coma")


def download_row(spec, overrides=None):
    """Una fila como la que descarga Google Forms: marca temporal y una columna por pregunta."""
    overrides = overrides or {}
    row = {"Marca temporal": "2026/11/20 10:00:00"}
    for item in spec["items"]:
        kind, title = item["tipo"], item["titulo"]
        if kind in ("seccion", "informacion", "imagen"):
            continue
        if kind == "consentimiento":
            row[title] = item["si"]
        elif title in overrides:
            row[title] = overrides[title]
        elif "[" in title and " · detalle]" in title:
            row[title] = ""
        elif " · 2.6]" in title:
            row[title] = "No"
        elif " · 3.1]" in title:
            row[title] = "La usaría tal como está"
        elif " · 3.3]" in title:
            row[title] = "Lo usaría tal como está"
        elif kind == "escala":
            row[title] = "4"
        elif kind == "opcion" and title.startswith("["):
            row[title] = scale_label("4")
        else:
            row[title] = "Una respuesta"
    return row


def write_download(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return path


@pytest.fixture
def downloads(tmp_path, material):
    return {
        expert: write_download(tmp_path / f"{expert}.csv", [download_row(spec_for(material, expert))]) for expert in er.EXPERTS
    }


def convert_args(review_dir, downloads, output):
    return Namespace(review_dir=review_dir, e1=downloads["E1"], e2=downloads.get("E2"), e3=downloads.get("E3"), output_dir=output)


def question(spec, fragment):
    return next(item for item in spec["items"] if fragment in item["titulo"])


# ------------------------------------------------------------------ formulario
def test_each_expert_sees_units_in_the_assigned_order(material):
    order = er.presentation_order(material, 7)
    for expert in er.EXPERTS:
        shown = [t.split()[1] for t in titles(spec_for(material, expert)) if t.startswith("Mapa ")]
        assert shown == er.expert_order(order, expert)["mapas"]


def test_second_expert_gets_the_reverse_order(material):
    shown = {
        e: [t.split()[1] for t in titles(spec_for(material, e)) if t.startswith("Ficha ") and not t.endswith("error notado")]
        for e in er.EXPERTS
    }
    assert shown["E2"] == list(reversed(shown["E1"])) and shown["E3"] == shown["E1"]


def test_form_contains_every_item_the_analysis_expects(material):
    spec = spec_for(material)
    order = er.presentation_order(material, 7)
    all_titles = titles(spec)
    for row in er.response_template(material, order):
        if row["experto"] == "E1":
            assert any(t.startswith(f"[{row['unidad']} · {row['item']}]") for t in all_titles), row


def test_scale_items_carry_the_anchors_and_the_cannot_rate_option(material):
    options = question(spec_for(material), "· 1.1]")["opciones"]
    assert options[0] == "1 — Los nodos no corresponden a la destreza."
    assert options[1].startswith("2 — Solo una parte menor") and options[3].startswith("4 — Cubren la destreza completa con")
    assert options[4].startswith("5 — Cubren la destreza completa y solo ella")
    assert options[-1] == forms.NOT_RATED_LABEL


def test_every_scale_value_has_its_own_description(material):
    spec = spec_for(material)
    for item in spec["items"]:
        if item["tipo"] == "opcion" and item["titulo"].startswith("[") and forms.NOT_RATED_LABEL in item["opciones"]:
            assert [option.split(" — ")[0] for option in item["opciones"][:5]] == ["1", "2", "3", "4", "5"], item["titulo"]
            assert all(len(option.split(" — ", 1)[1]) > 10 for option in item["opciones"][:5]), item["titulo"]
    assert "intermedio" not in forms.HOW_TO_ANSWER


def test_map_has_progression_and_declared_levels_as_separate_items(material):
    titles_m01 = [t for t in titles(spec_for(material)) if t.startswith("[M01 ")]
    assert titles_m01 == [
        "[M01 · 1.1] Alineación con el objetivo y la destreza",
        "[M01 · 1.2a] Progresión cognitiva",
        "[M01 · 1.2b] Correspondencia de los niveles declarados",
    ]


def test_scale_help_text_names_the_subject_of_the_sheet(material):
    spec = spec_for(material)
    assert question(spec, "[F1 · 2.4]")["ayuda"] == "Imagine que es docente de Matemática de 8.º a 10.º y va a usar este extracto en su clase."
    assert question(spec, "[F1 · 2.1]")["ayuda"].startswith("Valore pensando en un estudiante de 8.º a 10.º")
    assert question(spec, "[M01 · 1.1]")["ayuda"] == ""


def test_error_detail_opens_only_after_answering_yes(material):
    spec = spec_for(material)
    order = er.presentation_order(material, 7)["E1"]["fichas"]
    page_ids = {item["id"] for item in spec["items"] if item["tipo"] == "seccion" and "id" in item}
    for index, code in enumerate(order):
        branch = question(spec, f"[{code} · 2.6]")
        targets = {option["texto"]: option["destino"] for option in branch["opciones"]}
        after = f"ficha-{order[index + 1]}" if index + 1 < len(order) else "parte-4"
        assert targets == {"No": after, "Sí": f"detalle-{code}"}
        assert set(targets.values()) <= page_ids
        position = spec["items"].index(branch)
        assert spec["items"][position + 1] == {"tipo": "seccion", "titulo": f"Ficha {code}: error notado", "texto": "", "id": f"detalle-{code}"}
        assert spec["items"][position + 2]["titulo"].startswith(f"[{code} · 2.6 · detalle]")
        assert spec["items"][position + 2]["obligatorio"] is True


def test_branches_are_linked_after_every_page_exists(material):
    script = forms.apps_script([spec_for(material)], [])
    assert "rama.pregunta.createChoice(opcion.texto, destino)" in script
    assert script.index("spec.items.forEach") < script.index("ramas.forEach")


def test_profile_asks_academic_and_pedagogical_training_separately(material):
    spec = spec_for(material)
    academic = question(spec, "formación académica")
    pedagogical = question(spec, "educación o pedagogía")
    assert academic["opciones"] == list(forms.ACADEMIC_LEVELS) and academic["otro"] is True
    assert pedagogical["opciones"][:2] == ["Ninguna", forms.EDUCATION_COURSES] and pedagogical["otro"] is True
    assert ".showOtherOption(true)" in forms.apps_script([spec], [])


def test_profile_separates_teaching_from_designing_materials(material):
    spec = spec_for(material)
    teaching = question(spec, "¿Ha impartido clases")
    designing = question(spec, "¿Ha diseñado materiales")
    assert teaching["tipo"] == designing["tipo"] == "casillas"
    assert teaching["opciones"] == designing["opciones"] == list(forms.SUBJECTS)
    assert len(question(spec, "currículo vigente")["opciones"]) == 5


def test_consent_does_not_mention_compensation(material):
    assert "compensación" not in spec_for(material)["items"][0]["texto"]


def test_sus_instruction_follows_the_source(material):
    closing = next(i for i in spec_for(material)["items"] if i["titulo"] == "Para terminar")
    assert closing["texto"] == forms.SUS_INSTRUCTION
    assert "totalmente en desacuerdo" in closing["texto"] and "neutral" in closing["texto"]


def test_map_shows_exercise_or_states_there_is_none(material):
    text = forms.render_map(material["mapas"][0])
    assert "\n\n1. Uno (Bloom: Aplicar)\nEvaluación: Halle x." in text
    assert "\n\n2. Dos (Bloom: Analizar)\nSin ejercicio en este nodo" in text


def test_map_exercise_is_one_paragraph_and_nodes_are_separated(material):
    # Los saltos de línea del enunciado hacían que su última frase pareciera el comienzo del nodo siguiente.
    unit = json.loads(json.dumps(material["mapas"][0]))
    unit["nodos"][0]["ejercicio"]["enunciado"] = "Para resolver, resta 1/2.\n\n¿Qué corrección falta?"
    text = forms.render_map(unit)
    assert "Evaluación: Para resolver, resta 1/2. ¿Qué corrección falta?\n\n2. Dos" in text


def test_sheet_shows_correct_answer_feedback_steps_and_hints(material):
    text = forms.render_sheet(material["fichas"][0])
    assert "A) 2 (respuesta correcta)\n   Retroalimentación: Bien." in text
    assert "B) 3\n   Retroalimentación: Revise el signo." in text
    assert "1. Despejar: Restamos 1.\n   x = 2" in text
    assert "Resultado: x = 2" in text and "• Una pista." in text


def test_unknown_block_is_rejected():
    with pytest.raises(forms.FormsError, match="Bloque"):
        forms.render_content({"bloques": [{"tipo": "visual"}]})


def test_consent_comes_first_and_refusal_ends_the_form(material):
    items = spec_for(material)["items"]
    assert items[1] == {"tipo": "consentimiento", "titulo": forms.CONSENT_TITLE, "si": "Sí", "no": "No"}
    script = forms.apps_script([spec_for(material)], ["I1.png"])
    assert "FormApp.PageNavigationType.SUBMIT" in script


def test_consent_tells_the_expert_where_responses_go(material):
    text = spec_for(material)["items"][0]["texto"]
    assert "Google Forms" in text and "localmente" not in text


def test_form_does_not_collect_email(material):
    assert ".setCollectEmail(false)" in forms.apps_script([spec_for(material)], [])


def test_portal_part_shows_the_task_with_the_wizard_fields(material):
    # La tarea usa los nombres y el orden de los campos del asistente, con el código para buscar la destreza.
    text = next(i for i in spec_for(material)["items"] if i["titulo"].startswith("Parte 4"))["texto"]
    fields = ["Área: Matemática", "Grado: 9no de básica", "Destreza del currículo oficial: M.4.1.20 — Resolver cosas.",
              "Objetivo de aprendizaje: Resolver ecuaciones.", "Nivel cognitivo meta:"]
    positions = [text.index(field) for field in fields]
    assert positions == sorted(positions)


def test_walkthrough_comes_before_the_images_and_images_follow_node_order(material):
    for expert in er.session_experts():
        shown = titles(spec_for(material, expert))
        parts = [t for t in shown if t.startswith("Parte ")]
        assert [p.split(".")[0] for p in parts] == ["Parte 1", "Parte 2", "Parte 4", "Parte 3"]
        images = [t for t in shown if t.startswith("Imagen ")]
        assert images == ["Imagen I1", "Imagen I1", "Imagen I2", "Imagen I2", "Imagen I3", "Imagen I3"]
        assert shown.index(parts[-1]) < shown.index("Para terminar")


def test_images_part_discloses_the_omitted_video_scene(material):
    section = next(i for i in spec_for(material)["items"] if i["titulo"].startswith("Parte 3"))
    assert "la que ubica el resultado en la recta numérica, no se incluyó" in section["texto"]


def test_image_names_its_node_and_resource_and_rates_against_the_node(material):
    spec = spec_for(material)
    image = next(i for i in spec["items"] if i["tipo"] == "imagen")
    assert image["texto"] == "Nodo 1. Potencias, en Explicación."
    scale = next(i for i in spec["items"] if i["titulo"].startswith("[I1 · 3.2]"))
    assert "nodo donde está la imagen" in json.dumps(scale, ensure_ascii=False)


def test_video_follows_the_images_with_its_own_decision_and_scale(material):
    shown = titles(spec_for(material))
    video = shown.index("Video V1")
    assert video > max(i for i, t in enumerate(shown) if t.startswith("[I3 "))
    assert shown[video + 1].startswith("[V1 · 3.3] Si usted fuera el docente de esta clase, ¿qué haría con este video?")
    assert shown[video + 2].startswith("[V1 · 3.4] Apoyo al propósito de aprendizaje (video)")
    assert video < shown.index("Para terminar")


def test_example_blocks_become_their_own_pages(material):
    example = [{"titulo": "Ejemplo: mapa", "lineas": ["Uno.", "Dos."]}, {"titulo": "Ejemplo: ficha", "lineas": ["Tres."]}]
    items = spec_for(material, texts={**TEXTS, "ejemplo": example})["items"]
    assert {"tipo": "seccion", "titulo": "Ejemplo: mapa", "texto": "Uno.\nDos."} in items
    assert {"tipo": "seccion", "titulo": "Ejemplo: ficha", "texto": "Tres."} in items


def test_real_material_requires_every_text():
    with pytest.raises(forms.FormsError, match="sus"):
        forms.resolve_texts({k: v for k, v in TEXTS.items() if k != "sus"}, trial=False)


def test_trial_marks_missing_texts_as_pending(material):
    resolved = forms.resolve_texts(None, trial=True)
    assert resolved["autores"] == forms.PENDING and len(resolved["sus"]) == 10
    assert spec_for(material, texts=None, trial=True)["titulo"].startswith("[PRUEBA]")


def test_sus_must_have_ten_statements():
    with pytest.raises(forms.FormsError, match="10"):
        forms.resolve_texts({**TEXTS, "sus": ["Una."]}, trial=False)


def test_generate_writes_script_without_model_identity(review_dir, tmp_path):
    output = tmp_path / "formularios"
    forms.generate(generate_args(review_dir, output))
    script = (output / "formularios.gs").read_text(encoding="utf-8")
    assert "secreto" not in script
    assert "[PRUEBA] Revisión de caminos de aprendizaje (E2)" in script
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["trial"] is True and "sus" in manifest["textos_pendientes"]


def test_generate_refuses_real_material_without_texts(tmp_path, material):
    build = write_build(tmp_path / "real", material, trial=False)
    with pytest.raises(forms.FormsError, match="Faltan textos"):
        forms.generate(generate_args(build, tmp_path / "formularios"))
    assert not (tmp_path / "formularios").exists()


def test_generate_does_not_overwrite(review_dir, tmp_path):
    output = tmp_path / "formularios"
    output.mkdir()
    with pytest.raises(forms.FormsError, match="ya existe"):
        forms.generate(generate_args(review_dir, output))


@pytest.mark.skipif(shutil.which("node") is None, reason="Node no está instalado")
def test_generated_script_is_valid_javascript(review_dir, tmp_path):
    output = tmp_path / "formularios"
    forms.generate(generate_args(review_dir, output))
    copy = tmp_path / "formularios.js"
    copy.write_text((output / "formularios.gs").read_text(encoding="utf-8"), encoding="utf-8")
    assert subprocess.run(["node", "--check", str(copy)], capture_output=True, text=True).returncode == 0


# ------------------------------------------------------------------ conversión
@pytest.mark.parametrize(
    ("item", "label", "value"),
    [
        ("1.1", "5 — Cubren la destreza, con coma", "5"),
        ("1.1", "2", "2"),
        ("2.3", forms.NOT_RATED_LABEL, er.NOT_RATED),
        ("2.6", "Sí", "SI"),
        ("3.1", "La reemplazaría por otra: el contenido necesita una imagen, pero esta no sirve", "REEMPLAZAR"),
        ("3.3", "Lo eliminaría: el nodo funciona mejor sin video", "QUITAR"),
        ("3.1", "La usaría con ajustes menores (recortar, corregir un rótulo, quitar un elemento)", "ACEPTAR_CON_AJUSTES"),
        ("s3", "4", "4"),
        ("1.1", "", ""),
    ],
)
def test_answer_labels_become_analysis_values(item, label, value):
    assert forms._answer_value(item, label) == value


@pytest.mark.parametrize(("item", "label"), [("1.1", "Quizá"), ("3.1", "Sí"), ("s1", forms.NOT_RATED_LABEL), ("2.6", "Tal vez")])
def test_unknown_labels_are_rejected(item, label):
    with pytest.raises(forms.FormsError, match="no reconocida"):
        forms._answer_value(item, label)


def test_convert_output_is_accepted_by_analyze(review_dir, downloads, tmp_path, material):
    output = tmp_path / "convertido"
    forms.convert(convert_args(review_dir, downloads, output))
    rows = er.read_csv(output / "respuestas.csv", er.RESPONSE_FIELDS)
    assert len(rows) == 3 * (6 * 3 + 2 * 6 + 3 * 2 + 1 * 2 + 10) - 10
    assert {row["experto"] for row in rows} == {"E1", "E2", "E3"}
    result = er.analyze(er.check_responses(rows, material), [], material)
    assert result["indicador_rnf10"]["indicador"] == 4.0
    assert result["portal"]["sus_por_experto"] == {"E1": pytest.approx(50.0), "E3": pytest.approx(50.0)}


def test_error_description_goes_to_the_comment_column(review_dir, tmp_path, material):
    spec = spec_for(material)
    overrides = {question(spec, "[F1 · 2.6]")["titulo"]: "Sí", question(spec, "[F1 · 2.6 · detalle]")["titulo"]: "Falta un signo."}
    paths = {
        "E1": write_download(tmp_path / "E1.csv", [download_row(spec, overrides)]),
        "E2": write_download(tmp_path / "E2.csv", [download_row(spec_for(material, "E2"))]),
    }
    output = tmp_path / "convertido"
    forms.convert(convert_args(review_dir, paths, output))
    row = next(r for r in er.read_csv(output / "respuestas.csv", er.RESPONSE_FIELDS) if r["experto"] == "E1" and r["unidad"] == "F1" and r["item"] == "2.6")
    assert (row["valor"], row["comentario"]) == ("SI", "Falta un signo.")


def test_image_decision_has_an_optional_reason_below_it(material):
    spec = spec_for(material)
    for code in er.presentation_order(material, 7)["E1"]["imagenes"]:
        decision = question(spec, f"[{code} · 3.1]")
        detail = spec["items"][spec["items"].index(decision) + 1]
        assert detail == {"tipo": "parrafo", "titulo": f"[{code} · 3.1 · detalle] {forms.DECISION_DETAIL_TITLE}", "obligatorio": False}


def test_image_reason_reaches_the_analysis(review_dir, tmp_path, material):
    spec = spec_for(material)
    overrides = {
        question(spec, "[I1 · 3.1]")["titulo"]: "La eliminaría: el contenido funciona mejor sin imagen",
        question(spec, "[I1 · 3.1 · detalle]")["titulo"]: "La balanza distrae.",
    }
    paths = {
        "E1": write_download(tmp_path / "E1.csv", [download_row(spec, overrides)]),
        "E2": write_download(tmp_path / "E2.csv", [download_row(spec_for(material, "E2"))]),
    }
    output = tmp_path / "convertido"
    forms.convert(convert_args(review_dir, paths, output))
    rows = er.read_csv(output / "respuestas.csv", er.RESPONSE_FIELDS)
    result = er.analyze(er.check_responses(rows, material), [], material)
    assert result["imagenes"]["I1"]["E1"]["decision"] == "QUITAR"
    assert result["imagenes"]["I1"]["E1"]["comentario"] == "La balanza distrae."
    assert result["imagenes"]["I1"]["E2"]["comentario"] == ""


def test_generation_time_question_follows_the_total_minutes(material):
    items = spec_for(material)["items"]
    minutes = next(i for i, item in enumerate(items) if item["titulo"] == "¿Cuántos minutos le tomó en total?")
    assert items[minutes + 1] == {
        "tipo": "opcion",
        "titulo": forms.GENERATION_TIME_TITLE,
        "opciones": list(forms.GENERATION_TIME_LABELS),
        "obligatorio": True,
    }


def test_time_saving_question_follows_the_generation_time(material):
    items = spec_for(material)["items"]
    waiting = next(i for i, item in enumerate(items) if item["titulo"] == forms.GENERATION_TIME_TITLE)
    assert items[waiting + 1] == {
        "tipo": "opcion",
        "titulo": forms.TIME_SAVING_TITLE,
        "opciones": list(forms.TIME_SAVING_LABELS),
        "obligatorio": True,
    }


def test_profile_and_closing_answers_stay_apart_from_the_ratings(review_dir, downloads, tmp_path):
    output = tmp_path / "convertido"
    forms.convert(convert_args(review_dir, downloads, output))
    with (output / "perfil.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    questions = {row["pregunta"] for row in rows}
    assert "¿Cuántos minutos le tomó en total?" in questions and forms.GENERATION_TIME_TITLE in questions
    assert forms.TIME_SAVING_TITLE in questions
    assert forms.CONSENT_TITLE not in questions and "Marca temporal" not in questions
    assert not any(q.startswith("[") for q in questions)


def test_response_without_consent_is_not_used(review_dir, tmp_path, material):
    row = download_row(spec_for(material))
    row[forms.CONSENT_TITLE] = "No"
    paths = {"E1": write_download(tmp_path / "E1.csv", [row]), "E2": write_download(tmp_path / "E2.csv", [row])}
    with pytest.raises(forms.FormsError, match="consentimiento"):
        forms.convert(convert_args(review_dir, paths, tmp_path / "convertido"))
    assert not (tmp_path / "convertido").exists()


def test_more_than_one_response_is_rejected(review_dir, tmp_path, material):
    row = download_row(spec_for(material))
    paths = {"E1": write_download(tmp_path / "E1.csv", [row, row]), "E2": write_download(tmp_path / "E2.csv", [row])}
    with pytest.raises(forms.FormsError, match="hay 2"):
        forms.convert(convert_args(review_dir, paths, tmp_path / "convertido"))


def test_missing_column_is_rejected(review_dir, tmp_path, material):
    spec = spec_for(material)
    row = download_row(spec)
    del row[question(spec, "[M01 · 1.2b]")["titulo"]]
    paths = {"E1": write_download(tmp_path / "E1.csv", [row]), "E2": write_download(tmp_path / "E2.csv", [download_row(spec_for(material, "E2"))])}
    with pytest.raises(forms.FormsError, match="M01 1.2b"):
        forms.convert(convert_args(review_dir, paths, tmp_path / "convertido"))


def test_convert_does_not_overwrite(review_dir, downloads, tmp_path):
    output = tmp_path / "convertido"
    output.mkdir()
    with pytest.raises(forms.FormsError, match="ya existe"):
        forms.convert(convert_args(review_dir, downloads, output))


# ------------------------------------------------------------------ formulario a distancia (§11 del protocolo, 2026-12-01)
VIDEO_URL = "https://example.org/video-potencias"


def demo_bundle():
    def image_artifact(index):
        return {
            "artifact_id": f"art_01_0{index}",
            "artifact_type": "THEORETICAL_EXPLANATION",
            "content_payload": {
                "blocks": [
                    {"kind": "TEXT", "block_id": f"b{index}1", "role": "INTRO", "text": f"Antes de la imagen {index}."},
                    {"kind": "MEDIA", "block_id": f"b{index}2", "media_kind": "IMAGE"},
                    {"kind": "TEXT", "block_id": f"b{index}3", "role": "SUMMARY", "text": f"Después de la imagen {index}."},
                ]
            },
        }

    return {
        "nodes": [
            {"node_id": "node_01", "title": "Notación", "bloom_level": "UNDERSTAND", "artifacts": [image_artifact(i) for i in (1, 2, 3)]},
            {"node_id": "node_02", "title": "Cálculo", "bloom_level": "APPLY", "artifacts": [{"artifact_id": "art_02_01", "artifact_type": "VIDEO_LESSON", "content_payload": {}}]},
        ]
    }


@pytest.fixture
def remote_build(tmp_path, material):
    draft = tmp_path / "demo" / "drafts" / "d1.json"
    draft.parent.mkdir(parents=True)
    draft.write_text(json.dumps({"bundle": demo_bundle()}), encoding="utf-8")
    build = write_build(tmp_path / "build", material, trial=False)
    manifest = {
        "trial": False,
        "camino_de_demostracion": {
            "directorio": "demo",
            "draft_id": "d1",
            "borrador_sha256": er.sha256_file(draft),
            "imagenes": [
                {"codigo": f"I{i}", "node_id": "node_01", "artifact_id": f"art_01_0{i}", "block_id": f"b{i}2"} for i in (1, 2, 3)
            ],
            "videos": [{"codigo": "V1", "node_id": "node_02", "artifact_id": "art_02_01"}],
        },
    }
    (build / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return build


def remote_spec(build, material):
    manifest = json.loads((build / "manifest.json").read_text(encoding="utf-8"))
    remote = {**forms.demo_context(build, manifest), "video_url": VIDEO_URL}
    order = er.presentation_order(material, 7)
    return forms.form_spec("E2", material, order["E2"], forms.resolve_texts(TEXTS, False), False, remote)


def scored_titles(spec):
    return {item["titulo"] for item in spec["items"] if item["titulo"].startswith("[")}


def test_remote_form_drops_walkthrough_sus_and_portal_questions(remote_build, material):
    spec = remote_spec(remote_build, material)
    names = titles(spec)
    assert not any(name.startswith("Parte 4") for name in names)
    assert not any(f"[{er.SUS_UNIT} · " in name for name in names)
    for portal_question in ("¿Cuántos minutos le tomó en total?", forms.GENERATION_TIME_TITLE, forms.TIME_SAVING_TITLE, "¿Qué cambiaría primero en el portal?"):
        assert portal_question not in names
    assert "observador" not in json.dumps(spec, ensure_ascii=False)
    assert "portal con el que un docente" not in question(spec, "Presentación")["texto"]
    assert names[-3:] == [
        "¿Hubo algo que le impidiera valorar bien el material?",
        "¿Qué cambiaría primero en estos caminos antes de usarlos en clase?",
        forms.PREP_TIME_TITLE,
    ]
    prep = spec["items"][-1]
    assert prep["ayuda"] == forms.PREP_TIME_HELP and prep["obligatorio"] is False


def test_remote_form_keeps_every_rated_item_except_sus(remote_build, material):
    local = spec_for(material, "E2", remote=False)
    remote = remote_spec(remote_build, material)
    assert scored_titles(remote) == {t for t in scored_titles(local) if not t.startswith(f"[{er.SUS_UNIT} · ")}
    assert [t for t in titles(remote) if t.startswith(("Mapa", "Ficha"))] == [t for t in titles(local) if t.startswith(("Mapa", "Ficha"))]


def test_remote_last_sheet_branches_to_the_images(remote_build, material):
    spec = remote_spec(remote_build, material)
    branches = [item for item in spec["items"] if item["tipo"] == "rama"]
    assert branches[-1]["opciones"][0] == {"texto": "No", "destino": "parte-3"}
    assert "parte-3" in {item.get("id") for item in spec["items"]}


def test_remote_image_shows_node_resource_and_text_with_its_place(remote_build, material):
    spec = remote_spec(remote_build, material)
    part = question(spec, "Parte 3. Imágenes y video")["texto"]
    assert "1. Notación (Bloom: Comprender)" in part and "2. Cálculo (Bloom: Aplicar)" in part
    page = next(item for item in spec["items"] if item["tipo"] == "seccion" and item["titulo"] == "Imagen I2")
    assert "Nodo 1. Notación (Bloom: Comprender), en el recurso Explicación." in page["texto"]
    assert "Antes de la imagen 2.\n\n[AQUÍ VA LA IMAGEN I2]\n\nDespués de la imagen 2." in page["texto"]


def test_remote_video_is_linked_with_its_node(remote_build, material):
    spec = remote_spec(remote_build, material)
    page = question(spec, "Video V1")
    assert VIDEO_URL in page["texto"] and "Nodo 2. Cálculo (Bloom: Aplicar), en el recurso Video." in page["texto"]
    assert question(spec, "[V1 · 3.3]") and question(spec, "[V1 · 3.4]")


def test_generate_remote_writes_only_that_form(remote_build, tmp_path):
    output = tmp_path / "remoto"
    forms.generate(generate_args(remote_build, output, textos=write_texts(tmp_path), remoto="E2", video_url=VIDEO_URL))
    script = (output / "formularios.gs").read_text(encoding="utf-8")
    assert "Revisión de caminos de aprendizaje (E2)" in script and "(E1)" not in script
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["remoto"] == "E2" and manifest["video_url"] == VIDEO_URL


def write_texts(tmp_path):
    path = tmp_path / "textos.json"
    path.write_text(json.dumps(TEXTS), encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("remoto", "video_url", "message"),
    [("E2", None, "--video-url"), ("E9", VIDEO_URL, "orden"), (None, VIDEO_URL, "solo se usa con --remoto")],
)
def test_generate_remote_rejects_incomplete_options(remote_build, tmp_path, remoto, video_url, message):
    with pytest.raises(forms.FormsError, match=message):
        forms.generate(generate_args(remote_build, tmp_path / "remoto", textos=write_texts(tmp_path), remoto=remoto, video_url=video_url))


def test_remote_context_refuses_a_changed_draft(remote_build, tmp_path):
    (tmp_path / "demo" / "drafts" / "d1.json").write_text("{}", encoding="utf-8")
    manifest = json.loads((remote_build / "manifest.json").read_text(encoding="utf-8"))
    with pytest.raises(forms.FormsError, match="SHA-256"):
        forms.demo_context(remote_build, manifest)


@pytest.mark.skipif(shutil.which("node") is None, reason="Node no está instalado")
def test_remote_script_is_valid_javascript(remote_build, tmp_path):
    output = tmp_path / "remoto"
    forms.generate(generate_args(remote_build, output, textos=write_texts(tmp_path), remoto="E2", video_url=VIDEO_URL))
    copy = tmp_path / "remoto.js"
    copy.write_text((output / "formularios.gs").read_text(encoding="utf-8"), encoding="utf-8")
    assert subprocess.run(["node", "--check", str(copy)], capture_output=True, text=True).returncode == 0


def test_convert_accepts_only_the_downloads_received(review_dir, downloads, tmp_path):
    output = tmp_path / "convertido"
    forms.convert(convert_args(review_dir, {"E1": downloads["E1"], "E3": downloads["E3"]}, output))
    rows = er.read_csv(output / "respuestas.csv", er.RESPONSE_FIELDS)
    assert {row["experto"] for row in rows} == {"E1", "E3"}
    assert set(json.loads((output / "manifest.json").read_text(encoding="utf-8"))["descargas"]) == {"E1.csv", "E3.csv"}


def test_prep_time_answer_goes_to_the_profile(review_dir, downloads, tmp_path):
    output = tmp_path / "convertido"
    forms.convert(convert_args(review_dir, downloads, output))
    with (output / "perfil.csv").open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["pregunta"] == forms.PREP_TIME_TITLE]
    assert [row["experto"] for row in rows] == ["E2"]


def test_session_forms_are_still_generated_only_for_the_frozen_order(review_dir, tmp_path):
    output = tmp_path / "formularios"
    forms.generate(generate_args(review_dir, output))
    script = (output / "formularios.gs").read_text(encoding="utf-8")
    assert "(E1)" in script and "(E2)" in script and "(E3)" not in script
