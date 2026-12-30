#!/usr/bin/env python3
"""
Formularios de Google de la revisión con expertos (EXPERT_REVIEW_PROTOCOL.md, `ER-R5`). Sin llamadas a modelos.

1. ``generate``: a partir de un directorio de ``expert_review.py build``, escribe ``formularios.gs``, un Apps Script que
   crea un formulario por experto con el orden de presentación de cada uno. El script se ejecuta en script.google.com.
2. ``convert``: pasa las respuestas descargadas de cada formulario al ``respuestas.csv`` que lee ``expert_review.py
   analyze``, y deja el perfil y los comentarios finales en ``perfil.csv``.

``generate --remoto E2`` escribe solo el formulario de un experto que responde a distancia, sin sesión ni observador
(§11 del protocolo, 2026-12-01): sin recorrido por el portal ni SUS, y con la parte 3 fuera del portal, con el contexto
de cada nodo tomado del borrador del camino de demostración y el video por enlace (``--video-url``).

Los textos que no salen del material (nombres, ejemplo puntuado y SUS) llegan en ``--textos``, un JSON. Solo un directorio
construido con ``--trial`` puede omitirlos, y entonces cada texto ausente queda marcado como pendiente.

Uso (desde ``prototypes/reference_implementation``):

    ../../.venv/bin/python scripts/expert_review_forms.py generate --review-dir <build> --output-dir <carpeta nueva>
    ../../.venv/bin/python scripts/expert_review_forms.py generate --review-dir <build> --output-dir <carpeta nueva> \
        --textos <textos.json> --remoto E2 --video-url <enlace al video>
    ../../.venv/bin/python scripts/expert_review_forms.py convert --review-dir <build> \
        --e1 E1.csv [--e2 E2.csv] [--e3 E3.csv] --output-dir <carpeta nueva>
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import expert_review as er  # noqa: E402

FORM_TITLE = "Revisión de caminos de aprendizaje"
NOT_RATED_LABEL = "No puedo valorar"
CONSENT_TITLE = "¿Acepta participar?"
CONSENT_YES = "Sí"
CONSENT_NO = "No"
PENDING = "[pendiente]"
TEXT_KEYS = ("autores", "tutor", "universidad", "contacto", "ejemplo", "sus")

# Anclas del cuestionario: nombre, indicación previa (puede estar vacía) y la descripción de cada valor, del 1 al 5.
# «{materia}» se sustituye por la materia de la ficha.
SCALES: Dict[str, Tuple[str, str, Tuple[str, str, str, str, str]]] = {
    "1.1": (
        "Alineación con el objetivo y la destreza",
        "",
        (
            "Los nodos no corresponden a la destreza.",
            "Solo una parte menor de los nodos corresponde a la destreza; predomina contenido ajeno o falta la mayor parte.",
            "Cubren la destreza en parte, o la cubren pero incluyen contenido de otros temas.",
            "Cubren la destreza completa con una falla menor: algún nodo ajeno o un alcance ligeramente fuera del grado.",
            "Cubren la destreza completa y solo ella, con el alcance del grado.",
        ),
    ),
    "1.2a": (
        "Progresión cognitiva",
        "",
        (
            "Los nodos no muestran progresión: el orden es arbitrario o se mantienen en el mismo nivel.",
            "Hay progresión solo en un tramo; el resto no avanza o retrocede.",
            "La progresión se reconoce, pero con saltos (se omiten niveles intermedios) o retrocesos.",
            "Progresión clara, con un salto o retroceso aislado.",
            "Progresión gradual y clara hacia niveles más exigentes.",
        ),
    ),
    "1.2b": (
        "Correspondencia de los niveles declarados",
        "",
        (
            "Ningún nivel declarado corresponde al título de su nodo.",
            "Tres o más niveles no corresponden, pero al menos uno sí.",
            "Dos niveles no corresponden.",
            "Un nivel no corresponde.",
            "Todos los niveles declarados corresponden al título de su nodo.",
        ),
    ),
    "2.1": (
        "Claridad y adecuación al grado",
        "Valore pensando en un estudiante de 8.º a 10.º de EGB (12–15 años).",
        (
            "El estudiante no lo entendería: redacción confusa, vocabulario técnico sin explicar o extensión excesiva.",
            "Lo entendería solo con ayuda del docente; presenta varios problemas de redacción, vocabulario o longitud.",
            "Lo entendería por sí mismo, pero con esfuerzo; algunos términos o frases no se ajustan al grado.",
            "Claro y adecuado, con un detalle menor (un término difícil sin explicar o una frase innecesariamente larga).",
            "Claro, conciso y con vocabulario apropiado para el grado; se entiende sin esfuerzo.",
        ),
    ),
    "2.2": (
        "Calidad de la pregunta de evaluación formativa",
        "Una pregunta es válida si evalúa lo enseñado y tiene una única respuesta correcta.",
        (
            "No es válida: no evalúa lo enseñado, o tiene más de una respuesta correcta (o ninguna).",
            "Es válida, pero los distractores casi no cumplen función: son absurdos o se descartan a simple vista.",
            "Es válida, pero varios distractores son poco plausibles o reflejan el mismo error.",
            "Es válida; la mayoría de distractores reflejan errores reales y distintos, pero uno es débil o repite el error de otro.",
            "Es válida y cada distractor refleja un error frecuente y distinto de los estudiantes.",
        ),
    ),
    "2.3": (
        "Tratamiento de errores conceptuales",
        "",
        (
            "No anticipa ni aborda errores comunes.",
            "Menciona algún error aislado, sin explicarlo.",
            "Identifica los principales errores, pero solo los señala, sin explicar por qué son incorrectos.",
            "Identifica y explica los principales errores, pero no orienta cómo corregirlos (o solo da la respuesta correcta).",
            "Identifica los principales errores, explica por qué ocurren y, con pistas o retroalimentación, orienta al "
            "estudiante a corregirlos sin darle directamente la respuesta.",
        ),
    ),
    "2.4": (
        "Disposición para el uso en el aula",
        "Imagine que es docente de {materia} de 8.º a 10.º y va a usar este extracto en su clase.",
        (
            "Habría que rehacerlo: tiene errores graves de contenido o no cumple su propósito.",
            "Habría que reescribir partes importantes antes de usarlo.",
            "Necesita varias correcciones puntuales de contenido o redacción.",
            "Necesita una o dos correcciones puntuales.",
            "Lo usaría tal como está o solo con retoques de forma (ortografía, puntuación).",
        ),
    ),
    "2.5": (
        "Alineación del extracto con el objetivo",
        "",
        (
            "El extracto no trabaja el objetivo.",
            "Solo una parte menor del extracto trabaja el objetivo; predomina contenido ajeno.",
            "Trabaja el objetivo en parte, o con un alcance que no corresponde al grado.",
            "Trabaja el objetivo con una falla menor: algún contenido ajeno o un alcance ligeramente fuera del grado.",
            "Trabaja el objetivo con el alcance del grado.",
        ),
    ),
    "3.4": (
        "Apoyo al propósito de aprendizaje (video)",
        "Considere la destreza que trabaja el nodo donde está el video.",
        (
            "Induce a error: podría generar o reforzar una idea equivocada.",
            "No aporta: es decorativo o su relación con el propósito no es clara.",
            "Apoya el propósito en parte; el estudiante necesitaría explicación del docente para aprovecharlo.",
            "Apoya el propósito con claridad, pero alguna escena sobra o distrae.",
            "Apoya el propósito con claridad por sí solo, sin escenas que distraigan o confundan.",
        ),
    ),
    "3.2": (
        "Apoyo al propósito de aprendizaje",
        "Considere la destreza que trabaja el nodo donde está la imagen.",
        (
            "Induce a error: podría generar o reforzar una idea equivocada.",
            "No aporta: es decorativa o su relación con el propósito no es clara.",
            "Apoya el propósito en parte; el estudiante necesitaría explicación del docente para aprovecharla.",
            "Apoya el propósito con claridad, pero algún elemento sobra o distrae.",
            "Apoya el propósito con claridad por sí sola, sin elementos que distraigan o confundan.",
        ),
    ),
}
ERROR_TITLE = "¿Notó algún error de contenido o de redacción?"
ERROR_DETAIL_TITLE = "Describa el error que notó."
ERROR_LABELS = {"No": "NO", "Sí": "SI"}
DECISION_TITLE = "Si usted fuera el docente de esta clase, ¿qué haría con esta imagen?"
DECISION_DETAIL_TITLE = "Si no la usaría tal como está, ¿qué cambiaría o por qué la reemplazaría o eliminaría? (opcional)"
GENERATION_TIME_TITLE = "¿Le parece prudente el tiempo que tardó el portal en generar el contenido?"
GENERATION_TIME_LABELS = (
    "Sí, es un tiempo adecuado",
    "Es aceptable, aunque algo largo",
    "No, es demasiado largo para un docente",
)
TIME_SAVING_TITLE = "¿Cree que el portal ayudaría a un docente a reducir el tiempo que dedica a preparar sus materiales?"
TIME_SAVING_LABELS = (
    "Sí, lo reduciría mucho",
    "Sí, lo reduciría algo",
    "No cambiaría el tiempo",
    "Lo aumentaría",
)
DECISION_LABELS = {
    "La usaría tal como está": "ACEPTAR",
    "La usaría con ajustes menores (recortar, corregir un rótulo, quitar un elemento)": "ACEPTAR_CON_AJUSTES",
    "La reemplazaría por otra: el contenido necesita una imagen, pero esta no sirve": "REEMPLAZAR",
    "La eliminaría: el contenido funciona mejor sin imagen": "QUITAR",
}

VIDEO_DECISION_TITLE = "Si usted fuera el docente de esta clase, ¿qué haría con este video?"
VIDEO_DECISION_LABELS = {
    "Lo usaría tal como está": "ACEPTAR",
    "Lo usaría con ajustes menores (recortar o quitar una escena)": "ACEPTAR_CON_AJUSTES",
    "Lo reemplazaría por otro: el nodo necesita un video, pero este no sirve": "REEMPLAZAR",
    "Lo eliminaría: el nodo funciona mejor sin video": "QUITAR",
}

# Pregunta de tiempo de `CB-D7` (§11 del protocolo, 2026-12-01): opcional, al final de los formularios de E2 y E3. El
# título debe coincidir con el de la copia manual del formulario de E3, porque la conversión la guarda en perfil.csv.
PREP_TIME_TITLE = (
    "Sin herramientas de inteligencia artificial, ¿cuánto tiempo le toma (o le tomaba) preparar sus materiales de clase?"
)
PREP_TIME_HELP = "Indique, si puede, qué material y qué cantidad."
REMOTE_IMAGE_MARK = "[AQUÍ VA LA IMAGEN {code}]"

TITLE_PATTERN = re.compile(r"^\[(?P<unidad>[A-Z0-9]+) · (?P<item>[a-z0-9.]+)(?P<detalle> · detalle)?\]")

HOW_TO_ANSWER = "\n".join(
    (
        "• Valore cada ítem de 1 a 5. En cada pregunta, cada valor del 1 al 5 tiene su propia descripción: elija la que "
        "mejor corresponda a lo que ve.",
        "• Use «No puedo valorar» si el tema está fuera de su experticia. Es una respuesta válida y útil.",
        "• Valore lo que ve, no lo que el sistema podría hacer. Un 5 debe reservarse para lo que se aprobaría tal como está.",
        "• Responda por su cuenta, sin conversar con el otro revisor hasta enviar el formulario.",
        "• No necesita comprobar los datos ni las respuestas que estén fuera de su experticia. Si nota un error, "
        "indíquelo en la pregunta sobre errores de la parte 2.",
    )
)

SUS_INSTRUCTION = (
    "Seleccione en cada enunciado la opción que mejor describa su experiencia con el portal. Un puntaje de 1 significa "
    "que usted se encuentra totalmente en desacuerdo con el enunciado, mientras que un puntaje de 5 significa que está "
    "totalmente de acuerdo; un puntaje de 3 significa que se encuentra neutral."
)

# Perfil. «Otro» lo añade Google Forms con un campo de texto; no forma parte de estas listas.
ACADEMIC_LEVELS = (
    "Tercer nivel de grado (licenciatura, ingeniería u otro título de grado)",
    "Especialización",
    "Maestría",
    "Doctorado (PhD)",
)
EDUCATION_COURSES = "Cursos o certificaciones avalados por una institución educativa"
SUBJECTS = ("Matemática", "Ciencias Naturales (incluye Física, Química o Biología)", "Ninguna de las anteriores")


class FormsError(ValueError):
    """El directorio, los textos o las respuestas no permiten construir o convertir los formularios."""


# ------------------------------------------------------------------ texto de las unidades
def render_content(content: Mapping[str, Any]) -> str:
    """Bloques de un artefacto como texto plano; un formulario de Google no admite otro formato."""
    parts: List[str] = []
    for block in content["bloques"]:
        kind = block["tipo"]
        if kind == "texto":
            parts.append(f"{block['etiqueta']}: {block['texto']}")
        elif kind == "pasos":
            lines = []
            for number, step in enumerate(block["pasos"], start=1):
                lines.append(f"{number}. {step['titulo']}: {step['texto']}")
                if step.get("expresion"):
                    lines.append(f"   {step['expresion']}")
            if block.get("resultado"):
                lines.append(f"Resultado: {block['resultado']}")
            parts.append("\n".join(lines))
        elif kind == "pregunta":
            lines = [f"Pregunta: {block['enunciado']}"]
            for letter, option in zip("ABCDEFGH", block["opciones"]):
                mark = " (respuesta correcta)" if option["correcta"] else ""
                lines.append(f"{letter}) {option['texto']}{mark}")
                lines.append(f"   Retroalimentación: {option['retroalimentacion']}")
            parts.append("\n".join(lines))
        else:
            raise FormsError(f"Bloque desconocido en el material: {kind}.")
    if content.get("pistas"):
        parts.append("Pistas:\n" + "\n".join(f"• {hint}" for hint in content["pistas"]))
    return "\n\n".join(parts)


def _unit_header(unit: Mapping[str, Any]) -> str:
    return f"Objetivo: {unit['objetivo']}\nGrado y materia: {unit['grado_materia']}\nDestreza: {unit['destreza']}"


# Etiquetas del selector de grado del asistente (GRADE_OPTIONS de domain/catalog.ts del portal).
PORTAL_GRADES = {"8.º EGB": "8vo de básica", "9.º EGB": "9no de básica", "10.º EGB": "10mo de básica"}


def render_task(task: Mapping[str, Any]) -> str:
    """La tarea del recorrido, con los nombres y el orden de los campos del asistente del portal."""
    grade, subject = task["grado_materia"].split(", ")
    return "\n".join(
        (
            "Tarea: cree un camino de aprendizaje con estos datos. Están en el orden en que el portal los pide.",
            f"Área: {subject}",
            f"Grado: {PORTAL_GRADES[grade]}",
            f"Destreza del currículo oficial: {task['codigo_destreza']} — {task['destreza']} "
            "(en el portal se busca por el código o por palabras del texto)",
            f"Objetivo de aprendizaje: {task['objetivo']} (puede copiarlo de aquí)",
            "Nivel cognitivo meta: el que usted considere adecuado.",
        )
    )


def render_map(unit: Mapping[str, Any]) -> str:
    lines = [_unit_header(unit), "", "Nodos:"]
    for number, node in enumerate(unit["nodos"], start=1):
        # Una línea en blanco separa los nodos, y el enunciado va en un solo párrafo: con sus saltos de línea, la última
        # frase de un ejercicio parecía el comienzo del nodo siguiente (ensayo del 2026-11-15). Las palabras no cambian.
        lines.append("")
        lines.append(f"{number}. {node['titulo']} (Bloom: {node['bloom']})")
        exercise = node["ejercicio"]
        statement = " ".join(exercise["enunciado"].split()) if exercise else ""
        lines.append(f"{exercise['tipo']}: {statement}" if exercise else "Sin ejercicio en este nodo")
    return "\n".join(lines)


def render_sheet(unit: Mapping[str, Any]) -> str:
    return "\n\n".join(
        (
            _unit_header(unit),
            "FRAGMENTO DE EXPLICACIÓN O EJEMPLO RESUELTO\n\n" + render_content(unit["contenido"]),
            "EVALUACIÓN FORMATIVA, CON RESPUESTA CORRECTA Y RETROALIMENTACIÓN\n\n" + render_content(unit["evaluacion"]),
        )
    )


# ------------------------------------------------------------------ especificación del formulario
def _section(title: str, text: str = "", page_id: Optional[str] = None) -> Dict[str, Any]:
    section: Dict[str, Any] = {"tipo": "seccion", "titulo": title, "texto": text}
    if page_id is not None:
        section["id"] = page_id
    return section


def _subject(unit: Mapping[str, Any]) -> str:
    """Materia de la unidad: lo que sigue a la última coma de «grado, materia»."""
    return unit["grado_materia"].rsplit(", ", 1)[-1]


def _scale_item(unit: str, item: str, subject: str = "") -> Dict[str, Any]:
    name, help_text, anchors = SCALES[item]
    return {
        "tipo": "opcion",
        "titulo": f"[{unit} · {item}] {name}",
        "ayuda": help_text.format(materia=subject),
        "opciones": [f"{value} — {anchor}" for value, anchor in enumerate(anchors, start=1)] + [NOT_RATED_LABEL],
        "obligatorio": True,
    }


def _choice(title: str, options: Sequence[str], required: bool = True, other: bool = False) -> Dict[str, Any]:
    choice = {"tipo": "opcion", "titulo": title, "opciones": list(options), "obligatorio": required}
    if other:
        choice["otro"] = True
    return choice


def _checkboxes(title: str, options: Sequence[str]) -> Dict[str, Any]:
    return {"tipo": "casillas", "titulo": title, "opciones": list(options), "obligatorio": True}


def _paragraph(title: str, required: bool = False, help_text: str = "") -> Dict[str, Any]:
    paragraph: Dict[str, Any] = {"tipo": "parrafo", "titulo": title, "obligatorio": required}
    if help_text:
        paragraph["ayuda"] = help_text
    return paragraph


def resolve_texts(texts: Optional[Mapping[str, Any]], trial: bool) -> Dict[str, Any]:
    """Solo la prueba con material ajeno a la muestra admite textos pendientes."""
    provided = dict(texts or {})
    missing = [key for key in TEXT_KEYS if not provided.get(key)]
    if missing and not trial:
        raise FormsError(f"Faltan textos del formulario: {', '.join(missing)}.")
    resolved = {key: provided.get(key) or PENDING for key in TEXT_KEYS}
    if resolved["sus"] == PENDING:
        resolved["sus"] = [f"{PENDING} afirmación {number} del SUS" for number in range(1, 11)]
    if len(resolved["sus"]) != len(er.SUS_ITEMS):
        raise FormsError(f"El SUS debe tener {len(er.SUS_ITEMS)} afirmaciones.")
    return resolved


def _opening(texts: Mapping[str, Any], remote: bool = False) -> List[Dict[str, Any]]:
    reviewed = "algunas imágenes y un video" if remote else "algunas imágenes, un video y el portal con el que un docente los prepara"
    presentation = "\n".join(
        (
            "Le invitamos a revisar caminos de aprendizaje de Matemática para Educación General Básica Superior (8.º a 10.º), "
            f"{reviewed}. Un sistema de inteligencia artificial generó "
            "estos caminos como borradores para que un docente los revise. Forman parte del trabajo de titulación de "
            f"{texts['autores']}, dirigido por {texts['tutor']}, {texts['universidad']}.",
            "",
            "• Su participación es voluntaria.",
            "• Puede dejar el cuestionario en cualquier momento antes de enviarlo, sin dar explicaciones. Sus respuestas "
            "parciales no se usarán.",
            "• Sus respuestas se recogen en Google Forms con un código, sin su nombre ni su correo, y el equipo las descarga "
            "para analizarlas. El trabajo publicará puntuaciones y comentarios sin datos que le identifiquen.",
            "• En esta actividad no participan estudiantes ni se usan datos de estudiantes.",
            f"• Para consultas: {texts['contacto']}.",
        )
    )
    return [
        {"tipo": "informacion", "titulo": "Presentación y consentimiento", "texto": presentation},
        {"tipo": "consentimiento", "titulo": CONSENT_TITLE, "si": CONSENT_YES, "no": CONSENT_NO},
        _section("Su perfil", "Estas preguntas ayudan a interpretar los resultados."),
        _choice("¿Cuál es el nivel más alto de formación académica que ha completado?", ACADEMIC_LEVELS, other=True),
        _choice(
            "¿Cuál es su nivel más alto de formación en el área de educación o pedagogía?",
            ("Ninguna", EDUCATION_COURSES, *ACADEMIC_LEVELS),
            other=True,
        ),
        _choice("Años de experiencia en educación", ("Menos de 3", "3 a 5", "6 a 10", "Más de 10")),
        _choice("¿Ha enseñado a estudiantes de 12 a 15 años?", ("Sí", "No")),
        _checkboxes("¿Ha impartido clases de alguna de estas materias? (Seleccione todas las que apliquen)", SUBJECTS),
        _checkboxes(
            "¿Ha diseñado materiales didácticos para alguna de estas materias? (Seleccione todas las que apliquen)", SUBJECTS
        ),
        _choice(
            "¿Qué tan familiarizado/a está con el currículo vigente de EGB Superior (8.º, 9.º y 10.º) en Matemática o "
            "Ciencias Naturales?",
            (
                "No lo conozco",
                "He oído de él, pero no lo he revisado",
                "Lo he revisado de forma general",
                "Lo conozco bien y lo uso (o he usado) para planificar mis clases",
                "Lo conozco a profundidad (podría explicarlo u orientar a otros docentes)",
            ),
        ),
        _choice("¿Ha participado en el desarrollo de este sistema?", ("Sí", "No")),
        _section("Cómo responder", HOW_TO_ANSWER),
        *_example_items(texts["ejemplo"]),
    ]


def _example_items(example: Any) -> List[Dict[str, Any]]:
    """El ejemplo puntuado: una página por bloque, o un aviso cuando aún está pendiente."""
    if isinstance(example, str):
        return [{"tipo": "informacion", "titulo": "Ejemplo puntuado", "texto": example}]
    return [_section(block["titulo"], "\n".join(block["lineas"])) for block in example]


def form_spec(
    expert: str,
    material: Mapping[str, Any],
    order: Mapping[str, Sequence[str]],
    texts: Mapping[str, Any],
    trial: bool,
    remote: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """Un formulario: una página por unidad, en el orden asignado al experto.

    Con ``remote`` (el contexto de ``demo_context`` más ``video_url``), el formulario es el del experto que responde a
    distancia: sin la parte 4 ni el SUS, y con la parte 3 fuera del portal.
    """
    units = {section: {unit["codigo"]: unit for unit in material.get(section, [])} for section in ("mapas", "fichas", "imagenes", "videos")}
    items = _opening(texts, remote=remote is not None)

    items.append(
        _section(
            "Parte 1. Mapas de los caminos (unos 9 minutos)",
            "Verá 6 mapas. Cada uno muestra el objetivo, el grado, la destreza curricular y los nodos en orden, con su nivel "
            "de la taxonomía de Bloom y el enunciado de un ejercicio del nodo cuando lo tiene. Dedique alrededor de un minuto "
            "y medio a cada mapa.",
        )
    )
    for code in order["mapas"]:
        items.append(_section(f"Mapa {code}", render_map(units["mapas"][code])))
        items.extend(_scale_item(code, item) for item in er.MAP_ITEMS)

    items.append(
        _section(
            "Parte 2. Fichas de contenido (unos 12 minutos)",
            "Verá 2 fichas. Cada una trae un fragmento de explicación o ejemplo resuelto y una evaluación formativa del mismo "
            "camino. Son extractos: valore solo lo que aparece en la ficha.",
        )
    )
    sheet_codes = list(order["fichas"])
    for index, code in enumerate(sheet_codes):
        unit = units["fichas"][code]
        last_page = "parte-3" if remote is not None else "parte-4"
        after = f"ficha-{sheet_codes[index + 1]}" if index + 1 < len(sheet_codes) else last_page
        items.append(_section(f"Ficha {code}", render_sheet(unit), page_id=f"ficha-{code}"))
        items.extend(_scale_item(code, item, _subject(unit)) for item in er.SHEET_SCALE_ITEMS)
        # La descripción del error está en su propia página y solo se abre al responder «Sí».
        items.append(
            {
                "tipo": "rama",
                "titulo": f"[{code} · {er.ERROR_ITEM}] {ERROR_TITLE}",
                "opciones": [{"texto": "No", "destino": after}, {"texto": "Sí", "destino": f"detalle-{code}"}],
                "obligatorio": True,
            }
        )
        items.append(_section(f"Ficha {code}: error notado", page_id=f"detalle-{code}"))
        items.append(_paragraph(f"[{code} · {er.ERROR_ITEM} · detalle] {ERROR_DETAIL_TITLE}", required=True))

    if remote is not None:
        items.extend(_remote_demo_and_closing(order, units, remote))
    else:
        items.extend(_session_demo_and_closing(material, order, units, texts))

    prefix = "[PRUEBA] " if trial else ""
    return {
        "experto": expert,
        "titulo": f"{prefix}{FORM_TITLE} ({expert})",
        "descripcion": (
            "Tiempo estimado: unos 30 minutos. Le recomendamos responderlo de una sola vez."
            if remote is not None
            else "Tiempo estimado: unos 52 minutos, en una sola sesión."
        ),
        "items": items,
    }


def _session_demo_and_closing(
    material: Mapping[str, Any],
    order: Mapping[str, Sequence[str]],
    units: Mapping[str, Mapping[str, Any]],
    texts: Mapping[str, Any],
) -> List[Dict[str, Any]]:
    """Partes 4 y 3 y cierre de la sesión con observador (§5 del protocolo)."""
    items: List[Dict[str, Any]] = []
    # La parte 4 va antes de la parte 3 (§5 del protocolo, CD-10): el recorrido mide el primer contacto con el portal.
    task = material["tarea_portal"]
    items.append(
        _section(
            "Parte 4. Recorrido por el portal (unos 15 minutos)",
            "Avise al observador y espere sus indicaciones antes de seguir.\n\n"
            "Ahora usará el portal con el que un docente prepara un camino de aprendizaje. Trabaje como lo haría por su cuenta "
            "y diga en voz alta lo que le resulte confuso. Recibirá ayuda solo si se queda sin poder continuar. Después de cada "
            "paso, el observador le hará una pregunta breve.\n\n"
            f"{render_task(task)}\n\nCuando termine el recorrido, continúe con la página siguiente.",
            page_id="parte-4",
        )
    )

    items.append(
        _section(
            "Parte 3. Imágenes y video en el portal (unos 7 minutos)",
            "Ahora verá en el portal un camino de aprendizaje preparado para esta parte, sobre potencias de números "
            "racionales con exponentes enteros (8.º). Al prepararlo se pidieron ilustraciones, un recurso de video y una "
            "figura. Cada imagen es el primer resultado del sistema, sin selección, y el equipo la aceptó sin revisarla para "
            "que se vea como la vería el estudiante. Por norma, las imágenes no incluyen texto ni números. El video lo "
            "produjo el equipo con una herramienta de generación de video, siguiendo la guía que preparó el sistema: el "
            "primer resultado de cada escena, con la narración y las expresiones que indica la guía añadidas en la misma "
            "herramienta. Una escena de la guía, la que ubica el resultado en la recta numérica, no se incluyó.\n\n"
            "Recorra los nodos en orden y mire la vista del estudiante. No necesita usar los botones del portal. Responda aquí "
            "por cada imagen y por el video, en el orden en que aparecen. Si quiere comentar la figura, dígalo en voz alta.",
            page_id="parte-3",
        )
    )
    for code in order["imagenes"]:
        unit = units["imagenes"][code]
        items.append(_section(f"Imagen {code}"))
        items.append(
            {
                "tipo": "imagen",
                "archivo": unit["archivo"],
                "titulo": f"Imagen {code}",
                "texto": f"Nodo {unit['nodo']}, en {unit['recurso']}.",
            }
        )
        items.append(_choice(f"[{code} · {er.IMAGE_DECISION_ITEM}] {DECISION_TITLE}", tuple(DECISION_LABELS)))
        items.append(_paragraph(f"[{code} · {er.IMAGE_DECISION_ITEM} · detalle] {DECISION_DETAIL_TITLE}"))
        items.append(_scale_item(code, er.IMAGE_SCALE_ITEM))
    for code in order.get("videos", []):
        unit = units["videos"][code]
        items.append(
            _section(
                f"Video {code}",
                f"Nodo {unit['nodo']}, en {unit['recurso']}. Reprodúzcalo completo en la vista del estudiante antes de responder.",
            )
        )
        items.append(_choice(f"[{code} · {er.VIDEO_DECISION_ITEM}] {VIDEO_DECISION_TITLE}", tuple(VIDEO_DECISION_LABELS)))
        items.append(_scale_item(code, er.VIDEO_SCALE_ITEM))

    items.append(_section("Para terminar", SUS_INSTRUCTION))
    items.extend(
        {"tipo": "escala", "titulo": f"[{er.SUS_UNIT} · {item}] {statement}", "obligatorio": True}
        for item, statement in zip(er.SUS_ITEMS, texts["sus"])
    )
    items.append({"tipo": "corto", "titulo": "¿Cuántos minutos le tomó en total?", "obligatorio": True})
    items.append(_choice(GENERATION_TIME_TITLE, GENERATION_TIME_LABELS))
    items.append(_choice(TIME_SAVING_TITLE, TIME_SAVING_LABELS))
    items.append(_paragraph("¿Hubo algo que le impidiera valorar bien el material?"))
    items.append(_paragraph("¿Qué cambiaría primero en estos caminos antes de usarlos en clase?"))
    items.append(_paragraph("¿Qué cambiaría primero en el portal?"))
    return items


def _remote_demo_and_closing(
    order: Mapping[str, Sequence[str]],
    units: Mapping[str, Mapping[str, Any]],
    remote: Mapping[str, Any],
) -> List[Dict[str, Any]]:
    """Parte 3 fuera del portal y cierre sin SUS, para el experto que responde a distancia (§11, 2026-12-01)."""
    path = "\n".join(remote["camino"])
    items: List[Dict[str, Any]] = [
        _section(
            "Parte 3. Imágenes y video (unos 7 minutos)",
            "Estas imágenes y este video son parte de un camino de aprendizaje preparado para esta parte, sobre potencias de "
            "números racionales con exponentes enteros (8.º). Al prepararlo se pidieron ilustraciones y un recurso de video. "
            "Cada imagen es el primer resultado del sistema, sin selección, y el equipo la aceptó sin revisarla para que se vea "
            "como la vería el estudiante. Por norma, las imágenes no incluyen texto ni números. El video lo produjo el equipo "
            "con una herramienta de generación de video, siguiendo la guía que preparó el sistema: el primer resultado de cada "
            "escena, con la narración y las expresiones que indica la guía añadidas en la misma herramienta. Una escena de la "
            "guía, la que ubica el resultado en la recta numérica, no se incluyó.\n\n"
            f"El camino tiene estos nodos, en este orden:\n{path}\n\n"
            "Con cada imagen verá el nodo y el recurso donde aparece, y el texto de ese recurso tal como lo lee el estudiante, "
            "con el lugar de la imagen marcado. Responda por cada imagen y por el video, en el orden en que aparecen.",
            page_id="parte-3",
        )
    ]
    for code in order["imagenes"]:
        context = remote["unidades"][code]
        where = f"Nodo {context['nodo']} (Bloom: {context['bloom']}), en el recurso {context['recurso']}."
        items.append(
            _section(
                f"Imagen {code}",
                f"{where}\n\nTexto del recurso, tal como lo ve el estudiante:\n\n{context['texto']}",
            )
        )
        items.append({"tipo": "imagen", "archivo": units["imagenes"][code]["archivo"], "titulo": f"Imagen {code}", "texto": where})
        items.append(_choice(f"[{code} · {er.IMAGE_DECISION_ITEM}] {DECISION_TITLE}", tuple(DECISION_LABELS)))
        items.append(_paragraph(f"[{code} · {er.IMAGE_DECISION_ITEM} · detalle] {DECISION_DETAIL_TITLE}"))
        items.append(_scale_item(code, er.IMAGE_SCALE_ITEM))
    for code in order.get("videos", []):
        context = remote["unidades"][code]
        items.append(
            _section(
                f"Video {code}",
                f"Nodo {context['nodo']} (Bloom: {context['bloom']}), en el recurso {context['recurso']}. En la vista del "
                "estudiante, este recurso muestra solo el video.\n\n"
                f"Véalo completo, con sonido, antes de responder: {remote['video_url']}",
            )
        )
        items.append(_choice(f"[{code} · {er.VIDEO_DECISION_ITEM}] {VIDEO_DECISION_TITLE}", tuple(VIDEO_DECISION_LABELS)))
        items.append(_scale_item(code, er.VIDEO_SCALE_ITEM))

    items.append(_section("Para terminar"))
    items.append(_paragraph("¿Hubo algo que le impidiera valorar bien el material?"))
    items.append(_paragraph("¿Qué cambiaría primero en estos caminos antes de usarlos en clase?"))
    items.append(_paragraph(PREP_TIME_TITLE, help_text=PREP_TIME_HELP))
    return items


def demo_context(review_dir: Path, manifest: Mapping[str, Any]) -> Dict[str, Any]:
    """Nodos del camino de demostración y texto del recurso de cada imagen, del borrador registrado en el build."""
    demo = manifest.get("camino_de_demostracion")
    if not demo:
        raise FormsError("El build no tiene camino de demostración; el formulario a distancia lo necesita.")
    path = review_dir.parent / demo["directorio"] / "drafts" / f"{demo['draft_id']}.json"
    if not path.is_file():
        raise FormsError(f"No se encuentra el borrador del camino de demostración: {path}.")
    if er.sha256_file(path) != demo["borrador_sha256"]:
        raise FormsError(f"{path.name} no coincide con el SHA-256 registrado en el build.")
    bundle = json.loads(path.read_text(encoding="utf-8"))["bundle"]
    nodes = {node["node_id"]: (index, node) for index, node in enumerate(bundle["nodes"], start=1)}

    def locate(reference: Mapping[str, Any]) -> Tuple[Dict[str, str], Mapping[str, Any]]:
        index, node = nodes[reference["node_id"]]
        artifact = next(a for a in node["artifacts"] if a["artifact_id"] == reference["artifact_id"])
        place = {
            "nodo": f"{index}. {node['title']}",
            "bloom": er.BLOOM_LABELS[node["bloom_level"]],
            "recurso": er.ARTIFACT_LABELS.get(artifact["artifact_type"], artifact["artifact_type"]),
        }
        return place, artifact

    context: Dict[str, Any] = {
        "camino": [
            f"{index}. {node['title']} (Bloom: {er.BLOOM_LABELS[node['bloom_level']]})"
            for index, node in enumerate(bundle["nodes"], start=1)
        ],
        "unidades": {},
    }
    for reference in demo.get("imagenes", []):
        place, artifact = locate(reference)
        parts: List[str] = []
        for block in artifact["content_payload"].get("blocks") or []:
            if block["kind"] == "TEXT":
                parts.append(block["text"])
            elif block["kind"] == "MEDIA" and block.get("block_id") == reference["block_id"]:
                parts.append(REMOTE_IMAGE_MARK.format(code=reference["codigo"]))
            elif block["kind"] == "MEDIA":
                parts.append("[Otra imagen del recurso]")
            else:
                raise FormsError(f"Bloque {block['kind']} en el recurso de {reference['codigo']}: no se sabe mostrarlo como texto.")
        if REMOTE_IMAGE_MARK.format(code=reference["codigo"]) not in parts:
            raise FormsError(f"La imagen {reference['codigo']} no está en los bloques de su recurso.")
        context["unidades"][reference["codigo"]] = {**place, "texto": "\n\n".join(parts)}
    for reference in demo.get("videos", []):
        place, _ = locate(reference)
        context["unidades"][reference["codigo"]] = place
    return context


APPS_SCRIPT = """// Generado por scripts/expert_review_forms.py (ER-R5). No se edita a mano: se vuelve a generar.
//
// 1. Suba a una carpeta de Google Drive estas imágenes, de la carpeta imagenes/ del build: __IMAGENES__.
// 2. Pegue el identificador de esa carpeta en CARPETA_IMAGENES.
// 3. En script.google.com, cree un proyecto, pegue este archivo y ejecute crearFormularios.
// 4. Copie del registro de ejecución los enlaces de cada formulario.

