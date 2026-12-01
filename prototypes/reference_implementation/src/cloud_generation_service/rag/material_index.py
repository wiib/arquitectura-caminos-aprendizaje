"""
Índice recuperable del material de referencia del docente.

``MaterialIndex`` es la costura de extensión: el Nivel A construye un índice léxico TF-IDF en
memoria por generación. Los niveles posteriores (índice léxico persistente, embeddings
semánticos) solo agregan una rama en ``build_default_material_index`` y una implementación del
protocolo; ningún llamador cambia.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Protocol, Sequence, Tuple

from ..config import settings
from .material_chunks import MaterialChunk
from .vector_store import EmbeddedVectorStore


class MaterialIndex(Protocol):
    """Índice sustituible sobre los fragmentos del material de un docente."""

    def build(
        self,
        chunks: Sequence[MaterialChunk],
        *,
        subject: Optional[str] = None,
        grade_level: Optional[str] = None,
    ) -> None:
        """Indexa los fragmentos del conjunto de materiales de la generación."""

    def search(self, query: str, top_k: int) -> List[Tuple[MaterialChunk, float]]:
        """Devuelve los fragmentos ordenados por similitud descendente y su puntuación."""


class LexicalMaterialIndex:
    """Índice léxico en memoria basado en el almacén vectorial TF-IDF embebido."""

    def __init__(self) -> None:
        self.store = EmbeddedVectorStore()
        self._chunks: Dict[str, MaterialChunk] = {}

    def build(
        self,
        chunks: Sequence[MaterialChunk],
        *,
        subject: Optional[str] = None,
        grade_level: Optional[str] = None,
    ) -> None:
        self.store = EmbeddedVectorStore()
        self._chunks = {chunk.chunk_id: chunk for chunk in chunks}
        self.store.add_documents(
            [
                {
                    "chunk_id": chunk.chunk_id,
                    "content_text": chunk.text,
                    "key_concepts": [],
                    "subject": subject or "",
                    "grade_level": grade_level or "",
                }
                for chunk in chunks
            ]
        )

    def search(self, query: str, top_k: int) -> List[Tuple[MaterialChunk, float]]:
        if not self._chunks or top_k < 1:
            return []
        hits: List[Tuple[MaterialChunk, float]] = []
        for document, score in self.store.similarity_search(
            query, top_k=max(len(self._chunks), top_k)
        ):
            chunk = self._chunks.get(document.get("chunk_id", ""))
            if chunk is not None:
                hits.append((chunk, score))
        return hits


def build_default_material_index() -> MaterialIndex:
    """
    Construye el índice según ``MATERIAL_RAG_BACKEND``.

    Un backend desconocido falla de forma explícita en vez de degradar en silencio a otro índice:
    el operador que pide embeddings debe saber que esta versión aún no los implementa.
    """
    backend = (settings.material_rag_backend or "lexical").strip().lower()
    if backend == "lexical":
        return LexicalMaterialIndex()
    raise ValueError(f"Backend de material RAG no soportado: {backend}")
