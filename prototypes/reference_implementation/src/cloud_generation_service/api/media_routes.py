"""
Rutas de las imágenes de los espacios MEDIA de un borrador (ADR-015, RF-29): generar, subir, aceptar,
quitar, colocar y descartar. Solo actúan el docente propietario y los responsables designados, y solo
mientras el borrador es editable.
"""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import Response
from pydantic import BaseModel, Field

from src.shared.models import MediaAsset
from ..governance import (
    AccessDeniedError,
    DraftNotFoundError,
    InvalidTransitionError,
    MediaConflictError,
    MediaGenerationUnavailableError,
    MediaNotFoundError,
    MediaProviderError,
    MediaService,
    ReviewableDraft,
    assert_owner_or_reviewer,
)
from .dependencies import get_current_user, get_media_service

router = APIRouter(prefix="/api/v1", tags=["Teacher Media"])


class PlaceRequest(BaseModel):
    block_id: str = Field(..., min_length=1, description="Espacio vacío donde se coloca el archivo.")


def _handle(exc: Exception) -> HTTPException:
    if isinstance(exc, (DraftNotFoundError, MediaNotFoundError)):
        return HTTPException(status.HTTP_404_NOT_FOUND, f"No encontrado: {exc}")
    if isinstance(exc, (InvalidTransitionError, MediaConflictError)):
        return HTTPException(status.HTTP_409_CONFLICT, str(exc))
    if isinstance(exc, MediaGenerationUnavailableError):
        return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))
    if isinstance(exc, MediaProviderError):
        return HTTPException(status.HTTP_502_BAD_GATEWAY, f"El proveedor de imágenes falló: {exc}")
    if isinstance(exc, ValueError):  # incluye MediaFileError
        return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    raise exc


def _authorize(service: MediaService, draft_id: str, user_id: str) -> ReviewableDraft:
    draft = service.reviews.repo.get(draft_id)
    try:
        assert_owner_or_reviewer(draft.owner_id, draft.assigned_reviewer_ids, user_id, resource_label="borrador")
    except AccessDeniedError as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, str(exc)) from exc
    return draft


@router.get("/drafts/{draft_id}/media", summary="Lista las imágenes del borrador y el espacio que ocupa cada una")
async def list_media(
    draft_id: str,
    user_id: str = Depends(get_current_user),
    service: MediaService = Depends(get_media_service),
) -> List[Dict[str, Any]]:
    try:
        _authorize(service, draft_id, user_id)
        return service.list_assets(draft_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.get("/drafts/{draft_id}/media/{asset_id}/file", summary="Descarga el archivo de una imagen")
async def get_media_file(
    draft_id: str,
    asset_id: str,
    user_id: str = Depends(get_current_user),
    service: MediaService = Depends(get_media_service),
):
    try:
        _authorize(service, draft_id, user_id)
        asset, data = service.read_file(draft_id, asset_id)
        return Response(content=data, media_type=asset.mime_type)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.post("/drafts/{draft_id}/blocks/{block_id}/image/generate", response_model=MediaAsset,
             status_code=status.HTTP_201_CREATED,
             summary="Genera una imagen para un espacio; queda pendiente de revisión")
async def generate_image(
    draft_id: str,
    block_id: str,
    user_id: str = Depends(get_current_user),
    service: MediaService = Depends(get_media_service),
):
    try:
        _authorize(service, draft_id, user_id)
        return service.generate(draft_id, block_id, user_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.post("/drafts/{draft_id}/blocks/{block_id}/image/upload", response_model=MediaAsset,
             status_code=status.HTTP_201_CREATED,
             summary="Sube una imagen propia para un espacio; queda aceptada (material del docente)")
async def upload_image(
    draft_id: str,
    block_id: str,
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user),
    service: MediaService = Depends(get_media_service),
):
    try:
        _authorize(service, draft_id, user_id)
        return service.upload(draft_id, block_id, await file.read(), user_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.delete("/drafts/{draft_id}/blocks/{block_id}/image", response_model=MediaAsset,
               summary="Quita la imagen de un espacio; el archivo se conserva para la auditoría")
async def remove_image(
    draft_id: str,
    block_id: str,
    user_id: str = Depends(get_current_user),
    service: MediaService = Depends(get_media_service),
):
    try:
        _authorize(service, draft_id, user_id)
        return service.remove(draft_id, block_id, user_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.post("/drafts/{draft_id}/media/{asset_id}/accept", response_model=MediaAsset,
             summary="Acepta una imagen pendiente de revisión")
async def accept_image(
    draft_id: str,
    asset_id: str,
    user_id: str = Depends(get_current_user),
    service: MediaService = Depends(get_media_service),
):
    try:
        _authorize(service, draft_id, user_id)
        return service.accept(draft_id, asset_id, user_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.post("/drafts/{draft_id}/media/{asset_id}/place", response_model=MediaAsset,
             summary="Coloca en un espacio vacío una imagen que quedó sin espacio tras regenerar")
async def place_image(
    draft_id: str,
    asset_id: str,
    body: PlaceRequest,
    user_id: str = Depends(get_current_user),
    service: MediaService = Depends(get_media_service),
):
    try:
        _authorize(service, draft_id, user_id)
        return service.place(draft_id, asset_id, body.block_id, user_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)


@router.post("/drafts/{draft_id}/media/{asset_id}/discard", response_model=MediaAsset,
             summary="Descarta una imagen que quedó sin espacio tras regenerar")
async def discard_image(
    draft_id: str,
    asset_id: str,
    user_id: str = Depends(get_current_user),
    service: MediaService = Depends(get_media_service),
):
    try:
        _authorize(service, draft_id, user_id)
        return service.discard(draft_id, asset_id, user_id)
    except HTTPException:
        raise
    except Exception as exc:
        raise _handle(exc)
