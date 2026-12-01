"""
Almacén de las imágenes de los espacios MEDIA de un borrador (ADR-015).

Mismo patrón que `MaterialStore`: un directorio por archivo (`<asset_id>/meta.json` y la imagen) bajo
`media_storage_dir`. Valida el formato (PNG, JPEG o WebP) leyendo la cabecera del archivo, sin depender de
una biblioteca de imágenes, y aplica los límites de tamaño y de arista (B-O4). Los archivos rechazados o
quitados no se borran: quedan para la auditoría.
"""

from pathlib import Path
from typing import List, Optional, Tuple
import hashlib
import json
import re
import struct
import uuid

from src.shared.models import ContentOrigin, MediaAsset, MediaAssetStatus, MediaProvenance
from ..config import settings

_EXTENSIONS = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}
_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]+$")


class MediaNotFoundError(Exception):
    pass


class MediaFileError(ValueError):
    """El archivo no es una imagen admitida o excede los límites de tamaño o de resolución."""


def inspect_image(data: bytes) -> Tuple[str, int, int]:
    """Devuelve `(tipo MIME, ancho, alto)` leyendo la cabecera; rechaza lo que no sea PNG, JPEG o WebP."""
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24 and data[12:16] == b"IHDR":
        width, height = struct.unpack(">II", data[16:24])
        return _checked("image/png", width, height)

    if data[:3] == b"\xff\xd8\xff":
        position = 2
        while position + 9 < len(data):
            if data[position] != 0xFF:
                position += 1
                continue
            marker = data[position + 1]
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7 or marker == 0xFF:
                position += 1 if marker == 0xFF else 2
                continue
            segment = struct.unpack(">H", data[position + 2 : position + 4])[0]
            # SOF0–SOF15 salvo DHT (C4), JPG (C8) y DAC (CC) llevan las dimensiones.
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                height, width = struct.unpack(">HH", data[position + 5 : position + 9])
                return _checked("image/jpeg", width, height)
            position += 2 + segment
        raise MediaFileError("No se pudo leer el tamaño de la imagen JPEG.")

    if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= 30:
        chunk = data[12:16]
        if chunk == b"VP8 ":
            width, height = struct.unpack("<HH", data[26:30])
            return _checked("image/webp", width & 0x3FFF, height & 0x3FFF)
        if chunk == b"VP8L":
            bits = struct.unpack("<I", data[21:25])[0]
            return _checked("image/webp", (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1)
        if chunk == b"VP8X":
            width = int.from_bytes(data[24:27], "little") + 1
            height = int.from_bytes(data[27:30], "little") + 1
            return _checked("image/webp", width, height)

    raise MediaFileError("El archivo no es una imagen PNG, JPEG o WebP.")


def _checked(mime: str, width: int, height: int) -> Tuple[str, int, int]:
    if width < 1 or height < 1:
        raise MediaFileError("La imagen no tiene dimensiones válidas.")
    return mime, width, height


class MediaStore:
    def __init__(self, base_dir: Path = None, max_image_mb: int = None, max_edge_px: int = None):
        self.base_dir = Path(base_dir or settings.media_storage_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.max_bytes = (max_image_mb or settings.media_max_image_mb) * 1024 * 1024
        self.max_edge_px = max_edge_px or settings.media_max_image_edge_px

    def _folder(self, asset_id: str) -> Path:
        if not _ID_PATTERN.match(asset_id):
            raise MediaNotFoundError(asset_id)
        return self.base_dir / asset_id

    def add(
        self,
        data: bytes,
        *,
        draft_id: str,
        artifact_id: str,
        block_id: str,
        origin: ContentOrigin,
        status: MediaAssetStatus,
        created_by: str,
        provenance: Optional[MediaProvenance] = None,
        copied_from_asset_id: Optional[str] = None,
    ) -> MediaAsset:
        """Valida y guarda un archivo nuevo; el `asset_id` lo asigna el servidor."""
        if not data:
            raise MediaFileError("El archivo está vacío.")
        if len(data) > self.max_bytes:
            raise MediaFileError(f"La imagen excede el máximo de {self.max_bytes // (1024 * 1024)} MB.")
        mime, width, height = inspect_image(data)
        if max(width, height) > self.max_edge_px:
            raise MediaFileError(
                f"La imagen mide {width}×{height} px y excede el máximo de {self.max_edge_px} px por lado."
            )

        asset_id = str(uuid.uuid4())
        asset = MediaAsset(
            asset_id=asset_id,
            draft_id=draft_id,
            artifact_id=artifact_id,
            block_id=block_id,
            mime_type=mime,
            filename=f"image.{_EXTENSIONS[mime]}",
            sha256=hashlib.sha256(data).hexdigest(),
            size_bytes=len(data),
            width=width,
            height=height,
            origin=origin,
            status=status,
            created_by=created_by,
            provenance=provenance,
            copied_from_asset_id=copied_from_asset_id,
        )
        folder = self._folder(asset_id)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / asset.filename).write_bytes(data)
        self.save(asset)
        return asset

    def save(self, asset: MediaAsset) -> MediaAsset:
        (self._folder(asset.asset_id) / "meta.json").write_text(asset.model_dump_json(indent=2), encoding="utf-8")
        return asset

    def get(self, asset_id: str) -> MediaAsset:
        meta = self._folder(asset_id) / "meta.json"
        if not meta.exists():
            raise MediaNotFoundError(asset_id)
        return MediaAsset.model_validate(json.loads(meta.read_text(encoding="utf-8")))

    def read_bytes(self, asset: MediaAsset) -> bytes:
        return (self._folder(asset.asset_id) / asset.filename).read_bytes()

    def list(self, draft_id: Optional[str] = None) -> List[MediaAsset]:
        assets = [
            MediaAsset.model_validate(json.loads(meta.read_text(encoding="utf-8")))
            for meta in self.base_dir.glob("*/meta.json")
        ]
        if draft_id is not None:
            assets = [a for a in assets if a.draft_id == draft_id]
        return sorted(assets, key=lambda a: a.created_at)
