"""
Pruebas de `/health`: estado del servicio y modelo cloud por defecto (ADR-016). Sin llamadas reales.
"""

from fastapi.testclient import TestClient

from src.cloud_generation_service.config import settings
from src.cloud_generation_service.main import app


def test_health_reports_the_service_and_the_default_cloud_model(monkeypatch):
    monkeypatch.setattr(settings, "cloud_llm_model", "openai:gpt-6-luna")

    response = TestClient(app).get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["cloud_default_model"] == "openai:gpt-6-luna"
    assert {"deepseek_configured", "deepseek_model", "back_tier_configured"} <= set(body)


def test_health_never_exposes_credentials(monkeypatch):
    monkeypatch.setattr(settings, "deepseek_api_key", "clave-secreta-de-prueba")
    monkeypatch.setattr(settings, "openai_api_key", "otra-clave-secreta")

    text = TestClient(app).get("/health").text

    assert "clave-secreta-de-prueba" not in text and "otra-clave-secreta" not in text