const CARPETA_IMAGENES = "PEGAR_AQUI_EL_ID_DE_LA_CARPETA";
const ESPECIFICACION = __ESPECIFICACION__;

function crearFormularios() {
  const carpeta = DriveApp.getFolderById(CARPETA_IMAGENES);
  ESPECIFICACION.forEach(function (spec) {
    const form = FormApp.create(spec.titulo)
      .setDescription(spec.descripcion)
      .setCollectEmail(false)
      .setProgressBar(true)
      .setAllowResponseEdits(false)
      .setShowLinkToRespondAgain(false)
      .setPublishingSummary(false)
      .setConfirmationMessage("Gracias por su tiempo.");
    // Las ramas apuntan a páginas que aún no existen al crear la pregunta: se enlazan al final.
    const paginas = {};
    const ramas = [];
    spec.items.forEach(function (item) { agregarItem(form, item, carpeta, paginas, ramas); });
    ramas.forEach(function (rama) {
      rama.pregunta.setChoices(rama.opciones.map(function (opcion) {
        const destino = paginas[opcion.destino];
        if (!destino) { throw new Error("Página de destino desconocida: " + opcion.destino); }
        return rama.pregunta.createChoice(opcion.texto, destino);
      }));
    });
    Logger.log(spec.experto + " responder: " + form.getPublishedUrl());
    Logger.log(spec.experto + " editar: " + form.getEditUrl());
  });
}

