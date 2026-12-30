"""
Recuperación de fragmentos del material de referencia del docente.

El recuperador sustituye el envío del texto completo al prompt por una selección de los
fragmentos más afines a la consulta de cada llamada, con cita de archivo y página. Cuando la
recuperación no aporta nada (material sin texto, consulta sin coincidencia léxica o índice
deshabilitado) el respaldo configurable devuelve el texto completo, de modo que el
comportamiento previo sigue disponible sin cambios de código.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Callable, List, Optional, Tuple

from ..config import settings
from ..governance.material_store import MaterialStore
from .material_chunks import MaterialChunk
from .material_index import MaterialIndex, build_default_material_index


class MaterialRetriever:
    """Selecciona, cita y acota los fragmentos de material de referencia de una generación."""

    def __init__(
        self,
        store: MaterialStore,
        *,
        index_factory: Optional[Callable[[], MaterialIndex]] = None,
        top_k: Optional[int] = None,
        cache_size: int = 16,
    ):
        self.store = store
        self.index_factory = index_factory
        self.top_k = top_k or settings.material_rag_top_k
        self.cache_size = cache_size
        self._cache: "OrderedDict[Tuple, MaterialIndex]" = OrderedDict()

    # ------------------------------------------------------------------ API
    def retrieve_text(
        self,
        material_ids: List[str],
        query: str,
        *,
        requester_id: str,
        draft_id: Optional[str] = None,
        subject: Optional[str] = None,
        grade_level: Optional[str] = None,
    ) -> str:
        """Devuelve el bloque de material de referencia listo para el prompt (puede ser vacío)."""
        if not settings.material_rag_enabled:
            return self._fallback(
                material_ids, requester_id=requester_id, draft_id=draft_id, force_full=True
            )
        if not material_ids:
            return ""

        materials = self.store.get_reference_materials(
            material_ids, requester_id=requester_id, draft_id=draft_id
        )
        chunks = self._collect_chunks(materials)
        if not chunks:
            return self._fallback(material_ids, requester_id=requester_id, draft_id=draft_id)

        index = self._index_for(
            materials, chunks, subject=subject, grade_level=grade_level
        )
        hits = [
            (chunk, score)
            for chunk, score in index.search(query, top_k=max(self.top_k * 3, self.top_k))
            if score > 0
        ]
        if not hits:
            return self._fallback(material_ids, requester_id=requester_id, draft_id=draft_id)

        # Sin este piso, el k-ésimo fragmento entra al prompt aunque su parecido sea marginal.
        floor = hits[0][1] * settings.material_rag_min_score_ratio
        selected = [(chunk, score) for chunk, score in hits if score >= floor][: self.top_k]

        rendered = "\n\n".join(self._render(chunk) for chunk, _ in selected)
        return rendered[: settings.material_rag_max_context_chars]

    # ------------------------------------------------------------------ interno
    def _collect_chunks(self, materials: List) -> List[MaterialChunk]:
        """Reúne los fragmentos en orden de material y descarta los de texto idéntico."""
        chunks: List[MaterialChunk] = []
        seen: set[str] = set()
        for material in materials:
            for chunk in self.store.get_chunks(material).chunks:
                if chunk.sha256 not in seen:
                    seen.add(chunk.sha256)
                    chunks.append(chunk)
        return chunks

    def _index_for(
        self,
        materials: List,
        chunks: List[MaterialChunk],
        *,
        subject: Optional[str],
        grade_level: Optional[str],
    ) -> MaterialIndex:
        """
        Reutiliza el índice mientras los materiales y su contenido no cambien.

        La clave incluye los SHA-256 de los materiales: una nueva versión del mismo material
        invalida la entrada de caché sin que haga falta purgarla.
        """
        key = (
            tuple(sorted(material.material_id for material in materials)),
            tuple(sorted(material.sha256 for material in materials)),
            subject,
            grade_level,
        )
        cached = self._cache.get(key)
        if cached is not None:
            self._cache.move_to_end(key)
            return cached

        index = (self.index_factory or build_default_material_index)()
        index.build(chunks, subject=subject, grade_level=grade_level)
        self._cache[key] = index
        while len(self._cache) > self.cache_size:
            self._cache.popitem(last=False)
        return index

    def _fallback(
        self,
        material_ids: List[str],
        *,
        requester_id: str,
        draft_id: Optional[str],
        force_full: bool = False,
    ) -> str:
        if not force_full and not settings.material_rag_fallback_full:
            return ""
        return self.store.reference_context(
            material_ids,
            limit_chars=settings.material_rag_fallback_chars,
            requester_id=requester_id,
            draft_id=draft_id,
        )

    @staticmethod
    def _render(chunk: MaterialChunk) -> str:
        if chunk.page is None:
            return f"[{chunk.filename}]\n{chunk.text}"
        return f"[{chunk.filename}, p. {chunk.page}]\n{chunk.text}"
