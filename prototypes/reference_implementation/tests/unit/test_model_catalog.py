"""
Pruebas del catálogo de modelos cloud (ADR-010): resolución por ID, lista blanca, exclusión del
nivel BACK como modelo cloud y registro condicional de proveedores según su configuración.
"""

import pytest

from src.cloud_generation_service.config import SELECTED_CLOUD_MODEL, Settings, default_cloud_model
from src.cloud_generation_service.llm.model_catalog import (
    ModelCatalog,
    ProviderKind,
    UnknownModelError,
)


def _settings(**overrides) -> Settings:
    """Configuración de prueba con DeepSeek como línea base; los grupos opcionales se omiten."""
    values = {
        "deepseek_api_key": "",
        "deepseek_base_url": "https://api.deepseek.com",
        "deepseek_model": "deepseek-chat",
        "cloud_llm_model": "deepseek:deepseek-chat",
        "openai_api_key": "",
        "openai_model": "",
        "openai_input_cost_per_million_usd": None,
        "openai_output_cost_per_million_usd": None,
        "gemini_api_key": "",
        "gemini_model": "",
        "gemini_input_cost_per_million_usd": None,
        "gemini_output_cost_per_million_usd": None,
        "back_llm_base_url": "",
        "back_llm_model": "",
    }
    values.update(overrides)
    return Settings(**values)


def test_default_resolves_to_deepseek_even_without_api_key():
    catalog = ModelCatalog.from_settings(_settings())

    descriptor = catalog.resolve(None)

    assert catalog.default_id == "deepseek:deepseek-chat"
    assert descriptor.model_id == "deepseek:deepseek-chat"
    assert descriptor.provider is ProviderKind.DEEPSEEK
    assert descriptor.display_name == "DeepSeek"
    # Tarifa de punta de `deepseek-flash` al 2026-10-27, con caché y franja horaria (R7).
    assert descriptor.input_cost_per_million_usd == 0.30
    assert descriptor.cached_input_cost_per_million_usd == 0.006
    assert descriptor.output_cost_per_million_usd == 1.20
    assert descriptor.off_peak.peak_windows_utc == ((1, 4), (6, 10))
    assert descriptor.off_peak.off_peak_multiplier == 0.5
    assert descriptor.supports_reasoning_tokens is True
    assert descriptor.supports_cache_metrics is True
    assert descriptor.supports_image_generation is False


def test_openai_gemini_and_back_descriptors_resolve_when_configured():
    catalog = ModelCatalog.from_settings(
        _settings(
            openai_api_key="clave-openai",
            openai_model="gpt-4o-mini",
            openai_input_cost_per_million_usd=0.15,
            openai_output_cost_per_million_usd=0.6,
            gemini_api_key="clave-gemini",
            gemini_model="gemini-2.0-flash",
            gemini_input_cost_per_million_usd=0.1,
            gemini_output_cost_per_million_usd=0.4,
            back_llm_base_url="http://localhost:11434/v1",
            back_llm_model="qwen2.5:7b",
            back_llm_api_key="not-needed",
        )
    )

    openai_descriptor = catalog.resolve("openai:gpt-4o-mini")
    gemini_descriptor = catalog.resolve("gemini:gemini-2.0-flash")
    back_descriptor = catalog.resolve("back:qwen2.5:7b")

    assert openai_descriptor.provider is ProviderKind.OPENAI
    assert openai_descriptor.input_cost_per_million_usd == 0.15
    assert openai_descriptor.supports_reasoning_tokens is False
    assert gemini_descriptor.provider is ProviderKind.GEMINI
    assert gemini_descriptor.base_url == "https://generativelanguage.googleapis.com/v1beta"
    assert gemini_descriptor.supports_reasoning_tokens is True
    assert back_descriptor.provider is ProviderKind.BACK
    assert back_descriptor.input_cost_per_million_usd == 0.0
    assert back_descriptor.supports_cache_metrics is False
    assert catalog.back_descriptor() == back_descriptor


def test_openai_and_gemini_are_omitted_when_pricing_is_incomplete(caplog):
    catalog = ModelCatalog.from_settings(
        _settings(
            openai_api_key="clave-openai",
            openai_model="gpt-4o-mini",
            openai_input_cost_per_million_usd=0.15,
            gemini_api_key="clave-gemini",
            gemini_model="gemini-2.0-flash",
        )
    )

    ids = {descriptor.model_id for descriptor in catalog.list()}
    assert ids == {"deepseek:deepseek-chat"}
    assert "OpenAI incompleta" in caplog.text
    assert "Gemini incompleta" in caplog.text
    with pytest.raises(UnknownModelError):
        catalog.resolve("openai:gpt-4o-mini")
    with pytest.raises(UnknownModelError):
        catalog.resolve("gemini:gemini-2.0-flash")