function agregarItem(form, item, carpeta, paginas, ramas) {
  switch (item.tipo) {
    case "seccion": {
      const pagina = form.addPageBreakItem().setTitle(item.titulo).setHelpText(item.texto);
      if (item.id) { paginas[item.id] = pagina; }
      break;
    }
    case "rama":
      ramas.push({
        pregunta: form.addMultipleChoiceItem().setTitle(item.titulo).setRequired(item.obligatorio),
        opciones: item.opciones,
      });
      break;
    case "informacion":
      form.addSectionHeaderItem().setTitle(item.titulo).setHelpText(item.texto);
      break;
    case "imagen":
      form.addImageItem()
        .setImage(carpeta.getFilesByName(item.archivo).next().getBlob())
        .setTitle(item.titulo)
        .setHelpText(item.texto);
      break;
    case "consentimiento":
      const consentimiento = form.addMultipleChoiceItem().setTitle(item.titulo).setRequired(true);
      consentimiento.setChoices([
        consentimiento.createChoice(item.si, FormApp.PageNavigationType.CONTINUE),
        consentimiento.createChoice(item.no, FormApp.PageNavigationType.SUBMIT),
      ]);
      break;
    case "opcion": {
      const opcion = form.addMultipleChoiceItem().setTitle(item.titulo).setChoiceValues(item.opciones)
        .setRequired(item.obligatorio);
      if (item.ayuda) { opcion.setHelpText(item.ayuda); }
      if (item.otro) { opcion.showOtherOption(true); }
      break;
    }
    case "casillas":
      form.addCheckboxItem().setTitle(item.titulo).setChoiceValues(item.opciones).setRequired(item.obligatorio);
      break;
    case "escala":
      form.addScaleItem().setTitle(item.titulo).setBounds(1, 5)
        .setLabels("Totalmente en desacuerdo", "Totalmente de acuerdo").setRequired(item.obligatorio);
      break;
    case "corto":
      form.addTextItem().setTitle(item.titulo).setRequired(item.obligatorio);
      break;
    case "parrafo": {
      const parrafo = form.addParagraphTextItem().setTitle(item.titulo).setRequired(item.obligatorio);
      if (item.ayuda) { parrafo.setHelpText(item.ayuda); }
      break;
    }
    default:
      throw new Error("Tipo de ítem desconocido: " + item.tipo);
  }
}
"""


def read_build(review_dir: Path) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    try:
        return tuple(  # type: ignore[return-value]
            json.loads((review_dir / name).read_text(encoding="utf-8"))
            for name in ("material.json", "orden.json", "manifest.json")
        )
    except FileNotFoundError as error:
        raise FormsError(f"El directorio no viene de expert_review.py build: falta {Path(error.filename).name}.") from error


def apps_script(specs: Sequence[Mapping[str, Any]], image_files: Sequence[str]) -> str:
    spec_json = json.dumps(list(specs), ensure_ascii=False, indent=1)
    return APPS_SCRIPT.replace("__IMAGENES__", ", ".join(image_files)).replace("__ESPECIFICACION__", spec_json)


def generate(args: argparse.Namespace) -> Dict[str, Any]:
    if args.output_dir.exists():
        raise FormsError(f"{args.output_dir} ya existe; cada generación va a un directorio nuevo.")
    material, order, manifest = read_build(args.review_dir)
    trial = bool(manifest["trial"])
    raw_texts = json.loads(args.textos.read_text(encoding="utf-8")) if args.textos else None
    texts = resolve_texts(raw_texts, trial)
    remote: Optional[Dict[str, Any]] = None
    # Los formularios de sesión son los de orden.json (E1 y E2); el de E3 es una copia manual del de E1 (§11, 2026-12-01).
    experts: Sequence[str] = tuple(order)
    if args.remoto:
        if args.remoto not in order:
            raise FormsError(f"{args.remoto} no tiene orden de presentación en orden.json.")
        if not args.video_url:
            raise FormsError("El formulario a distancia necesita --video-url con el enlace al video.")
        remote = {**demo_context(args.review_dir, manifest), "video_url": args.video_url}
        experts = (args.remoto,)
    elif args.video_url:
        raise FormsError("--video-url solo se usa con --remoto.")
    specs = [form_spec(expert, material, order[expert], texts, trial, remote) for expert in experts]
    script = apps_script(specs, sorted(image["archivo"] for image in material["imagenes"]))

    args.output_dir.mkdir(parents=True)
    (args.output_dir / "formularios.gs").write_text(script, encoding="utf-8")
    er.write_json(
        args.output_dir / "manifest.json",
        {
            "trial": trial,
            "material_sha256": er.sha256_file(args.review_dir / "material.json"),
            "orden_sha256": er.sha256_file(args.review_dir / "orden.json"),
            "script_sha256": er.sha256_file(Path(__file__).resolve()),
            "textos_pendientes": [key for key in TEXT_KEYS if not (raw_texts or {}).get(key)],
            "remoto": args.remoto,
            "video_url": args.video_url,
        },
    )
    return {"specs": specs}


# ------------------------------------------------------------------ conversión de respuestas
def _answer_value(item: str, label: str) -> str:
    """Valor que espera ``analyze`` para la etiqueta elegida; una etiqueta vacía es una respuesta no recibida."""
    label = label.strip()
    if not label:
        return ""
    if item == er.ERROR_ITEM:
        mapping: Mapping[str, str] = ERROR_LABELS
    elif item == er.IMAGE_DECISION_ITEM:
        mapping = DECISION_LABELS
    elif item == er.VIDEO_DECISION_ITEM:
        mapping = VIDEO_DECISION_LABELS
    elif item in er.SUS_ITEMS:
        mapping = {str(value): str(value) for value in range(1, 6)}
    elif label == NOT_RATED_LABEL:
        return er.NOT_RATED
    else:
        mapping = {str(value): str(value) for value in range(1, 6)}
        label = label.split(" — ", 1)[0]
    if label not in mapping:
        raise FormsError(f"Respuesta no reconocida en el ítem {item}: {label}.")
    return mapping[label]


def read_form_row(path: Path) -> Tuple[List[str], Dict[str, str]]:
    """Columnas y única fila de la descarga de un formulario."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fields = list(reader.fieldnames or [])
    if len(rows) != 1:
        raise FormsError(f"{path.name}: se esperaba una respuesta y hay {len(rows)}.")
    return fields, rows[0]


