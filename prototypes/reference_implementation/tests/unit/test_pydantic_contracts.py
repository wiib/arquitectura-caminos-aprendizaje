"""
Pruebas unitarias para la validación de contratos Pydantic v2 y JSON Schema.
"""

import pytest
import json
from src.shared.models import (
    LearningPathBundle,
    CurriculumMetadata,
    SubjectArea,
    TargetGradeLevel,
    BloomLevel,
    LearningNode,
    NodeType,
    EducationalArtifact,
    ArtifactType,
    ArtifactPayload,
)
from src.cloud_generation_service.validation.schema_validator import SyntacticValidator


def test_valid_bundle_passes_pydantic_and_jsonschema(sample_math_bundle):
    validator = SyntacticValidator()
    bundle_dict = sample_math_bundle.model_dump()
    
    is_valid, bundle_obj, errors = validator.validate_payload(bundle_dict)
    
    assert is_valid is True
    assert errors == []
    assert bundle_obj is not None
    assert bundle_obj.curriculum_metadata.subject == SubjectArea.MATHEMATICS
    assert len(bundle_obj.nodes) == 4


def test_invalid_bundle_missing_required_fields_fails():
    validator = SyntacticValidator()
    # Payload incompleto (le falta curriculum_metadata y nodes)
    invalid_payload = {
        "bundle_id": "12345",
        "version": 1
    }
    
    is_valid, bundle_obj, errors = validator.validate_payload(invalid_payload)
    
    assert is_valid is False
    assert bundle_obj is None
    assert len(errors) > 0
    assert any("curriculum_metadata" in e for e in errors)


def test_invalid_bloom_level_fails_validation(sample_math_bundle):
    validator = SyntacticValidator()
    bundle_dict = sample_math_bundle.model_dump()
    # Inyectar nivel no existente
    bundle_dict["nodes"][0]["bloom_level"] = "SUPER_GENIUS"
    
    is_valid, bundle_obj, errors = validator.validate_payload(bundle_dict)
    
    assert is_valid is False
    assert any("bloom_level" in e for e in errors)
