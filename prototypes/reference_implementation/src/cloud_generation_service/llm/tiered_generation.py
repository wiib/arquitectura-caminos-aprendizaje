"""
Orquestación de la generación bajo la jerarquía BACK -> NUBE (el nivel EDGE no genera caminos
completos: su política de complejidad se lo impide y el enrutador lo omite).
"""

from typing import Any, Callable, Dict, List, Optional, Tuple
import json
import logging

from pydantic import ValidationError

from src.shared.models import (
    InferenceTier,
    LearningPathBundle,
    NodeArtifactsPayload,
    PathSkeleton,
    VideoProductionBrief,
)
from src.shared.tiering import (
    AllTiersFailedError,
    TaskComplexity,
    TierHandler,
    TierOutcome,
    TierRouter,
)
from ..config import settings
from ..validation.node_validator import (
    NodeArtifactLoopController,
    NodeArtifactValidator,
    NodeGenerationExhaustedError,
)
from ..validation.schema_validator import RegenerationLoopController
from ..validation.skeleton_validator import SkeletonGenerationExhaustedError, SkeletonLoopController
from .base import MalformedStructuredResponseError
from .client_factory import build_text_client
from .model_catalog import ModelCatalog
from .openai_compatible_client import UnavailableTextClient
from .prompt_registry import (
    PROMPT_ID_GENERATION,
    PROMPT_ID_NODE,
    PROMPT_ID_SKELETON,
    PROMPT_ID_VIDEO_BRIEF,
    prompt_metadata,
)

logger = logging.getLogger(__name__)


