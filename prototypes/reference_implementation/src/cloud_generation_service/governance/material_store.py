"""
Almacén de material subido por el docente: material de REFERENCIA (contexto para el LLM)
y material FINAL manual (sustituye al contenido generado por IA).

Cada material de referencia se trocea al guardarse (`chunks.json`) para que la generación
recupere solo los fragmentos pertinentes y pueda citar archivo y página, en lugar de reenviar
el texto completo en cada llamada.
"""

from pathlib import Path
from typing import Dict, List, Optional, Tuple
import hashlib
import json
import logging
import re

from src.shared.models import MaterialKind, MaterialRole, ReferenceMaterial
from ..config import settings
from ..rag.material_chunks import (
    MaterialChunkSet,
    chunk_material,
    extract_material_pages,
)

logger = logging.getLogger(__name__)

_EXT_KIND = {
    ".pdf": MaterialKind.PDF,
    ".png": MaterialKind.IMAGE, ".jpg": MaterialKind.IMAGE, ".jpeg": MaterialKind.IMAGE, ".webp": MaterialKind.IMAGE,
    ".mp4": MaterialKind.VIDEO, ".webm": MaterialKind.VIDEO, ".mov": MaterialKind.VIDEO,
    ".txt": MaterialKind.TEXT, ".md": MaterialKind.TEXT,
}


class MaterialTooLargeError(Exception):
    pass


class MaterialNotFoundError(Exception):
    pass


class MaterialAccessDeniedError(Exception):
    """El material no pertenece al solicitante ni al borrador sobre el que se pide contexto."""

    def __init__(self, material_id: str, requester_id: Optional[str]):
        self.material_id = material_id
        self.requester_id = requester_id
        super().__init__(
            f"El material '{material_id}' no pertenece al usuario '{requester_id}' "
            "ni al borrador indicado."
        )


def _safe_name(filename: str) -> str:
    name = Path(filename).name  # descarta rutas (path traversal)
    return re.sub(r"[^A-Za-z0-9._-]", "_", name) or "material"


