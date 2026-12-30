"""Comprobaciones exploratorias con datos inventados. Ejecutar con pytest desde la raíz."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from unittest.mock import patch

ROOT = Path.cwd()
backend = ROOT / "prototypes/reference_implementation"
sys.path[:0] = [str(backend), str(backend/"tests"), str(backend/"tests/unit")]
from conftest import sample_math_bundle
import test_courses as courses
import test_feedback_reformulation as reform
import test_feedback_correction as correction
from src.cloud_generation_service.api import curriculum_routes
from src.shared.models.profile_models import TaskAttempt

course_env = courses.env
reform_env = reform.env
correction_env = correction.env

def test_android_sources():
    """Inspección estática de recursos fuente, sin ejecutar Android."""
    src = ROOT / "prototypes/edge_feedback_prototype/android/app/src"
    app = ET.parse(src/"main/AndroidManifest.xml").find("application")
    ns = "{http://schemas.android.com/apk/res/android}"
    assert app.get(ns+"allowBackup") == "false"
    assert app.get(ns+"networkSecurityConfig") == "@xml/network_security_config"
    for variant, value in [("main", "false"), ("debug", "true")]:
        xml = ET.parse(src/variant/"res/xml/network_security_config.xml")
        assert xml.find("base-config").get("cleartextTrafficPermitted") == value
        assert not xml.findall("domain-config")

def test_course_scope(course_env, sample_math_bundle):
    """Dos clientes sintéticos y dos cursos. Solo se consultan paquetes publicados."""
    service, _, client = course_env
    codes, ids = [], []
    for i in range(2):
        course = courses._create(client, name=f"Curso {i}")
        bundle = courses._publish(service, sample_math_bundle.model_copy(update={"bundle_id": f"b_curso_{i}"}))
        key = bundle.bundle.bundle_id
        client.put(f"/api/v1/courses/{course['course_id']}/bundles/{key}", headers=courses.TEACHER).raise_for_status()
        codes.append(course["class_code"])
        ids.append(key)
    for client_id in ("terminal_a", "terminal_b"):
        for code, expected in [(codes[0],ids[:1]), (codes[1],ids[1:]), (None,ids)]:
            payload = dict(client_id=client_id, installed_bundles=[], class_code=code)
            with patch.object(curriculum_routes.logger, "info") as log:
                response = client.post("/api/v1/sync/downstream", json=payload).raise_for_status()
                assert client_id in str(log.call_args)
            assert {b["bundle_id"] for b in response.json()["pending_bundles"]} == set(expected)

def test_telemetry_log(course_env):
    _, _, client = course_env
    attempt = TaskAttempt(session_id="sesion", student_uuid="perfil", node_id="nodo", artifact_id="artefacto",
                          concept_key="concepto", raw_score=0, diagnosed_misconception="marca_error")
    with patch.object(curriculum_routes.logger, "info") as log:
        result = client.post("/api/v1/sync/upstream", json=dict(client_id="terminal_a",
                             task_attempts=[attempt.model_dump(mode="json")])).raise_for_status()
        assert result.json()["processed_attempt_ids"] == [attempt.attempt_id]
        assert "terminal_a" in str(log.call_args) and "marca_error" not in str(log.call_args)

def check_messages(env, module, route, field):
    client, code, state = env
    fake = module.FakeClient([module.GOOD])
    state["service"] = module._service(cloud=fake)
    marker = "MARCA_SINTETICA"
    body = module._body(code, **{field: marker})
    for key in ("client_id","nickname"):
        assert client.post(route, json={**body,key:"dato_prueba"}).status_code == 422
    assert not fake.calls
    client.post(route,json=body)
    assert len(fake.calls) == 1
    text = str(fake.calls[0])
    assert marker in text and code not in text
    assert "client_id" not in text and "nickname" not in text

def test_reformulation(reform_env):
    check_messages(reform_env, reform, "/api/v1/feedback/reformulation", "teacher_message")

def test_correction(correction_env):
    check_messages(correction_env, correction, "/api/v1/feedback/correction", "student_work")
