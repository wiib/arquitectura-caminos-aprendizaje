"""
Pruebas unitarias para el validador sintáctico y el bucle de regeneración correctivo.
"""

import pytest
from unittest.mock import MagicMock
from src.cloud_generation_service.validation.schema_validator import (
    SyntacticValidator,
    RegenerationLoopController,
    ArtifactRegenerationExhaustedError
)


def test_regeneration_loop_succeeds_on_first_attempt(sample_math_bundle):
    validator = SyntacticValidator()
    controller = RegenerationLoopController(validator=validator)
    
    mock_llm = MagicMock()
    mock_llm.invoke_structured_generation.return_value = (
        sample_math_bundle.model_dump(),
        {"total_tokens": 500, "generation_time_ms": 1200, "model": "mock-deepseek"}
    )
    
    bundle, metrics = controller.generate_with_retry_loop(
        llm_client=mock_llm,
        initial_messages=[{"role": "user", "content": "Genera matematicas"}]
    )
    
    assert bundle.bundle_id == sample_math_bundle.bundle_id
    assert metrics["regeneration_attempts"] == 1
    assert metrics["validation_passed"] is True
    assert mock_llm.invoke_structured_generation.call_count == 1


def test_regeneration_loop_retries_and_recovers_after_initial_syntax_error(sample_math_bundle):
    validator = SyntacticValidator()
    controller = RegenerationLoopController(validator=validator)
    
    invalid_payload = {"invalid_key": "bad"}
    valid_payload = sample_math_bundle.model_dump()
    
    mock_llm = MagicMock()
    # Falla en intento 1, tiene éxito en intento 2
    mock_llm.invoke_structured_generation.side_effect = [
        (invalid_payload, {"total_tokens": 100, "generation_time_ms": 800, "model": "mock"}),
        (valid_payload, {"total_tokens": 500, "generation_time_ms": 1200, "model": "mock"})
    ]
    
    bundle, metrics = controller.generate_with_retry_loop(
        llm_client=mock_llm,
        initial_messages=[{"role": "user", "content": "Genera curso"}],
        max_retries=3
    )
    
    assert metrics["regeneration_attempts"] == 2
    assert metrics["validation_passed"] is True
    assert mock_llm.invoke_structured_generation.call_count == 2


def test_regeneration_loop_raises_exception_when_max_retries_exhausted():
    validator = SyntacticValidator()
    controller = RegenerationLoopController(validator=validator)
    
    mock_llm = MagicMock()
    mock_llm.invoke_structured_generation.return_value = (
        {"unfixable_junk": True},
        {"total_tokens": 50, "generation_time_ms": 300, "model": "mock"}
    )
    
    with pytest.raises(ArtifactRegenerationExhaustedError):
        controller.generate_with_retry_loop(
            llm_client=mock_llm,
            initial_messages=[{"role": "user", "content": "Genera"}],
            max_retries=2
        )
    
    assert mock_llm.invoke_structured_generation.call_count == 2
