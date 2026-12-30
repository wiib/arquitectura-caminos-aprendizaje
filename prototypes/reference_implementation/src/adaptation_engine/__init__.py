"""
Motor de adaptación de caminos de aprendizaje STEM para el cliente móvil.
"""

from .coordinator import AdaptationCoordinator, AdaptationResult
from .core.evaluator import AssessmentEvaluator, EvaluationScore
from .core.knowledge_tracing import KnowledgeTracingService
from .core.graph_traversal import GraphTraversalService, TransitionType, TraversalDecision
from .core.remediation_stack import RemediationManager
from .storage.sqlite_repository import SQLiteAdaptationRepository
from .degradation.degradation_arbiter import DegradationArbiter, FeedbackResult
from .degradation.hardware_profiler import HardwareProfiler, HardwareSpecs
from .degradation.deterministic_guardrails import DeterministicGuardrailFilter
from .feedback import FeedbackContext, FeedbackDecision, FeedbackDecisionModel, FeedbackMode, FeedbackService
from .sync import SyncEngine, SyncReport, SyncTransport

__all__ = [
    "AdaptationCoordinator",
    "AdaptationResult",
    "AssessmentEvaluator",
    "EvaluationScore",
    "KnowledgeTracingService",
    "GraphTraversalService",
    "TransitionType",
    "TraversalDecision",
    "RemediationManager",
    "SQLiteAdaptationRepository",
    "DegradationArbiter",
    "FeedbackResult",
    "HardwareProfiler",
    "HardwareSpecs",
    "DeterministicGuardrailFilter",
    "FeedbackContext",
    "FeedbackDecision",
    "FeedbackDecisionModel",
    "FeedbackMode",
    "FeedbackService",
    "SyncEngine",
    "SyncReport",
    "SyncTransport",
]