def convert_form(
    expert: str, path: Path, material: Mapping[str, Any], order: Mapping[str, Mapping[str, List[str]]]
) -> Tuple[List[Dict[str, str]], List[Dict[str, str]]]:
    fields, answer = read_form_row(path)
    if answer.get(CONSENT_TITLE, "").strip() != CONSENT_YES:
        raise FormsError(f"{path.name}: la respuesta no tiene consentimiento; no se usa.")

    coded: Dict[Tuple[str, str], Dict[str, str]] = {}
    profile: List[Dict[str, str]] = []
    for field in fields[1:]:  # La primera columna es la marca temporal.
        match = TITLE_PATTERN.match(field)
        if match is not None:
            coded.setdefault((match["unidad"], match["item"]), {})["comentario" if match["detalle"] else "valor"] = answer[field]
        elif field != CONSENT_TITLE:
            profile.append({"experto": expert, "pregunta": field, "respuesta": answer[field].strip()})

    rows: List[Dict[str, str]] = []
    for template in er.response_template(material, order):
        if template["experto"] != expert:
            continue
        key = (template["unidad"], template["item"])
        if key not in coded or "valor" not in coded[key]:
            raise FormsError(f"{path.name}: falta la columna del ítem {key[0]} {key[1]}.")
        rows.append(
            {
                **template,
                "valor": _answer_value(key[1], coded[key]["valor"]),
                "comentario": coded[key].get("comentario", "").strip(),
            }
        )
    return rows, profile


