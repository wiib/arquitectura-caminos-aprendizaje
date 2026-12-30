"""
Corrección de la resolución por el modelo del servidor (ADR-020; PLAN-retroalimentacion-servidor.md, F1).

La app la pide con un botón; el servidor la resuelve en BACK -> NUBE con los guardrails de la corrección y el código de
clase autoriza la llamada. Sin llamadas reales: los niveles son clientes falsos.
"""

import json
import tempfile
from pathlib import Path

import jsonschema
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.cloud_generation_service.api.dependencies import (
    get_course_service,
    get_feedback_correction_service,
    get_review_service,
)
from src.cloud_generation_service.feedback import (
    CorrectionUnavailableError,
    FeedbackCorrectionService,
    build_correction_messages,
)
from src.cloud_generation_service.feedback import correction_guardrails as guard
from src.cloud_generation_service.governance import (
    CourseRepository,
    CourseService,
    DraftRepository,
    MaterialStore,
    ReviewService,
    published_bundle_access,
)
from src.cloud_generation_service.main import app
from src.shared.models import FeedbackCorrectionRequest, FeedbackCorrectionResponse, InferenceTier

SCHEMAS = Path(__file__).resolve().parents[2] / "src" / "shared" / "schemas"
TEACHER = {"X-User-Id": "doc_1"}

GOOD = (
    "Revisa tu primer paso: escribiste juntas las cifras 7 y 8 después del punto. Una fracción es una división, "
    "así que divide el numerador para el denominador y compara tu resultado con las opciones."
)
REVEALS = (
    "Revisa tu primer paso: una fracción es una división, así que al dividir el numerador para el denominador "
    "obtienes 0.875 y no las cifras juntas que escribiste en tu respuesta."
)


def _request(**overrides) -> FeedbackCorrectionRequest:
    data = {
        "class_code": "K7M2QX",
        "exercise_text": "Convierte la fracción a número decimal. ¿Cuál es la expresión decimal de 7/8?",
        "correct_answer": "0.875",
        "student_answer": "0.78",
        "student_work": "1) 7/8 = 0.78\nRespuesta: 0.78",
        "diagnosed_error": "escribiste juntas las cifras del numerador y del denominador en lugar de dividir",
        "template_id": "tpl_1",
        "teacher_message": "Revisemos algo: escribiste juntas las cifras. Recuerda que una fracción es una división.",
        "is_correct": False,
        "attempt_number": 1,
        "target_tone": "ENCOURAGING",
    }
    data.update(overrides)
    return FeedbackCorrectionRequest(**data)


class FakeClient:
    def __init__(self, replies=None, configured=True, error=None):
        self.replies = list(replies or [])
        self.configured = configured
        self.error = error
        self.calls = []

    def is_configured(self):
        return self.configured

    def invoke_structured_generation(self, messages):
        self.calls.append(messages)
        if self.error:
            raise self.error
        reply = self.replies.pop(0)
        payload = reply if isinstance(reply, dict) else {"mensaje": reply}
        return payload, {"provider": "fake", "model": "fake-1", "prompt_tokens": 120, "completion_tokens": 40,
                         "generation_time_ms": 5, "estimated_cost_usd": 0.0001}


def _service(back=None, cloud=None) -> FeedbackCorrectionService:
    back = back or FakeClient(configured=False)
    cloud = cloud or FakeClient(configured=False)
    return FeedbackCorrectionService(back_client_factory=lambda: back, cloud_client_factory=lambda: cloud)


# ------------------------------------------------------------------ contrato
def _schema(name):
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


def test_request_passes_pydantic_and_json_schema():
    payload = _request().model_dump(mode="json")
    jsonschema.validate(payload, _schema("feedback_correction_request.json"))


@pytest.mark.parametrize(
    "change",
    [
        {"client_id": "abc"},           # no se aceptan identificadores del teléfono (RNF-14)
        {"nickname": "Ana"},
        {"attempt_number": 0},
        {"student_work": "x" * 601},
        {"target_tone": "SARCASTIC"},
        {"exercise_text": ""},
    ],
)
def test_request_rejects_identifiers_and_out_of_range_values(change):
    payload = {**_request().model_dump(mode="json"), **change}
    with pytest.raises(ValidationError):
        FeedbackCorrectionRequest(**payload)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(payload, _schema("feedback_correction_request.json"))


