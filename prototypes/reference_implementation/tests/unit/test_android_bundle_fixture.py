"""
Contrato entre el empaquetador del servidor y el paquete de prueba de la app Android (PLAN-consumo-material.md, CM-D9).

La app prueba su lectura del .bundle con `bundle_node_v5_smoke.bundle`, generado con `BundlePackager` por
`android/tools/generar_bundle_prueba.py`. Si el empaquetador cambia el formato (archivos, contenido o sumas), esta
prueba falla y avisa que hay que regenerar el paquete y revisar `BundleArchive.kt`. `manifest.json` se compara sin la
fecha de creación ni los datos de aprobación, que cambian en cada empaquetado.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from src.cloud_generation_service.packaging.bundle_packager import BundlePackager
from src.shared.models import LearningPathBundle

RESOURCES = (
    Path(__file__).resolve().parents[3]
    / "edge_feedback_prototype" / "android" / "app" / "src" / "test" / "resources"
)
SOURCE = RESOURCES / "bundle_node_v5_smoke.json"
FIXTURE = RESOURCES / "bundle_node_v5_smoke.bundle"
VOLATILE_MANIFEST_KEYS = {"created_at", "approval"}


def _manifest(zf: zipfile.ZipFile) -> dict:
    data = json.loads(zf.read("manifest.json"))
    # bloom_coverage sale de un set en BundlePackager: su orden cambia entre procesos y no es parte del formato.
    data["bloom_coverage"] = sorted(data.get("bloom_coverage", []))
    return {k: v for k, v in data.items() if k not in VOLATILE_MANIFEST_KEYS}


def test_the_android_fixture_matches_what_the_packager_writes_today(tmp_path):
    bundle = LearningPathBundle.model_validate_json(SOURCE.read_text(encoding="utf-8"))
    fresh_path, _, _ = BundlePackager.package_bundle(bundle, output_dir=tmp_path)

    with zipfile.ZipFile(FIXTURE) as fixture, zipfile.ZipFile(fresh_path) as fresh:
        assert sorted(fixture.namelist()) == sorted(fresh.namelist())
        assert _manifest(fixture) == _manifest(fresh)
        for name in fresh.namelist():
            if name in ("manifest.json", "checksums.sha256"):
                continue
            assert fixture.read(name) == fresh.read(name), f"{name} cambió: regenera el paquete de prueba de la app"


def test_every_file_of_the_fixture_is_protected_by_the_manifest():
    with zipfile.ZipFile(FIXTURE) as zf:
        checksums = json.loads(zf.read("manifest.json"))["file_checksums"]
        payload = [n for n in zf.namelist() if n not in ("manifest.json", "checksums.sha256")]
        assert sorted(payload) == sorted(checksums)
        for name in payload:
            assert BundlePackager.compute_sha256(zf.read(name)) == checksums[name]