def convert(args: argparse.Namespace) -> Dict[str, Any]:
    if args.output_dir.exists():
        raise FormsError(f"{args.output_dir} ya existe; cada conversión va a un directorio nuevo.")
    material, order, _ = read_build(args.review_dir)
    responses: List[Dict[str, str]] = []
    profile: List[Dict[str, str]] = []
    downloads = [(expert, path) for expert, path in (("E1", args.e1), ("E2", args.e2), ("E3", args.e3)) if path is not None]
    for expert, path in downloads:
        expert_rows, expert_profile = convert_form(expert, path, material, order)
        responses.extend(expert_rows)
        profile.extend(expert_profile)
    er.check_responses(responses, material)

    args.output_dir.mkdir(parents=True)
    er.write_csv(args.output_dir / "respuestas.csv", er.RESPONSE_FIELDS, responses)
    er.write_csv(args.output_dir / "perfil.csv", ["experto", "pregunta", "respuesta"], profile)
    er.write_json(
        args.output_dir / "manifest.json",
        {
            "material_sha256": er.sha256_file(args.review_dir / "material.json"),
            "descargas": {path.name: er.sha256_file(path) for _, path in downloads},
            "script_sha256": er.sha256_file(Path(__file__).resolve()),
        },
    )
    return {"respuestas": len(responses), "perfil": len(profile)}


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    generate_parser = commands.add_parser("generate", help="Escribe el Apps Script que crea los formularios.")
    generate_parser.add_argument("--review-dir", type=Path, required=True)
    generate_parser.add_argument("--output-dir", type=Path, required=True)
    generate_parser.add_argument("--textos", type=Path, help="JSON con autores, tutor, universidad, contacto, ejemplo y sus.")
    generate_parser.add_argument("--remoto", help="Solo el formulario de este experto, para responder a distancia (sin parte 4 ni SUS).")
    generate_parser.add_argument("--video-url", help="Enlace al video del camino de demostración (solo con --remoto).")

    convert_parser = commands.add_parser("convert", help="Pasa las descargas de los formularios a respuestas.csv.")
    convert_parser.add_argument("--review-dir", type=Path, required=True)
    convert_parser.add_argument("--e1", type=Path, required=True)
    convert_parser.add_argument("--e2", type=Path, help="Descarga del formulario a distancia de E2, si respondió.")
    convert_parser.add_argument("--e3", type=Path, help="Descarga de la copia del formulario de E1 que respondió E3.")
    convert_parser.add_argument("--output-dir", type=Path, required=True)

    args = parser.parse_args(argv)
    try:
        if args.command == "generate":
            generate(args)
            print(f"Apps Script: {args.output_dir / 'formularios.gs'}")
        else:
            result = convert(args)
            print(f"Respuestas: {result['respuestas']}; perfil: {result['perfil']}.")
    except (FormsError, er.ExpertReviewError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
