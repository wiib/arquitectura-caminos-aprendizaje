"""
Pruebas unitarias para el perfilador de hardware, guardrails deterministas y árbitro de degradación.
"""

import pytest
from src.adaptation_engine.degradation.hardware_profiler import HardwareProfiler, HardwareSpecs
from src.adaptation_engine.degradation.deterministic_guardrails import DeterministicGuardrailFilter
from src.adaptation_engine.degradation.degradation_arbiter import DegradationArbiter


def test_hardware_profiler_rejects_2gb_devices():
    # Dispositivo de gama baja con 2GB de RAM (2048 MB)
    low_specs = HardwareSpecs(
        total_ram_mb=2048,
        available_ram_mb=900,
        is_arm64=True,
        free_storage_mb=4000
    )
    profiler = HardwareProfiler(override_specs=low_specs)
    
    assert profiler.is_slm_eligible() is False


def test_hardware_profiler_accepts_4gb_devices():
    # Dispositivo de gama media con 4GB de RAM (4096 MB)
    mid_specs = HardwareSpecs(
        total_ram_mb=4096,
        available_ram_mb=2200,
        is_arm64=True,
        free_storage_mb=8000
    )
    profiler = HardwareProfiler(override_specs=mid_specs)
    
    assert profiler.is_slm_eligible() is True


def test_guardrails_reject_too_short_text():
    is_valid, reason = DeterministicGuardrailFilter.validate_reformulation(
        generated_text="Muy mal hecho.",
        template_variables={"rule": "despejar la incógnita"}
    )
    assert is_valid is False
    assert "corta" in reason


def test_guardrails_reject_missing_canonical_rule():
    # Texto sin términos de la regla científica
    is_valid, reason = DeterministicGuardrailFilter.validate_reformulation(
        generated_text="Hola amigo, sigue esforzándote mucho cada día para que logres aprender matemáticas rápidamente en la escuela.",
        template_variables={"rule": "propiedad multiplicativa de la igualdad en fracciones"}
    )
    assert is_valid is False
    assert "conceptuales" in reason


def test_guardrails_approve_valid_reformulation():
    valid_text = (
        "¡Buen intento! Recuerda que en una igualdad matemática aplicamos la propiedad aditiva "
        "restando la misma cantidad a ambos lados para despejar la incógnita. "
        "¿Qué resultado obtienes al restar 4 de 14?"
    )
    is_valid, reason = DeterministicGuardrailFilter.validate_reformulation(
        generated_text=valid_text,
        template_variables={"rule": "propiedad aditiva de la igualdad", "student_error": "sumaste 4"}
    )
    assert is_valid is True


def test_degradation_arbiter_routes_2gb_to_static_template_instantly():
    low_specs = HardwareSpecs(
        total_ram_mb=2048,
        available_ram_mb=800,
        is_arm64=True,
        free_storage_mb=2000
    )
    profiler = HardwareProfiler(override_specs=low_specs)
    arbiter = DegradationArbiter(profiler=profiler, is_online=False)

    template = "Atención: {student_error}. Recuerda que {rule}. Revisa {guiding_question}."
    variables = {
        "student_error": "confundiste el signo",
        "rule": "al pasar un término cambia de signo",
        "guiding_question": "la suma final"
    }

    result = arbiter.resolve_feedback(template, variables)

    assert result.source == "STATIC_TEMPLATE_OFFLINE"
    assert "confundiste el signo" in result.text
    assert result.latency_ms <= 10