class TieredGenerationService:
    def __init__(
        self,
        regen_controller: Optional[RegenerationLoopController] = None,
        router: Optional[TierRouter] = None,
        catalog: Optional[ModelCatalog] = None,
        back_client_factory: Optional[Callable[[], Any]] = None,
        cloud_client_factory: Optional[Callable[[Optional[str]], Any]] = None,
    ):
        self.regen = regen_controller or RegenerationLoopController()
        self.router = router or TierRouter()
        self.catalog = catalog or ModelCatalog.from_settings(settings)
        if back_client_factory is not None:
            self._back_factory = back_client_factory
        else:
            back_descriptor = self.catalog.back_descriptor()
            if back_descriptor is None:
                self._back_factory = lambda: UnavailableTextClient()
            else:
                self._back_factory = lambda: build_text_client(back_descriptor)
        if cloud_client_factory is not None:
            self._cloud_factory = cloud_client_factory
        else:
            self._cloud_factory = lambda model_id=None: build_text_client(
                self.catalog.resolve_cloud(model_id)
            )

    def _clients(
        self,
        model_preference: Optional[str],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[InferenceTier, Any]:
        # El catálogo es la lista blanca: un ID desconocido o el nivel BACK se rechazan aquí, antes
        # de construir o invocar cualquier cliente.
        cloud_descriptor = self.catalog.resolve_cloud(model_preference)
        clients = {
            InferenceTier.BACK: self._back_factory(),
            InferenceTier.CLOUD: self._cloud_factory(cloud_descriptor.model_id),
        }
        overrides = {"temperature": temperature, "max_tokens": max_tokens}
        for attribute, value in overrides.items():
            if value is None:
                continue
            for client in clients.values():
                try:
                    setattr(client, attribute, value)
                except AttributeError:  # clientes sin el atributo configurable (p. ej. dobles de prueba)
                    pass
        return clients

    def _route(
        self,
        complexity: TaskComplexity,
        model_preference: Optional[str],
        runner: Callable[[Any], Any],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ):
        clients = self._clients(model_preference, temperature, max_tokens)
        handlers = [
            TierHandler(tier=tier, run=(lambda c=client: runner(c)), is_available=client.is_configured)
            for tier, client in clients.items()
        ]
        return self.router.execute(complexity, handlers)

    def generate_bundle(
        self,
        messages: List[Dict[str, str]],
        model_preference: Optional[str] = None,
        max_retries: int = settings.max_regeneration_retries,
        temperature: Optional[float] = None,
        previous: Optional[LearningPathBundle] = None,
        prompt_version: Optional[str] = None,
    ) -> Tuple[LearningPathBundle, Dict[str, Any]]:
        """
        Genera y valida un LearningPathBundle; escala de BACK a NUBE si un nivel no responde o agota reintentos.

        Las métricas identifican el prompt de generación (`prompt_version` es la versión con la que se
        construyeron `messages`; la vigente si no se indica); la regeneración, que reutiliza este método con
        sus propios mensajes, sobrescribe esos campos con los de su prompt y pasa la versión vigente en
        `previous` para conservar la identidad de los bloques.
        """
        result = self._route(
            TaskComplexity.HEAVY,
            model_preference,
            lambda client: self.regen.generate_with_retry_loop(
                client, list(messages), max_retries, previous=previous
            ),
            temperature,
        )
        bundle, metrics = result.value
        metrics = {
            **metrics,
            **prompt_metadata(PROMPT_ID_GENERATION, prompt_version),
            "provider_used": metrics.get("provider", ""),
            "tier_used": result.tier.value,
            "tier_trace": result.trace_as_dicts(),
        }
        return bundle, metrics

    def generate_skeleton(
        self,
        messages: List[Dict[str, str]],
        model_preference: Optional[str] = None,
        max_retries: int = settings.max_regeneration_retries,
        *,
        request: Optional[Any] = None,
        rag_context: Optional[Any] = None,
        prompt_version: Optional[str] = None,
    ) -> Tuple[PathSkeleton, Dict[str, Any]]:
        """
        Genera y valida un ``PathSkeleton`` bajo la jerarquía BACK -> NUBE.

        ``request`` aporta la metadata curricular y los tipos solicitados; ``rag_context`` aporta
        las referencias oficiales. Ambos son necesarios para normalizar la propuesta sin confiar
        en identificadores ni referencias producidas por el modelo. ``prompt_version`` es la versión
        con la que se construyeron ``messages`` (la vigente si no se indica) y se registra en las métricas.
        """
        if request is None or rag_context is None:
            raise ValueError("La generación de esqueletos requiere 'request' y 'rag_context'.")

        controller = SkeletonLoopController()

        def run(client) -> Tuple[PathSkeleton, Dict[str, Any]]:
            return controller.generate_with_retry_loop(
                client,
                list(messages),
                request=request,
                rag_context=rag_context,
                max_retries=max_retries,
            )

        try:
            result = self._route(
                TaskComplexity.HEAVY, model_preference, run, max_tokens=settings.max_tokens_for("skeleton")
            )
        except AllTiersFailedError as exc:
            failed = [attempt for attempt in exc.trace if attempt.outcome == TierOutcome.FAILED]
            if failed and all(attempt.detail == "SkeletonGenerationExhaustedError" for attempt in failed):
                raise SkeletonGenerationExhaustedError(
                    "Ningún nivel de la jerarquía logró un esqueleto válido tras agotar los reintentos."
                ) from exc
            raise

        skeleton, metrics = result.value
        return skeleton, {
            **metrics,
            "provider_used": metrics.get("provider", ""),
            **prompt_metadata(PROMPT_ID_SKELETON, prompt_version),
            "tier_used": result.tier.value,
            "tier_trace": result.trace_as_dicts(),
        }

    def generate_node_artifacts(
        self,
        messages: List[Dict[str, str]],
        *,
        plan: PathSkeleton,
        node_id: str,
        model_preference: Optional[str] = None,
        max_retries: int = settings.max_regeneration_retries,
        prompt_version: Optional[str] = None,
    ) -> Tuple[NodeArtifactsPayload, Dict[str, Any]]:
        """
        Materializa los artefactos de un nodo bajo la jerarquía BACK -> NUBE.

        Solo acepta el nodo y los artefactos exactos del esqueleto aprobado. Los errores de
        estructura, identidad o pedagogía se devuelven como una reparación acotada; nunca se
        confía en el ``origin`` ni en la media declarada por el modelo.
        """
        node = next((item for item in plan.nodes if item.node_id == node_id), None)
        if node is None:
            raise ValueError(f"El nodo '{node_id}' no pertenece al esqueleto.")

        # ADR-018: desde node-v5 el prompt pide los valores de los marcadores y el validador los exige.
        # ADR-014: desde node-v3 el prompt pide el cuerpo por bloques y el validador rechaza un artefacto sin ellos.
        from .node_prompt import BLOCKS_PROMPT_VERSIONS, PROMPT_VERSION_NODE, TEMPLATE_VALUES_PROMPT_VERSIONS

        version = prompt_version or PROMPT_VERSION_NODE
        controller = NodeArtifactLoopController(
            NodeArtifactValidator(
                require_template_values=version in TEMPLATE_VALUES_PROMPT_VERSIONS,
                require_blocks=version in BLOCKS_PROMPT_VERSIONS,
            )
        )

        def run(client) -> Tuple[NodeArtifactsPayload, Dict[str, Any]]:
            return controller.generate_with_retry_loop(
                client,
                list(messages),
                node=node,
                max_retries=max_retries,
            )

        try:
            result = self._route(
                TaskComplexity.MEDIUM, model_preference, run, max_tokens=settings.max_tokens_for("node")
            )
        except AllTiersFailedError as exc:
            failed = [attempt for attempt in exc.trace if attempt.outcome == TierOutcome.FAILED]
            if failed and all(
                attempt.detail == "NodeGenerationExhaustedError" for attempt in failed
            ):
                raise NodeGenerationExhaustedError(
                    f"Ningún nivel logró materializar el nodo '{node_id}' tras agotar los reintentos."
                ) from exc
            raise

        payload, metrics = result.value
        return payload, {
            **metrics,
            "provider_used": metrics.get("provider", ""),
            "node_id": node_id,
            **prompt_metadata(PROMPT_ID_NODE, prompt_version),
            "tier_used": result.tier.value,
            "tier_trace": result.trace_as_dicts(),
        }

    def generate_video_brief(
        self,
        messages: List[Dict[str, str]],
        model_preference: Optional[str] = None,
        max_retries: int = settings.max_regeneration_retries,
    ) -> Tuple[VideoProductionBrief, Dict[str, Any]]:
        """Genera la guía de producción manual de video con validación Pydantic y reintentos guiados."""

        def run(client) -> Tuple[VideoProductionBrief, Dict[str, Any]]:
            current = list(messages)
            last_error = ""
            for attempt in range(1, max_retries + 1):
                try:
                    raw, metrics = client.invoke_structured_generation(current)
                except MalformedStructuredResponseError as exc:
                    last_error = str(exc)
                    if exc.raw_content:
                        current.append({"role": "assistant", "content": exc.raw_content})
                    current.append({
                        "role": "user",
                        "content": f"[ERROR DE FORMATO] La respuesta anterior no es un objeto JSON válido ({last_error}). Devuelve solo el JSON completo.",
                    })
                    continue
                try:
                    return VideoProductionBrief.model_validate(raw), {
                        "regeneration_attempts": attempt,
                        "total_tokens_consumed": metrics.get("total_tokens", 0),
                        "model_used": metrics.get("model", ""),
                        "provider": metrics.get("provider", ""),
                    }
                except ValidationError as exc:
                    last_error = "; ".join(
                        f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors()[:5]
                    )
                    current.append({"role": "assistant", "content": json.dumps(raw)})
                    current.append({
                        "role": "user",
                        "content": f"[ERROR DE VALIDACIÓN] Corrige estos campos y devuelve solo el JSON completo: {last_error}",
                    })
            raise ValueError(f"Guía de video inválida tras {max_retries} intentos: {last_error}")

        result = self._route(TaskComplexity.MEDIUM, model_preference, run)
        brief, metrics = result.value
        return brief, {
            **metrics,
            **prompt_metadata(PROMPT_ID_VIDEO_BRIEF),
            "provider_used": metrics.get("provider", ""),
            "tier_used": result.tier.value,
            "tier_trace": result.trace_as_dicts(),
        }


__all__ = ["TieredGenerationService", "AllTiersFailedError"]