class MaterialStore:
    def __init__(self, base_dir: Path = None, max_upload_mb: int = None):
        self.base_dir = Path(base_dir or settings.materials_storage_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.max_bytes = (max_upload_mb or settings.max_upload_mb) * 1024 * 1024

    @staticmethod
    def detect_kind(filename: str) -> MaterialKind:
        return _EXT_KIND.get(Path(filename).suffix.lower(), MaterialKind.OTHER)

    def save(
        self,
        data: bytes,
        filename: str,
        role: MaterialRole,
        uploaded_by: str,
        description: Optional[str] = None,
        draft_id: Optional[str] = None,
        target_node_id: Optional[str] = None,
        target_artifact_id: Optional[str] = None,
    ) -> ReferenceMaterial:
        if len(data) > self.max_bytes:
            raise MaterialTooLargeError(f"El archivo excede el máximo de {self.max_bytes // (1024 * 1024)} MB.")
        if role == MaterialRole.FINAL and not target_artifact_id:
            raise ValueError("El material FINAL requiere 'target_artifact_id' (artefacto que sustituye).")

        kind = self.detect_kind(filename)
        pages = extract_material_pages(kind, data)
        material = ReferenceMaterial(
            role=role,
            kind=kind,
            filename=_safe_name(filename),
            description=description,
            sha256=hashlib.sha256(data).hexdigest(),
            size_bytes=len(data),
            uploaded_by=uploaded_by,
            draft_id=draft_id,
            target_node_id=target_node_id,
            target_artifact_id=target_artifact_id,
            extracted_text="\n\n".join(text for _, text in pages).strip() or None,
        )
        folder = self.base_dir / material.material_id
        folder.mkdir(parents=True, exist_ok=True)
        (folder / material.filename).write_bytes(data)
        self._write_meta(material)
        if material.role == MaterialRole.REFERENCE:
            try:
                self._write_chunk_set(material, self._chunk_from_pages(material, pages))
            except ValueError as exc:
                # Un troceo mal configurado no puede tumbar la carga del material.
                logger.warning(
                    "No se pudieron trocear los fragmentos del material %s: %s",
                    material.material_id,
                    exc,
                )
        return material

    def _write_meta(self, material: ReferenceMaterial) -> None:
        (self.base_dir / material.material_id / "meta.json").write_text(
            material.model_dump_json(indent=2), encoding="utf-8"
        )

    def _chunks_path(self, material: ReferenceMaterial) -> Path:
        return self.base_dir / material.material_id / "chunks.json"

    @staticmethod
    def _chunk_from_pages(
        material: ReferenceMaterial, pages: List[Tuple[Optional[int], str]]
    ) -> MaterialChunkSet:
        return chunk_material(
            material,
            pages,
            max_chars=settings.material_rag_chunk_chars,
            overlap=settings.material_rag_chunk_overlap,
            max_chunks=settings.material_rag_max_chunks,
        )

    def _write_chunk_set(self, material: ReferenceMaterial, chunk_set: MaterialChunkSet) -> None:
        """Persiste los fragmentos; una escritura fallida no puede tumbar la carga del material."""
        try:
            self._chunks_path(material).write_text(
                chunk_set.model_dump_json(indent=2), encoding="utf-8"
            )
        except OSError as exc:
            logger.warning(
                "No se pudieron guardar los fragmentos del material %s: %s",
                material.material_id,
                exc,
            )

    def get(self, material_id: str) -> ReferenceMaterial:
        meta = self.base_dir / _safe_name(material_id) / "meta.json"
        if not meta.exists():
            raise MaterialNotFoundError(material_id)
        return ReferenceMaterial.model_validate(json.loads(meta.read_text(encoding="utf-8")))

    def read_bytes(self, material: ReferenceMaterial) -> bytes:
        return (self.base_dir / material.material_id / material.filename).read_bytes()

    def get_chunks(self, material: ReferenceMaterial) -> MaterialChunkSet:
        """
        Devuelve los fragmentos del material, construyéndolos si faltan o están obsoletos.

        El conjunto persistido solo se reutiliza si corresponde al mismo contenido (mismo
        SHA-256); un archivo corrupto o de otra versión se regenera en lugar de devolver texto
        que ya no representa al material.
        """
        empty = MaterialChunkSet(
            material_id=material.material_id, material_sha256=material.sha256
        )
        if material.role != MaterialRole.REFERENCE:
            return empty

        path = self._chunks_path(material)
        if path.exists():
            try:
                stored = MaterialChunkSet.model_validate_json(path.read_text(encoding="utf-8"))
                if stored.material_sha256 == material.sha256:
                    return stored
            except (OSError, ValueError) as exc:
                logger.warning(
                    "Fragmentos ilegibles del material %s; se reconstruyen: %s",
                    material.material_id,
                    exc,
                )

        try:
            pages = extract_material_pages(material.kind, self.read_bytes(material))
            chunk_set = self._chunk_from_pages(material, pages)
        except (OSError, ValueError) as exc:
            logger.warning(
                "No se pudieron construir los fragmentos del material %s: %s",
                material.material_id,
                exc,
            )
            return empty

        self._write_chunk_set(material, chunk_set)
        return chunk_set

    def list(self, draft_id: Optional[str] = None, role: Optional[MaterialRole] = None) -> List[ReferenceMaterial]:
        items: List[ReferenceMaterial] = []
        for meta in self.base_dir.glob("*/meta.json"):
            m = ReferenceMaterial.model_validate(json.loads(meta.read_text(encoding="utf-8")))
            if draft_id is not None and m.draft_id != draft_id and draft_id not in m.shared_draft_ids:
                continue
            if role is not None and m.role != role:
                continue
            items.append(m)
        return sorted(items, key=lambda m: m.uploaded_at)

    def attach_to_draft(self, material_id: str, draft_id: str) -> ReferenceMaterial:
        m = self.get(material_id)
        m.draft_id = draft_id
        self._write_meta(m)
        return m

    def share_with_draft(self, material_id: str, draft_id: str) -> ReferenceMaterial:
        """Una copia del camino puede usar el material sin quitárselo al borrador original (ADR-019, RU-D9)."""
        m = self.get(material_id)
        if draft_id != m.draft_id and draft_id not in m.shared_draft_ids:
            m.shared_draft_ids.append(draft_id)
            self._write_meta(m)
        return m

    def get_reference_materials(
        self,
        material_ids: List[str],
        *,
        requester_id: Optional[str] = None,
        draft_id: Optional[str] = None,
    ) -> List[ReferenceMaterial]:
        """
        Carga los materiales de referencia de una generación comprobando la propiedad.

        En la revisión de un borrador, el revisor asignado ve el material que el dueño asoció a
        ese borrador; fuera de ese caso solo el docente que subió el material puede usarlo.
        """
        unique_ids = list(dict.fromkeys(material_ids))
        if len(unique_ids) > settings.material_rag_max_materials:
            raise ValueError("Demasiados materiales de referencia en una sola generación.")

        materials: List[ReferenceMaterial] = []
        for material_id in unique_ids:
            material = self.get(material_id)
            if material.role == MaterialRole.FINAL:
                continue
            if (
                requester_id is not None
                and material.uploaded_by != requester_id
                and not (draft_id is not None and (material.draft_id == draft_id or draft_id in material.shared_draft_ids))
            ):
                raise MaterialAccessDeniedError(material_id, requester_id)
            materials.append(material)
        return materials

    def reference_context(
        self,
        material_ids: List[str],
        limit_chars: int = 6000,
        *,
        requester_id: Optional[str] = None,
        draft_id: Optional[str] = None,
    ) -> str:
        """
        Concatena el texto completo de los materiales de referencia.

        Es el respaldo de la recuperación fragmentada: se usa cuando el material no aporta texto
        recuperable o cuando el docente prefiere el contexto completo.
        """
        parts: Dict[str, str] = {}
        for material in self.get_reference_materials(
            material_ids, requester_id=requester_id, draft_id=draft_id
        ):
            if material.extracted_text:
                parts[material.filename] = material.extracted_text
        text = "\n\n".join(f"[{name}]\n{body}" for name, body in parts.items())
        return text[:limit_chars]
