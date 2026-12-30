"""
Fragmentación del material de referencia del docente.

El material de un docente puede ser un apunte breve o un PDF de cien páginas. Enviarlo
completo al prompt desperdicia contexto y desplaza el anclaje curricular oficial, así que el
material se trocea en fragmentos con página, se persiste junto al archivo y solo se recuperan
los fragmentos relevantes a cada llamada. Este módulo es puro: extrae texto por página y
trocea; no conoce el almacén ni el índice.
"""

from __future__ import annotations

from typing import List, Optional, Tuple
import hashlib
import io
import logging
import re

from pydantic import BaseModel, Field

from src.shared.models import MaterialKind, ReferenceMaterial

logger = logging.getLogger(__name__)


class MaterialChunk(BaseModel):
    """Fragmento recuperable del material de un docente, con su página cuando la hay."""

    chunk_id: str = Field(..., min_length=1)
    material_id: str = Field(..., min_length=1)
    filename: str = Field(..., min_length=1)
    page: Optional[int] = Field(None, ge=1, description="Página del PDF (1-based); None para texto plano.")
    text: str = Field(..., min_length=1)
    sha256: str = Field(..., min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$")


class MaterialChunkSet(BaseModel):
    """Conjunto persistido de fragmentos de un material, atado a su hash de contenido."""

    schema_version: int = 1
    material_id: str = Field(..., min_length=1)
    material_sha256: str = Field(..., min_length=64, max_length=64)
    truncated: bool = Field(False, description="True si se alcanzó el tope de fragmentos.")
    chunks: List[MaterialChunk] = Field(default_factory=list)


def extract_material_pages(kind: MaterialKind, data: bytes) -> List[Tuple[Optional[int], str]]:
    """
    Devuelve el texto del material por página.

    TEXT produce un único bloque sin número de página; PDF produce un bloque por página con texto;
    imágenes, videos y formatos desconocidos no aportan contexto. Un PDF corrupto o escaneado no
    invalida la carga del material: se registra y se devuelve una lista vacía.
    """
    if kind == MaterialKind.TEXT:
        return [(None, data.decode("utf-8", errors="replace"))]
    if kind == MaterialKind.PDF:
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data))
            pages: List[Tuple[Optional[int], str]] = []
            for number, page in enumerate(reader.pages, start=1):
                text = page.extract_text()
                if text and text.strip():
                    pages.append((number, text))
            return pages
        except Exception as exc:  # un PDF escaneado o corrupto sigue siendo material válido
            logger.warning("No se pudo extraer texto del PDF (%s); se indexará sin fragmentos.", exc)
            return []
    return []


def _chunk_paragraph(
    material: ReferenceMaterial,
    page: Optional[int],
    text: str,
    *,
    chunks: List[MaterialChunk],
    seen: set[str],
    max_chars: int,
    overlap: int,
    max_chunks: int,
) -> bool:
    """
    Trocea un párrafo normalizado y devuelve ``True`` si el tope de fragmentos lo dejó a medias.
    """
    start = 0
    while start < len(text):
        hard_end = min(start + max_chars, len(text))
        if hard_end < len(text):
            space = text.rfind(" ", start, hard_end)
            end = space if space > start + max_chars // 2 else hard_end
        else:
            end = hard_end

        candidate = text[start:end].strip()
        if candidate:
            digest = hashlib.sha256(candidate.encode("utf-8")).hexdigest()
            if digest not in seen:
                if len(chunks) >= max_chunks:
                    return True
                seen.add(digest)
                chunks.append(
                    MaterialChunk(
                        chunk_id=f"{material.material_id}-c{len(chunks) + 1:03d}",
                        material_id=material.material_id,
                        filename=material.filename,
                        page=page,
                        text=candidate,
                        sha256=digest,
                    )
                )

        if end >= len(text):
            return False
        start = max(end - overlap, start + 1)
    return False


def chunk_material(
    material: ReferenceMaterial,
    pages: List[Tuple[Optional[int], str]],
    *,
    max_chars: int,
    overlap: int,
    max_chunks: int,
) -> MaterialChunkSet:
    """
    Trocea el texto por página en fragmentos de ``max_chars`` con ``overlap`` de solapamiento.

    El corte prefiere el último espacio dentro de la ventana para no partir palabras; si ese
    espacio deja un fragmento demasiado corto se corta duro. Los párrafos se trocean por separado
    (un salto de línea en blanco) para que un fragmento no mezcle ideas distintas y la cita apunte
    al pasaje que realmente justifica el contenido. Los fragmentos repetidos se descartan y el
    recorrido se detiene al alcanzar ``max_chunks``, marcando ``truncated``.
    """
    if max_chars <= 0 or overlap < 0 or overlap >= max_chars or max_chunks < 1:
        raise ValueError("max_chars debe ser mayor que overlap y ambos positivos.")

    segments: List[Tuple[Optional[int], str]] = []
    for page, raw_text in pages:
        for paragraph in re.split(r"\n\s*\n", raw_text or ""):
            text = re.sub(r"\s+", " ", paragraph).strip()
            if text:
                segments.append((page, text))

    chunks: List[MaterialChunk] = []
    seen: set[str] = set()
    truncated = False

    for page, text in segments:
        if len(chunks) >= max_chunks:
            truncated = True
            break
        if _chunk_paragraph(
            material,
            page,
            text,
            chunks=chunks,
            seen=seen,
            max_chars=max_chars,
            overlap=overlap,
            max_chunks=max_chunks,
        ):
            truncated = True
            break

    return MaterialChunkSet(
        material_id=material.material_id,
        material_sha256=material.sha256,
        truncated=truncated,
        chunks=chunks,
    )