def test_unknown_model_id_is_rejected_with_explicit_message():
    catalog = ModelCatalog.from_settings(_settings())

    with pytest.raises(UnknownModelError) as error:
        catalog.resolve("openai:gpt-4o")

    assert str(error.value) == "Modelo no registrado en el catálogo: openai:gpt-4o."


def test_back_tier_cannot_be_selected_as_cloud_model():
    catalog = ModelCatalog.from_settings(
        _settings(back_llm_base_url="http://localhost:11434/v1", back_llm_model="qwen2.5:7b")
    )

    with pytest.raises(UnknownModelError) as error:
        catalog.resolve_cloud("back:qwen2.5:7b")

    assert str(error.value) == "El nivel BACK no se selecciona como modelo cloud."


def test_construction_rejects_an_unregistered_default_id():
    with pytest.raises(UnknownModelError) as error:
        ModelCatalog.from_settings(_settings(cloud_llm_model="openai:gpt-4o"))

    assert str(error.value) == "Modelo no registrado en el catálogo: openai:gpt-4o."


def test_cloud_llm_model_selects_the_default_descriptor():
    catalog = ModelCatalog.from_settings(
        _settings(
            cloud_llm_model="gemini:gemini-2.0-flash",
            gemini_api_key="clave-gemini",
            gemini_model="gemini-2.0-flash",
            gemini_input_cost_per_million_usd=0.1,
            gemini_output_cost_per_million_usd=0.4,
        )
    )

    assert catalog.resolve(None).model_id == "gemini:gemini-2.0-flash"


# ---------------------------------------------------------------------------
# Modelo por defecto (ADR-016)
# ---------------------------------------------------------------------------

LUNA_ENV = {
    "OPENAI_API_KEY": "clave-de-prueba",
    "OPENAI_MODEL": "gpt-6-luna",
    "OPENAI_INPUT_COST_PER_MILLION_USD": "0.10",
    "OPENAI_OUTPUT_COST_PER_MILLION_USD": "0.50",
}


def test_explicit_cloud_llm_model_wins_over_the_selection():
    env = {**LUNA_ENV, "CLOUD_LLM_MODEL": "deepseek:deepseek-flash"}

    assert default_cloud_model(env) == "deepseek:deepseek-flash"


def test_selected_model_is_the_default_when_openai_registers_it():
    assert default_cloud_model(LUNA_ENV) == SELECTED_CLOUD_MODEL == "openai:gpt-6-luna"
    catalog = ModelCatalog.from_settings(_settings(
        openai_api_key="clave-de-prueba", openai_model="gpt-6-luna",
        openai_input_cost_per_million_usd=0.10, openai_output_cost_per_million_usd=0.50,
        cloud_llm_model=default_cloud_model(LUNA_ENV),
    ))

    assert catalog.resolve(None).provider is ProviderKind.OPENAI
    assert catalog.resolve(None).model == "gpt-6-luna"


def test_empty_cloud_llm_model_counts_as_unset():
    """`.env.example` describe el valor vacío como «valor por defecto del servicio»."""
    assert default_cloud_model({**LUNA_ENV, "CLOUD_LLM_MODEL": "  "}) == "openai:gpt-6-luna"


@pytest.mark.parametrize(
    "env, missing",
    [
        ({"DEEPSEEK_MODEL": "deepseek-flash"}, "faltan OPENAI_API_KEY"),
        ({**LUNA_ENV, "OPENAI_API_KEY": "", "DEEPSEEK_MODEL": "deepseek-flash"}, "faltan OPENAI_API_KEY"),
        ({**LUNA_ENV, "OPENAI_MODEL": "gpt-4o", "DEEPSEEK_MODEL": "deepseek-flash"}, "OPENAI_MODEL=gpt-4o"),
    ],
)
def test_falls_back_to_deepseek_with_a_warning_when_the_selection_is_not_registered(env, missing, caplog):
    with caplog.at_level("WARNING"):
        assert default_cloud_model(env) == "deepseek:deepseek-flash"

    assert missing in caplog.text and "openai:gpt-6-luna" in caplog.text


def test_fallback_keeps_the_historical_deepseek_default():
    assert default_cloud_model({}) == "deepseek:deepseek-chat"


def test_an_explicit_unregistered_model_still_fails_loudly():
    with pytest.raises(UnknownModelError):
        ModelCatalog.from_settings(_settings(cloud_llm_model=default_cloud_model({"CLOUD_LLM_MODEL": "openai:gpt-6-luna"})))
