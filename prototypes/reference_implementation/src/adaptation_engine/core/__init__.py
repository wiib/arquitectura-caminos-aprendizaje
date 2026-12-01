"""
Núcleo algorítmico del motor de adaptación pedagógica.
"""

from .evaluator import AssessmentEvaluator, EvaluationScore
from .knowledge_tracing import KnowledgeTracingService
from .remediation_stack import RemediationManager, RemediationFrame
from .graph_traversal import GraphTraversalService, TraversalDecision, TransitionType

__all__ = [
    "AssessmentEvaluator",
    "EvaluationScore",
    "KnowledgeTracingService",
    "RemediationManager",
    "RemediationFrame",
    "GraphTraversalService",
    "TraversalDecision",
    "TransitionType",
]
