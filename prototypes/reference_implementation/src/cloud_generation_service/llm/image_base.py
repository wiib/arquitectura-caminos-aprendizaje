"""
Interfaz neutral al proveedor para generar imágenes (ADR-015 §3, ADR-010).

El servicio de medios solo conoce `ImageGenerator`: un adaptador concreto (M2) traduce el prompt a la API de
su proveedor y devuelve los bytes de la imagen con su procedencia. Las pruebas automáticas usan un cliente
falso (invariante 10): ninguna prueba llama a un proveedor real.
"""

from dataclasses import dataclass
from typing import Optional, Protocol


class ImageGenerationError(Exception):
    """El proveedor no devolvió una imagen (error de red, de cuota o de moderación)."""


class ImageProviderTransientError(ImageGenerationError):
    """Fallo de transporte o de disponibilidad del proveedor: no llegó a producirse una imagen que juzgar."""


@dataclass(frozen=True)
class GeneratedImage:
    data: bytes
    provider: str
    model: str
    estimated_cost_usd: Optional[float] = None
    latency_seconds: Optional[float] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None


class ImageGenerator(Protocol):
    def generate(self, prompt: str) -> GeneratedImage:
        """Devuelve una imagen para el prompt; lanza `ImageGenerationError` si el proveedor falla."""
        ...
