"""Ejecuta consultas en un hilo aparte para que la interfaz no se congele.

Encapsula el ciclo de vida del QThread para que las ventanas solo tengan que
conectarse a las señales `finished` / `failed`.
"""

from __future__ import annotations

from PySide6.QtCore import QObject, QThread, Signal

from .config import DbConfig
from .workers import QueryWorker


class QueryRunner(QObject):
    """Lanza una consulta a la vez y avisa del resultado por señales."""

    finished = Signal(list, list)  # columnas, filas
    failed = Signal(str)           # mensaje de error

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._thread: QThread | None = None
        self._worker: QueryWorker | None = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None

    def run(self, db: DbConfig, sql: str, params=None) -> bool:
        """Inicia la consulta. Devuelve False si ya había una en curso."""
        if self._thread is not None:
            return False

        self._thread = QThread(self)
        self._worker = QueryWorker(db, sql, params)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._thread.start()
        return True

    # El hilo se limpia ANTES de reemitir la señal, para que quien la reciba
    # pueda lanzar otra consulta de inmediato sin toparse con is_running.
    def _on_finished(self, columns: list, rows: list) -> None:
        self._cleanup()
        self.finished.emit(columns, rows)

    def _on_failed(self, message: str) -> None:
        self._cleanup()
        self.failed.emit(message)

    def _cleanup(self) -> None:
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait()
            self._thread = None
            self._worker = None

    def stop(self, timeout_ms: int = 3000) -> None:
        """Se llama al cerrar la ventana para no dejar el hilo colgado."""
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait(timeout_ms)
            self._thread = None
            self._worker = None