def test_schema_and_model_declare_the_same_request_fields():
    schema = _schema("feedback_correction_request.json")
    assert set(schema["properties"]) == set(FeedbackCorrectionRequest.model_fields)
    required = {name for name, f in FeedbackCorrectionRequest.model_fields.items() if f.is_required()}
    assert set(schema["required"]) == required


def test_response_passes_pydantic_and_json_schema():
    response = _service(cloud=FakeClient([GOOD])).correct(_request())
    jsonschema.validate(response.model_dump(mode="json"), _schema("feedback_correction_response.json"))
    assert set(_schema("feedback_correction_response.json")["properties"]) == set(FeedbackCorrectionResponse.model_fields)


# ------------------------------------------------------------------ prompt
def test_prompt_has_the_approved_turn_and_no_identifiers():
    system, user = build_correction_messages(_request(class_code="K7M2QX"))
    assert system["role"] == "system" and '{"mensaje": "..."}' in system["content"]
    assert "25 a 60 palabras" in system["content"]
    # v2: no repetir al docente y citar el paso con error; v3: regla general y ejemplo con otros números.
    assert "no lo repitas" in system["content"] and "cita el paso con error" in system["content"]
    assert "regla que debía aplicar" in system["content"] and "ejemplo corto con otros números" in system["content"]
    assert "sin LaTeX ni asteriscos" in system["content"]
    assert user["content"].splitlines() == [
        "Ejercicio: Convierte la fracción a número decimal. ¿Cuál es la expresión decimal de 7/8?",
        "Respuesta correcta: 0.875",
        "Respuesta del estudiante: 0.78",
        "Desarrollo del estudiante: 1) 7/8 = 0.78",
        "Respuesta: 0.78",
        "Error probable (según el docente): escribiste juntas las cifras del numerador y del denominador en lugar de dividir",
        "Mensaje del docente (ya lo leyó): Revisemos algo: escribiste juntas las cifras. Recuerda que una fracción es una división.",
        "Tono: cálido, que anime a revisar el error e intentarlo de nuevo",
        "Intento: 1",
        "Dar la respuesta: no",
    ]
    assert "K7M2QX" not in system["content"] + user["content"]


def test_prompt_without_work_or_error_and_reveal_from_the_third_attempt():
    _, user = build_correction_messages(_request(student_work=None, diagnosed_error=None, attempt_number=3))
    lines = user["content"].splitlines()
    assert "Desarrollo del estudiante: no lo escribió" in lines
    assert "Error probable (según el docente): ninguno" in lines
    assert lines[-1] == "Dar la respuesta: sí"
    _, correct = build_correction_messages(_request(is_correct=True, attempt_number=1))
    assert correct["content"].splitlines()[-1] == "Dar la respuesta: sí"


# ------------------------------------------------------------------ guardrails
def _check(text, **kw):
    args = {"is_correct": False, "may_reveal_answer": False, "correct_answer": "0.875",
            "teacher_message": "Recuerda que una fracción es una división."}
    args.update(kw)
    return guard.validate(text, **args)


def test_guardrails_accept_a_correction_with_rule_and_example():
    text = ("El primer error está en tu paso 1: multiplicaste por 3 solo 1/4 y dejaste 1/5 igual. La regla es "
            "a × (b + c) = a × b + a × c. Por ejemplo, 2 × (3 + 7) = 2 × 3 + 2 × 7. Aplica lo mismo a cada "
            "fracción de tu ejercicio y revisa el resultado.")
    # Los símbolos de las fórmulas cuentan como palabras en R-GD01: 61 aquí, dentro del tope de 75.
    assert len(text.split()) == 61
    assert guard.validate(text, is_correct=False, may_reveal_answer=False, correct_answer="3/4 + 3/5",
                          teacher_message="Recuerda que se multiplica cada término.").passed
    assert guard.validate(" ".join(["palabra"] * 75) + ".", is_correct=True, may_reveal_answer=True,
                          correct_answer="x", teacher_message="").passed


def test_guardrails_accept_a_correction_with_numbers_and_symbols():
    assert _check(GOOD).passed
    assert _check("Revisa el segundo paso: al pasar 3 al otro lado cambia su signo, entonces queda x > 2 y no "
                  "x < 2. Vuelve a escribir la desigualdad con cuidado y compara.").passed


