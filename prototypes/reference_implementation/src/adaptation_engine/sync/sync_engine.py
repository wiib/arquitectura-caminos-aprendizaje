"""
Motor de sincronización del cliente móvil (implementación de referencia del SyncEngineWorker).

Sin internet el estudiante estudia y recibe retroalimentación solo con lo que tiene en el dispositivo
(bundles instalados, plantillas estáticas y, si el hardware califica, el SLM local). No existe ningún
servidor intermedio en red local: el único otro extremo es el backend del sistema, accesible por internet.

Al recuperar la conexión, el ciclo de sincronización es:
    1. Upstream:   envía la telemetría acumulada en sync_outbox y purga lo confirmado.
    2. Downstream: envía su catálogo local y recibe los bundles aprobados pendientes de recibir.
    3. Admisión:   descarga cada bundle, verifica su SHA-256 y lo registra; si no coincide, se descarta
                   y se conserva la versión anterior.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Protocol
import hashlib
import logging

from src.shared.models import TaskAttempt
from ..storage.sqlite_repository import SQLiteAdaptationRepository

logger = logging.getLogger(__name__)

_ATTEMPT_FIELDS = set(TaskAttempt.model_fields)


class SyncTransport(Protocol):
    """Canal HTTP hacia el backend en la nube (sustituible en pruebas)."""

    def push_telemetry(self, payload: Dict[str, Any]) -> Dict[str, Any]: ...

    def fetch_pending_bundles(self, request: Dict[str, Any]) -> Dict[str, Any]: ...

    def download(self, download_url: str) -> bytes: ...


@dataclass
class SyncReport:
    skipped_offline: bool = False
    uploaded_attempt_ids: List[str] = field(default_factory=list)
    downloaded_bundles: List[Dict[str, Any]] = field(default_factory=list)
    rejected_bundles: List[Dict[str, Any]] = field(default_factory=list)
    error: str = ""


class SyncEngine:
    def __init__(
        self,
        repository: SQLiteAdaptationRepository,
        transport: SyncTransport,
        bundles_dir: Path,
        is_online: Callable[[], bool] = lambda: True,
        batch_size: int = 50,
    ):
        self.repo = repository
        self.transport = transport
        self.bundles_dir = Path(bundles_dir)
        self.is_online = is_online
        self.batch_size = batch_size

    def sync_on_reconnect(self, client_id: str) -> SyncReport:
        report = SyncReport()
        if not self.is_online():
            report.skipped_offline = True
            return report

        try:
            self._push_upstream(client_id, report)
            self._pull_downstream(client_id, report)
        except (ConnectionError, OSError) as exc:
            # La conexión se perdió a mitad del ciclo: lo no confirmado sigue en el outbox para el siguiente intento.
            report.error = str(exc)
            logger.warning(f"Sincronización interrumpida: {exc}")
        return report

    # ------------------------------------------------------------------ upstream
    def _push_upstream(self, client_id: str, report: SyncReport) -> None:
        while True:
            events = self.repo.get_pending_outbox_events(limit=self.batch_size)
            if not events:
                return
            attempts = [
                {k: v for k, v in e["payload"].items() if k in _ATTEMPT_FIELDS}
                for e in events if e["entity_type"] == "TASK_ATTEMPT"
            ]
            response = self.transport.push_telemetry({"client_id": client_id, "task_attempts": attempts})
            processed = response.get("processed_attempt_ids", [])
            if not processed:
                return  # el servidor no confirmó nada: evitar un bucle sin progreso
            self.repo.mark_outbox_synced(processed)
            report.uploaded_attempt_ids.extend(processed)

    # ------------------------------------------------------------------ downstream
    def _pull_downstream(self, client_id: str, report: SyncReport) -> None:
        installed = self.repo.get_installed_bundles()
        response = self.transport.fetch_pending_bundles({
            "client_id": client_id,
            "installed_bundles": [{"bundle_id": b, "version": v} for b, v in installed.items()],
        })

        self.bundles_dir.mkdir(parents=True, exist_ok=True)
        for pending in response.get("pending_bundles", []):
            data = self.transport.download(pending["download_url"])
            actual = hashlib.sha256(data).hexdigest()
            if actual != pending["payload_sha256"]:
                report.rejected_bundles.append({**pending, "reason": "SHA-256 no coincide"})
                continue

            path = self.bundles_dir / f"learning_path_{pending['bundle_id']}_v{pending['version']}.bundle"
            path.write_bytes(data)
            self.repo.register_installed_bundle(pending["bundle_id"], pending["version"], actual, str(path))
            report.downloaded_bundles.append(pending)
