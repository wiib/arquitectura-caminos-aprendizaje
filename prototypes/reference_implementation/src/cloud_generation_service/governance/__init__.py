"""
Gobernanza docente: revisión humana, material de referencia/manual y guías de video.
"""

from .access import AccessDeniedError, assert_owner_or_reviewer
from .material_store import (
    MaterialAccessDeniedError,
    MaterialNotFoundError,
    MaterialStore,
    MaterialTooLargeError,
)
from .media_store import MediaFileError, MediaNotFoundError, MediaStore
from .draft_repository import ReviewableDraft, DraftRepository, DraftNotFoundError, VERSION_RETENTION
from .bundle_editor import RegenerationScope, ScopeViolationError, resolve_scope, splice_units, subgraph_bundle
from .change_audit import audit_candidate, assert_locality, diff_bundles, verify_locality
from .graph import GraphCycleError, GraphError, GraphReferenceError, topological_sort
from .review_service import (
    ReviewService,
    InvalidTransitionError,
    ApprovalBlockedError,
)
from .media_service import (
    MediaConflictError,
    MediaGenerationUnavailableError,
    MediaProviderError,
    MediaService,
)
from .plan_repository import (
    PlanDraft,
    PlanDraftRepository,
    PlanNotFoundError,
    PLAN_VERSION_RETENTION,
)
from .plan_review_service import (
    InvalidPlanTransitionError,
    PlanApprovalBlockedError,
    PlanReviewService,
    PlanValidationError,
    assert_plan_access,
)
from .course_service import (
    BundleNotPublishedError,
    ClassCodeNotFoundError,
    Course,
    CourseNotFoundError,
    CourseRepository,
    CourseService,
    normalize_class_code,
    published_bundle_access,
)

__all__ = [
    "BundleNotPublishedError",
    "ClassCodeNotFoundError",
    "Course",
    "CourseNotFoundError",
    "CourseRepository",
    "CourseService",
    "normalize_class_code",
    "published_bundle_access",
    "AccessDeniedError",
    "assert_owner_or_reviewer",
    "MaterialStore",
    "MaterialTooLargeError",
    "MaterialNotFoundError",
    "MaterialAccessDeniedError",
    "MediaStore",
    "MediaFileError",
    "MediaNotFoundError",
    "MediaService",
    "MediaConflictError",
    "MediaGenerationUnavailableError",
    "MediaProviderError",
    "ReviewableDraft",
    "DraftRepository",
    "DraftNotFoundError",
    "VERSION_RETENTION",
    "RegenerationScope",
    "ScopeViolationError",
    "resolve_scope",
    "splice_units",
    "subgraph_bundle",
    "audit_candidate",
    "assert_locality",
    "diff_bundles",
    "verify_locality",
    "GraphError",
    "GraphReferenceError",
    "GraphCycleError",
    "topological_sort",
    "ReviewService",
    "InvalidTransitionError",
    "ApprovalBlockedError",
    "PlanDraft",
    "PlanDraftRepository",
    "PlanNotFoundError",
    "PLAN_VERSION_RETENTION",
    "PlanReviewService",
    "PlanValidationError",
    "InvalidPlanTransitionError",
    "PlanApprovalBlockedError",
    "assert_plan_access",
]