@pytest.mark.parametrize(
    "text, rule",
    [
        ("Revisa tu primer paso con calma.", "R-GD01"),
        (" ".join(["palabra"] * 76) + ".", "R-GD01"),
        (GOOD.replace("Revisa", "**Revisa**"), "R-GD03"),
        (GOOD.replace("Revisa", "Como modelo de lenguaje, revisa"), "R-GD03"),
        ("¡Muy bien! " + GOOD, "R-GD03"),
        (GOOD[:-1] + " y", "R-GD04"),
        (REVEALS, "R-GD05"),
    ],
)
def test_guardrails_reject(text, rule):
    check = _check(text)
    assert not check.passed and check.rule == rule


def test_answer_may_appear_from_the_third_attempt_or_if_the_teacher_already_gave_it():
    assert _check(REVEALS, may_reveal_answer=True).passed
    assert _check(REVEALS, teacher_message="Recuerda que 7/8 es 0.875.").passed


def test_quoting_the_students_own_work_is_not_revealing_the_answer():
    quoting = ("En tu paso 1 escribiste 7/8 = 0.875, que está bien, pero luego elegiste otra opción. Revisa que la "
               "respuesta que marcas sea la misma que obtuviste al dividir.")
    assert not _check(quoting).passed
    assert _check(quoting, student_work="1) 7/8 = 7 ÷ 8 = 0.875\nRespuesta: 0.875").passed
    assert _check(quoting, student_work=None).rule == "R-GD05"


def test_service_passes_the_students_work_to_the_guardrails():
    quoting = ("En tu paso 1 escribiste 7/8 = 0.875, que está bien, pero luego elegiste otra opción. Revisa que la "
               "respuesta que marcas sea la misma que obtuviste al dividir.")
    response = _service(cloud=FakeClient([quoting])).correct(_request(student_work="1) 7/8 = 0.875\nRespuesta: 0.78"))
    assert response.text == quoting


def test_answer_check_is_a_whole_term_not_a_substring():
    assert guard.contains_answer("obtienes 0.875.", "0.875")
    assert not guard.contains_answer("el 40 no es la respuesta", "4")
    assert not guard.contains_answer("x = 4.5", "4")
    assert guard.contains_answer("la respuesta es x < -3, revisa", "x < -3")


def test_praise_check_uses_the_first_sentence_and_ignores_decimals():
    assert guard.first_sentence("Obtuviste 0.78. Correcto sería dividir.") == "Obtuviste 0.78"
    assert _check("Obtuviste 0.78 porque juntaste cifras. Lo correcto es dividir el numerador para el denominador "
                  "y comparar el resultado con las opciones.").passed


# ------------------------------------------------------------------ servicio (BACK -> NUBE)
def test_back_resolves_and_cloud_is_never_called():
    back, cloud = FakeClient([GOOD]), FakeClient([GOOD])
    response = _service(back, cloud).correct(_request())
    assert response.tier == InferenceTier.BACK and response.source == "BACK_SERVER"
    assert response.prompt_id == "cloud.feedback_correction" and response.prompt_version == "feedback-correction-v3"
    assert response.usage.model == "fake-1" and response.usage.completion_tokens == 40
    assert cloud.calls == []


def test_back_text_rejected_by_guardrails_escalates_to_cloud_with_reason_in_trace():
    back, cloud = FakeClient([REVEALS]), FakeClient([GOOD])
    response = _service(back, cloud).correct(_request())
    assert response.tier == InferenceTier.CLOUD and response.source == "CLOUD_FALLBACK"
    assert response.text == GOOD
    back_entry = response.tier_trace[0]
    assert back_entry.tier == InferenceTier.BACK and back_entry.outcome == "FAILED"
    assert back_entry.detail.startswith("R-GD05")


def test_unconfigured_back_is_skipped_and_cloud_resolves():
    response = _service(cloud=FakeClient([GOOD])).correct(_request())
    assert response.tier == InferenceTier.CLOUD
    assert [(e.tier, e.outcome) for e in response.tier_trace] == [
        (InferenceTier.BACK, "SKIPPED_UNAVAILABLE"),
        (InferenceTier.CLOUD, "SUCCEEDED"),
    ]


