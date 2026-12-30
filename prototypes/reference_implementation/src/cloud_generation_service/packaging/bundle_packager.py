"""
Compilador, empaquetador y verificador criptográfico de Bundles Offline (.bundle).
Empaqueta grafos y artefactos en archivos ZIP con sumas SHA-256 para consumo desconectado (sin firma criptográfica).
"""

from typing import Dict, Any, Tuple
import os
import io
import json
import zipfile
import hashlib
from pathlib import Path
from datetime import datetime, timezone

from src.shared.models import LearningPathBundle
from ..config import settings


class BundlePackager:
    """
    Empaqueta un LearningPathBundle validado en un archivo comprimido .bundle con verificación criptográfica.
    """

    @staticmethod
    def compute_sha256(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    @classmethod
    def package_bundle(
        cls, 
        bundle: LearningPathBundle, 
        output_dir: Path = settings.bundles_storage_dir,
        media_files: Dict[str, bytes] = None,
        approval: Dict[str, Any] = None,
        media_assets: Dict[str, Any] = None,
    ) -> Tuple[Path, str, Dict[str, Any]]:
        """
        Compila el paquete y lo guarda en disco como archivo .bundle.
        `media_files` mapea la ruta interna (p. ej. "media/<material_id>_clase.mp4") a los bytes del material
        definitivo subido por el docente; `approval` registra quién y cuándo aprobó el material.
        `media_assets` describe las imágenes de los espacios MEDIA (ADR-015): ruta bajo `media/`, tipo, SHA-256 y
        dimensiones por `asset_id`; los archivos mismos viajan en `media_files`.
        Retorna: (bundle_file_path, bundle_sha256_hash, manifest_dict)
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"learning_path_{bundle.bundle_id}_v{bundle.version}.bundle"
        bundle_path = output_dir / filename

        zip_buffer = io.BytesIO()
        file_checksums: Dict[str, str] = {}

        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            # 1. Escribir graph.json
            graph_data = {
                "bundle_id": bundle.bundle_id,
                "version": bundle.version,
                "curriculum_metadata": bundle.curriculum_metadata.model_dump(),
                "nodes": [
                    {
                        "node_id": n.node_id,
                        "title": n.title,
                        "node_type": n.node_type.value,
                        "bloom_level": n.bloom_level.value,
                        "concept_key": n.concept_key,
                        "mastery_threshold": n.mastery_threshold,
                        "artifact_ids": [a.artifact_id for a in n.artifacts]
                    }
                    for n in bundle.nodes
                ],
                "edges": [e.model_dump() for e in bundle.edges]
            }
            graph_bytes = json.dumps(graph_data, indent=2, ensure_ascii=False).encode("utf-8")
            zf.writestr("graph.json", graph_bytes)
            file_checksums["graph.json"] = cls.compute_sha256(graph_bytes)

            # 2. Escribir cada artefacto en artifacts/
            templates_catalog = []
            for node in bundle.nodes:
                for art in node.artifacts:
                    art_filename = f"artifacts/{art.artifact_id}.json"
                    art_bytes = json.dumps(art.model_dump(), indent=2, ensure_ascii=False).encode("utf-8")
                    zf.writestr(art_filename, art_bytes)
                    file_checksums[art_filename] = cls.compute_sha256(art_bytes)

                    # Acumular plantillas estáticas para el catálogo unificado
                    for tpl in art.content_payload.static_templates:
                        templates_catalog.append({
                            **tpl.model_dump(),
                            "node_id": node.node_id,
                            "artifact_id": art.artifact_id
                        })

            # 3. Escribir templates_catalog.json
            tpl_bytes = json.dumps(templates_catalog, indent=2, ensure_ascii=False).encode("utf-8")
            zf.writestr("artifacts/templates_catalog.json", tpl_bytes)
            file_checksums["artifacts/templates_catalog.json"] = cls.compute_sha256(tpl_bytes)

            # 3b. Material definitivo manual del docente (video, PDF, imágenes)
            for media_path, media_bytes in (media_files or {}).items():
                zf.writestr(media_path, media_bytes)
                file_checksums[media_path] = cls.compute_sha256(media_bytes)

            # 4. Construir y escribir manifest.json
            bloom_coverage = list({n.bloom_level.value for n in bundle.nodes})
            manifest_dict = {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "bundle_id": bundle.bundle_id,
                "version": bundle.version,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "subject": bundle.curriculum_metadata.subject.value,
                "grade_level": bundle.curriculum_metadata.target_level.value,
                "curriculum_unit": bundle.curriculum_metadata.title,
                "learning_objective": bundle.curriculum_metadata.learning_objective,
                "bloom_coverage": bloom_coverage,
                "rag_anchored": bool(bundle.curriculum_metadata.rag_source_references),
                "nodes_count": len(bundle.nodes),
                "file_checksums": file_checksums,
                "approval": approval or None,
                "media_assets": media_assets or {},
                "min_app_version": "1.0.0",
                "hardware_compatibility": {
                    "min_ram_mb": 2048,
                    "recommended_ram_mb": 4096,
                    "requires_slm_for_basic_flow": False
                }
            }
            manifest_bytes = json.dumps(manifest_dict, indent=2, ensure_ascii=False).encode("utf-8")
            zf.writestr("manifest.json", manifest_bytes)
            file_checksums["manifest.json"] = cls.compute_sha256(manifest_bytes)

            # 5. Escribir checksums.sha256
            checksums_text = "\n".join([f"{h}  {f}" for f, h in file_checksums.items()])
            zf.writestr("checksums.sha256", checksums_text.encode("utf-8"))

        # Guardar en disco el ZIP final
        final_zip_bytes = zip_buffer.getvalue()
        final_hash = cls.compute_sha256(final_zip_bytes)
        manifest_dict["bundle_size_bytes"] = len(final_zip_bytes)
        manifest_dict["payload_sha256"] = final_hash

        with open(bundle_path, "wb") as f:
            f.write(final_zip_bytes)

        return bundle_path, final_hash, manifest_dict

    @classmethod
    def verify_bundle_integrity(cls, bundle_path: Path) -> Tuple[bool, str]:
        """
        Verifica la integridad de un archivo .bundle comprobando sus sumas SHA-256.
        """
        if not bundle_path.exists():
            return False, "El archivo del bundle no existe."

        try:
            with zipfile.ZipFile(bundle_path, "r") as zf:
                if "manifest.json" not in zf.namelist():
                    return False, "El paquete carece de manifest.json."

                manifest_bytes = zf.read("manifest.json")
                manifest = json.loads(manifest_bytes.decode("utf-8"))
                file_checksums = manifest.get("file_checksums", {})

                for filename, expected_hash in file_checksums.items():
                    if filename == "manifest.json":
                        continue
                    if filename not in zf.namelist():
                        return False, f"Falta el archivo {filename} en el paquete."
                    content = zf.read(filename)
                    actual_hash = cls.compute_sha256(content)
                    if actual_hash != expected_hash:
                        return False, f"Fallo de integridad SHA-256 en {filename}."

            return True, "Integridad criptográfica verificada correctamente."
        except Exception as e:
            return False, f"Error abriendo bundle: {e}"
