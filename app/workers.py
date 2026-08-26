"""Worker en segundo plano para no congelar la interfaz durante la consulta."""

from PySide6.QtCore import QObject, Signal

from .config import DbConfig
from .database import run_query


class QueryWorker(QObject):
    """Ejecuta una consulta en un hilo aparte y emite el resultado."""

    finished = Signal(list, list)  # columnas, filas
    failed = Signal(str)           # mensaje de error

    def __init__(self, db: DbConfig, sql: str, params=None):
        super().__init__()
        self._db = db
        self._sql = sql
        self._params = params

    def run(self) -> None:
        try:
            columns, rows = run_query(self._db, self._sql, self._params)
            self.finished.emit(columns, rows)
        except Exception as exc:  # noqa: BLE001 - mostramos el error tal cual al usuario
            self.failed.emit(str(exc))