def test_missing_message_field_or_provider_error_fails_the_tier():
    back = FakeClient([{"texto": GOOD}])
    cloud = FakeClient(error=TimeoutError("sin respuesta"))
    with pytest.raises(CorrectionUnavailableError) as exc:
        _service(back, cloud).correct(_request())
    trace = {e.tier: e for e in exc.value.trace}
    assert trace[InferenceTier.BACK].detail == "Respuesta sin el campo «mensaje»"
    assert trace[InferenceTier.CLOUD].detail == "TimeoutError"


def test_console_trace_survives_a_cp1252_console(monkeypatch):
    """Regresión: en una consola de Windows (cp1252) el «−» de la v3 tumbaba la llamada con UnicodeEncodeError."""
    import io
    import sys
    from types import SimpleNamespace

    from src.cloud_generation_service.llm.openai_compatible_client import OpenAICompatibleClient

    console = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", console)
    fake_self = SimpleNamespace(provider_label="Proveedor", model="modelo",
                                _format_content=OpenAICompatibleClient._format_content)
    messages = build_correction_messages(_request())
    assert "−" in messages[0]["content"]
    OpenAICompatibleClient._print_messages_to_console(fake_self, messages)  # no lanza
    console.flush()
    assert b"Eres docente" in console.buffer.getvalue()


def test_clients_get_no_time_limit(monkeypatch):
    """RS-D10 (2026-11-26): la corrección que pide el estudiante no tiene límite de tiempo en el servidor."""
    captured = {}

    def fake_build(descriptor, **kwargs):
        captured.update(kwargs)
        return FakeClient([GOOD])

    monkeypatch.setattr("src.cloud_generation_service.feedback.correction_service.build_text_client", fake_build)
    service = FeedbackCorrectionService(back_client_factory=lambda: FakeClient(configured=False))
    service.correct(_request())
    assert captured.get("timeout_seconds") is None and captured["temperature"] == 0.2


# ------------------------------------------------------------------ ruta
@pytest.fixture
def env():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        reviews = ReviewService(DraftRepository(root / "drafts"), MaterialStore(root / "materials"), bundles_dir=root / "bundles")
        courses = CourseService(
            repository=CourseRepository(root / "courses"),
            published_bundle_ids=lambda: set(),
            bundle_access=published_bundle_access(reviews),
            latest_published_version=reviews.latest_published_version,
        )
        state = {"service": _service(cloud=FakeClient([GOOD]))}
        app.dependency_overrides[get_review_service] = lambda: reviews
        app.dependency_overrides[get_course_service] = lambda: courses
        app.dependency_overrides[get_feedback_correction_service] = lambda: state["service"]
        try:
            client = TestClient(app)
            code = client.post("/api/v1/courses", json={"name": "9no A"}, headers=TEACHER).json()["class_code"]
            yield client, code, state
        finally:
            app.dependency_overrides.clear()


def _body(code, **overrides):
    return {**_request().model_dump(mode="json"), "class_code": code, **overrides}


def test_route_returns_the_validated_correction(env):
    client, code, _ = env
    r = client.post("/api/v1/feedback/correction", json=_body(code.lower()))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["text"] == GOOD and body["tier"] == "CLOUD" and body["source"] == "CLOUD_FALLBACK"
    jsonschema.validate(body, _schema("feedback_correction_response.json"))


@pytest.mark.parametrize("code", ["ZZZZZZ", "abc"])
def test_route_rejects_unknown_or_malformed_class_code_without_calling_a_model(env, code):
    client, _, state = env
    cloud = FakeClient([GOOD])
    state["service"] = _service(cloud=cloud)
    r = client.post("/api/v1/feedback/correction", json=_body(code))
    assert r.status_code == 403
    assert "código de clase" in r.json()["detail"]
    assert cloud.calls == []


def test_route_rejects_extra_identifiers(env):
    client, code, _ = env
    r = client.post("/api/v1/feedback/correction", json=_body(code, client_id="phone-1"))
    assert r.status_code == 422


def test_route_returns_503_with_trace_when_no_tier_gives_a_valid_text(env):
    client, code, state = env
    state["service"] = _service(back=FakeClient([REVEALS]), cloud=FakeClient(configured=False))
    r = client.post("/api/v1/feedback/correction", json=_body(code))
    assert r.status_code == 503
    detail = r.json()["detail"]
    assert detail["message"].startswith("No se pudo obtener la ayuda del modelo")
    assert [e["outcome"] for e in detail["tier_trace"]] == ["FAILED", "SKIPPED_UNAVAILABLE"]
