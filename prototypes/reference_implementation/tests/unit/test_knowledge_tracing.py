"""
Pruebas unitarias para el algoritmo de Knowledge Tracing y actualización de dominio conceptual.
"""

import pytest
from src.adaptation_engine.core.knowledge_tracing import KnowledgeTracingService


def test_knowledge_tracing_increase_without_hints():
    # Inicial en 0.0, acierto (score=1.0) sin pistas
    new_m = KnowledgeTracingService.calculate_new_mastery(
        current_mastery=0.0,
        score=1.0,
        hints_used=0
    )
    # M_c = 0.0 + 0.35 * (1.0 - 0.0) = 0.35
    assert new_m == 0.35


def test_knowledge_tracing_penalty_with_hints():
    # Inicial en 0.0, acierto pero con pistas usadas
    new_m = KnowledgeTracingService.calculate_new_mastery(
        current_mastery=0.0,
        score=1.0,
        hints_used=2
    )
    # alpha_efectivo = 0.35 * 0.75 = 0.2625
    # M_c = 0.0 + 0.2625 * 1.0 = 0.2625
    assert new_m == 0.2625
    assert new_m < 0.35


def test_knowledge_tracing_decay_on_error():
    # Inicial en 0.60, fallo (score=0.0)
    new_m = KnowledgeTracingService.calculate_new_mastery(
        current_mastery=0.60,
        score=0.0,
        hints_used=0
    )
    # M_c = 0.60 + 0.35 * (0.0 - 0.60) = 0.60 - 0.21 = 0.39
    assert new_m == 0.39


def test_knowledge_tracing_clamping_bounds():
    # Verificación de cotas [0.0, 1.0]
    m_high = KnowledgeTracingService.calculate_new_mastery(0.95, 1.0)
    assert m_high <= 1.0
    
    m_low = KnowledgeTracingService.calculate_new_mastery(0.05, 0.0)
    assert m_low >= 0.0
