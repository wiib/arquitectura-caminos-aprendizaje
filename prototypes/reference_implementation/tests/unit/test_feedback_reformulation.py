"""
Reformulación de la plantilla en el servidor (regla 7 de la enmienda de ADR-017; PLAN-reformulacion-servidor.md, F1).

La app la pide sola cuando el modelo local no está disponible o su reformulación no se acepta; el servidor la resuelve
en BACK -> NUBE con los mismos guardrails que el modelo local y el código de clase autoriza la llamada. Sin llamadas
reales: los niveles son clientes falsos.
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
    get_feedback_reformulation_service,
    get_review_service,
)
from src.cloud_generation_service.feedback import (
    FeedbackReformulationService,
    ReformulationUnavailableError,
    build_reformulation_messages,
)
from src.cloud_generation_service.feedback import reformulation_guardrails as guard
from src.cloud_generation_service.governance import (
    CourseRepository,
    CourseService,
    DraftRepository,
    MaterialStore,
    ReviewService,
    published_bundle_access,
)
from src.cloud_generation_service.main import app
from src.shared.models import FeedbackReformulationRequest, FeedbackReformulationResponse, InferenceTier

SCHEMAS = Path(__file__).resolve().parents[2] / "src" / "shared" / "schemas"
TEACHER = {"X-User-Id": "doc_1"}

TEMPLATE = (
    "Revisemos algo: escribiste juntas las cifras 7 y 8. Recuerda que una fracción es una división. "
    "¿Qué cambia si revisas qué operación indica la raya de la fracción?"
)
RULE = "una fracción es una división"
# 27 palabras; conserva «fracción» y «división» (R-GD02) y solo usa cifras de la plantilla (R-GD02b).
GOOD = (
    "Mira de nuevo tu respuesta: juntaste las cifras 7 y 8. Una fracción es una división, así que piensa qué "
    "operación indica la raya antes de elegir otra opción."
)


def _request(**overrides) -> FeedbackReformulationRequest:
    data = {
        "class_code": "K7M2QX",
        "template_id": "tpl_1",
        "teacher_message": TEMPLATE,
        "rule": RULE,
        "correct_answer": "0.875",
        "is_correct": False,
        "attempt_number": 1,
        "target_tone": "ENCOURAGING",
    }
    data.update(overrides)
    return FeedbackReformulationRequest(**data)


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
        return payload, {"provider": "fake", "model": "fake-1", "prompt_tokens": 90, "completion_tokens": 35,
                         "generation_time_ms": 5, "estimated_cost_usd": 0.00005}


def _service(back=None, cloud=None) -> FeedbackReformulationService:
    back = back or FakeClient(configured=False)
    cloud = cloud or FakeClient(configured=False)
    return FeedbackReformulationService(back_client_factory=lambda: back, cloud_client_factory=lambda: cloud)


# ------------------------------------------------------------------ contrato
def _schema(name):
    return json.loads((SCHEMAS / name).read_text(encoding="utf-8"))


def test_request_passes_pydantic_and_json_schema():
    jsonschema.validate(_request().model_dump(mode="json"), _schema("feedback_reformulation_request.json"))
    minimal = FeedbackReformulationRequest(class_code="K7M2QX", teacher_message=TEMPLATE, is_correct=True, attempt_number=1)
    jsonschema.validate(minimal.model_dump(mode="json"), _schema("feedback_reformulation_request.json"))


@pytest.mark.parametrize(
    "change",
    [
        {"client_id": "abc"},           # no se aceptan identificadores del teléfono (RNF-14)
        {"nickname": "Ana"},
        {"student_work": "1) 7/8 = 0.78"},  # el desarrollo es de la corrección (ADR-020), no de la reformulación
        {"attempt_number": 0},
        {"teacher_message": ""},
        {"teacher_message": "x" * 1001},
        {"rule": "x" * 501},
        {"target_tone": "SARCASTIC"},
    ],
)
def test_request_rejects_identifiers_and_out_of_range_values(change):
    payload = {**_request().model_dump(mode="json"), **change}
    with pytest.raises(ValidationError):
        FeedbackReformulationRequest(**payload)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(payload, _schema("feedback_reformulation_request.json"))


def test_schema_and_model_declare_the_same_fields():
    schema = _schema("feedback_reformulation_request.json")
    assert set(schema["properties"]) == set(FeedbackReformulationRequest.model_fields)
    required = {name for name, f in FeedbackReformulationRequest.model_fields.items() if f.is_required()}
    assert set(schema["required"]) == required
    response_schema = _schema("feedback_reformulation_response.json")
    assert set(response_schema["properties"]) == set(FeedbackReformulationResponse.model_fields)


def test_response_passes_pydantic_and_json_schema():
    response = _service(cloud=FakeClient([GOOD])).reformulate(_request())
    jsonschema.validate(response.model_dump(mode="json"), _schema("feedback_reformulation_response.json"))


# ------------------------------------------------------------------ prompt (RN-D3)
def test_prompt_is_the_local_instruction_with_json_output():
    system, user = build_reformulation_messages(_request())
    assert system["content"] == (
        "Eres docente de matemáticas de colegio. Responde siempre en español.\n"
        "Recibes un mensaje de retroalimentación que el docente ya aprobó y el tono pedido.\n"
        "Reescribe el mensaje para el estudiante, tratándolo de tú, en 15 a 35 palabras y con el tono pedido. "
        "Conserva la regla del mensaje con sus mismas palabras clave. No agregues números, cálculos, pasos ni la "
        "respuesta del ejercicio.\n"
        'Devuelve solo un objeto JSON: {"mensaje": "..."}'
    )
    # El turno es el de la app (PromptBank.turnoReformulacion): mensaje, tono e intento.
    assert user["content"].splitlines() == [
        f"Mensaje del docente: {TEMPLATE}",
        "Tono: cálido, que anime a revisar el error e intentarlo de nuevo",
        "Intento: 1",
    ]


APP_PROMPT_BANK = (
    Path(__file__).resolve().parents[3]
    / "edge_feedback_prototype/android/app/src/main/java/ec/edu/ucuenca/tesis/edge/data/TestBanks.kt"
)


@pytest.mark.skipif(not APP_PROMPT_BANK.exists(), reason="sin el código de la app")
def test_prompt_is_the_apps_local_instruction_except_the_output_line():
    """Si cambia `INSTRUCCION_REFORMULACION` de la app, el prompt del servidor debe cambiar con ella (RN-D3)."""
    import re

    source = APP_PROMPT_BANK.read_text(encoding="utf-8")
    block = source.split("const val INSTRUCCION_REFORMULACION =", 1)[1].split("\n\n", 1)[0]
    literals = re.findall(r'"((?:[^"\\]|\\.)*)"', block)
    local = "".join(literals).replace("\\n", "\n").replace('\\"', '"')
    system, _ = build_reformulation_messages(_request())
    assert local.endswith(" Escribe solo el mensaje.")
    assert system["content"] == local.removesuffix(" Escribe solo el mensaje.") + (
        '\nDevuelve solo un objeto JSON: {"mensaje": "..."}'
    )


def test_prompt_carries_no_identifiers_nor_the_answer():
    system, user = build_reformulation_messages(_request())
    text = system["content"] + user["content"]
    assert "K7M2QX" not in text and "0.875" not in text and "tpl_1" not in text


def test_prompt_tone_follows_the_app():
    _, correct = build_reformulation_messages(_request(is_correct=True))
    assert "Tono: cálido y motivador, que reconozca el esfuerzo" in correct["content"]
    _, direct = build_reformulation_messages(_request(target_tone="DIRECT_GUIDANCE", attempt_number=3))
    assert "Tono: claro y directo, con un paso concreto a seguir" in direct["content"]


# ------------------------------------------------------------------ guardrails (los de ReformulationGuardrails.kt)
def _check(text, **kw):
    args = {"rule": RULE, "interpolated_template": TEMPLATE, "forbidden_answer": "0.875", "incorrect_attempt": True}
    args.update(kw)
    return guard.validate(text, **args)


def test_guardrails_accept_a_faithful_reformulation():
    assert _check(GOOD).passed
    assert _check("«" + GOOD + "»").passed
    assert guard.clean("  «Hola   mundo.»  ") == "Hola mundo."


@pytest.mark.parametrize(
    "text, rule",
    [
        ("Una fracción es una división.", "R-GD01"),
        (" ".join(["palabra"] * 40) + " fracción.", "R-GD01"),
        (GOOD.replace("Mira", "**Mira**"), "R-GD03"),
        (GOOD.replace("Mira", "Como modelo de lenguaje, mira"), "R-GD03"),
        (GOOD.replace("raya", "raya <b>"), "R-GD03"),
        ("¡Muy bien! " + GOOD, "R-GD03"),
        (GOOD[:-1] + " y", "R-GD04"),
        (GOOD.replace("Una fracción es una división", "Una raya indica una operación"), "R-GD02"),
        (GOOD.replace("las cifras 7 y 8", "las cifras 7 y 9"), "R-GD02b"),
        (GOOD.replace("antes de elegir otra opción", "y verás que da 0.875"), "R-GD02b"),
    ],
)
def test_guardrails_reject(text, rule):
    check = _check(text)
    assert not check.passed and check.rule == rule


def test_answer_rule_applies_only_when_the_template_does_not_carry_it():
    reveals = GOOD.replace("antes de elegir otra opción", "y llegarás a 0.875")
    template_with_answer = TEMPLATE + " Recuerda que 7/8 es 0.875."
    assert _check(reveals, interpolated_template=template_with_answer).passed
    no_numbers = guard.validate(
        "Piensa otra vez: una fracción es una división, así que la respuesta cero coma ocho no sale de juntar las "
        "cifras que viste.",
        rule=RULE, interpolated_template="Recuerda que una fracción es una división.",
        forbidden_answer="cero coma ocho", incorrect_attempt=True,
    )
    assert not no_numbers.passed and no_numbers.rule == "R-GD05"


def test_praise_is_allowed_when_the_answer_is_correct():
    assert _check("¡Muy bien! " + GOOD, forbidden_answer=None, incorrect_attempt=False).passed


def test_rule_stems_are_the_first_three_long_words():
    assert guard.rule_stems("Para sumar fracciones con distinto denominador, busca el común denominador") == [
        "sumar", "fracciones", "distinto",
    ]
    assert guard.rule_stems("") == []


# ------------------------------------------------------------------ servicio (BACK -> NUBE)
def test_back_resolves_and_cloud_is_never_called():
    back, cloud = FakeClient([GOOD]), FakeClient([GOOD])
    response = _service(back, cloud).reformulate(_request())
    assert response.tier == InferenceTier.BACK and response.source == "BACK_SERVER"
    assert response.prompt_id == "cloud.feedback_reformulation"
    assert response.prompt_version == "feedback-reformulation-v1"
    assert response.usage.model == "fake-1" and response.usage.completion_tokens == 35
    assert cloud.calls == []


def test_back_text_rejected_by_guardrails_escalates_to_cloud_with_reason_in_trace():
    back = FakeClient([GOOD.replace("las cifras 7 y 8", "las cifras 7 y 9")])
    cloud = FakeClient([GOOD])
    response = _service(back, cloud).reformulate(_request())
    assert response.tier == InferenceTier.CLOUD and response.source == "CLOUD_FALLBACK"
    assert response.text == GOOD
    back_entry = response.tier_trace[0]
    assert back_entry.tier == InferenceTier.BACK and back_entry.outcome == "FAILED"
    assert back_entry.detail.startswith("R-GD02b")


def test_unconfigured_back_is_skipped_and_cloud_resolves():
    response = _service(cloud=FakeClient([GOOD])).reformulate(_request())
    assert [(e.tier, e.outcome) for e in response.tier_trace] == [
        (InferenceTier.BACK, "SKIPPED_UNAVAILABLE"),
        (InferenceTier.CLOUD, "SUCCEEDED"),
    ]


def test_correct_attempt_does_not_check_the_answer():
    with_answer = GOOD.replace("antes de elegir otra opción", "como hiciste")
    response = _service(cloud=FakeClient([with_answer])).reformulate(_request(is_correct=True))
    assert response.text == with_answer


def test_missing_message_field_or_provider_error_fails_every_tier():
    back = FakeClient([{"texto": GOOD}])
    cloud = FakeClient(error=TimeoutError("sin respuesta"))
    with pytest.raises(ReformulationUnavailableError) as exc:
        _service(back, cloud).reformulate(_request())
    trace = {e.tier: e for e in exc.value.trace}
    assert trace[InferenceTier.BACK].detail == "Respuesta sin el campo «mensaje»"
    assert trace[InferenceTier.CLOUD].detail == "TimeoutError"


def test_clients_get_the_reformulation_timeout_and_temperature(monkeypatch):
    captured = {}

    def fake_build(descriptor, **kwargs):
        captured.update(kwargs)
        return FakeClient([GOOD])

    monkeypatch.setattr("src.cloud_generation_service.feedback.reformulation_service.build_text_client", fake_build)
    service = FeedbackReformulationService(back_client_factory=lambda: FakeClient(configured=False), timeout_seconds=3.5)
    service.reformulate(_request())
    assert captured["timeout_seconds"] == 3.5 and captured["temperature"] == 0.2


def test_default_timeout_is_a_safety_bound_that_does_not_cut_at_8_seconds():
    # RN-D10: la llamada no se corta a los 8 s; la cota solo protege de una conexión colgada y BACK + NUBE caben en
    # la espera de 70 s de la app (ServerEscalation.CALL_CEILING_MS).
    from src.cloud_generation_service.config import settings

    assert 8 < settings.reformulation_timeout_seconds and 2 * settings.reformulation_timeout_seconds < 70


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
        app.dependency_overrides[get_feedback_reformulation_service] = lambda: state["service"]
        try:
            client = TestClient(app)
            code = client.post("/api/v1/courses", json={"name": "9no A"}, headers=TEACHER).json()["class_code"]
            yield client, code, state
        finally:
            app.dependency_overrides.clear()


def _body(code, **overrides):
    return {**_request().model_dump(mode="json"), "class_code": code, **overrides}


def test_route_returns_the_validated_reformulation(env):
    client, code, _ = env
    r = client.post("/api/v1/feedback/reformulation", json=_body(code.lower()))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["text"] == GOOD and body["tier"] == "CLOUD" and body["source"] == "CLOUD_FALLBACK"
    jsonschema.validate(body, _schema("feedback_reformulation_response.json"))


@pytest.mark.parametrize("code", ["ZZZZZZ", "abc"])
def test_route_rejects_unknown_or_malformed_class_code_without_calling_a_model(env, code):
    client, _, state = env
    cloud = FakeClient([GOOD])
    state["service"] = _service(cloud=cloud)
    r = client.post("/api/v1/feedback/reformulation", json=_body(code))
    assert r.status_code == 403
    assert "código de clase" in r.json()["detail"]
    assert cloud.calls == []


def test_route_rejects_extra_identifiers(env):
    client, code, _ = env
    r = client.post("/api/v1/feedback/reformulation", json=_body(code, client_id="phone-1"))
    assert r.status_code == 422


def test_route_returns_503_with_trace_when_no_tier_gives_a_valid_text(env):
    client, code, state = env
    state["service"] = _service(back=FakeClient(["Muy corta."]), cloud=FakeClient(configured=False))
    r = client.post("/api/v1/feedback/reformulation", json=_body(code))
    assert r.status_code == 503
    detail = r.json()["detail"]
    assert "plantilla del docente" in detail["message"]
    assert [e["outcome"] for e in detail["tier_trace"]] == ["FAILED", "SKIPPED_UNAVAILABLE"]
    assert detail["tier_trace"][0]["detail"].startswith("R-GD01")
