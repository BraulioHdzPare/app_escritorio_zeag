"""Ventana de reporte: Acciones de barreras entre dos fechas y horas.

Flujo: el usuario elige fecha/hora de inicio y fin -> "Consultar" (o Enter) ->
se muestra la tabla -> se habilitan los botones de exportar.
"""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QDateTime, QTime, Qt
from PySide6.QtWidgets import (
    QDateTimeEdit,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .config import Config
from .query_runner import QueryRunner
from .results_view import ResultsTable

DIAS_POR_DEFECTO = 7
FORMATO_FECHA_HORA = "dd/MM/yyyy HH:mm:ss"


class BarriersWindow(QDialog):
    def __init__(self, config: Config, parent: QWidget | None = None):
        super().__init__(parent)
        self.config = config
        self.runner = QueryRunner(self)
        self.runner.finished.connect(self._on_results)
        self.runner.failed.connect(self._on_error)

        self.setWindowTitle("Acciones de barreras")
        self.resize(1000, 600)
        self._build_ui()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        bar = QHBoxLayout()

        hoy = QDateTime.currentDateTime().date()
        # Por defecto: desde hace N días a las 00:00:00 hasta hoy a las 23:59:59.
        inicio = QDateTime(hoy.addDays(-DIAS_POR_DEFECTO), QTime(0, 0, 0))
        fin = QDateTime(hoy, QTime(23, 59, 59))

        bar.addWidget(QLabel("Desde:"))
        self.date_from = self._nuevo_campo_fecha_hora(inicio)
        bar.addWidget(self.date_from)

        bar.addWidget(QLabel("Hasta:"))
        self.date_to = self._nuevo_campo_fecha_hora(fin)
        bar.addWidget(self.date_to)

        self.btn_query = QPushButton("Consultar")
        self.btn_query.clicked.connect(self.consultar)
        # Botón por defecto: al presionar Enter en cualquier campo, consulta.
        self.btn_query.setDefault(True)
        self.btn_query.setAutoDefault(True)
        bar.addWidget(self.btn_query)

        self.btn_export = QPushButton("Exportar - Excel…")
        self.btn_export.clicked.connect(self.exportar)
        self.btn_export.setEnabled(False)  # se habilita al haber resultados
        bar.addWidget(self.btn_export)

        self.btn_pdf = QPushButton("Exportar - PDF…")
        self.btn_pdf.clicked.connect(self.exportar_pdf)
        self.btn_pdf.setEnabled(False)
        bar.addWidget(self.btn_pdf)

        bar.addStretch(1)
        layout.addLayout(bar)

        self.results = ResultsTable(self, pdf_config=self.config.pdf)
        layout.addWidget(self.results)

        self.status = QLabel("Elige el rango de fecha y hora, y presiona Consultar.")
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.status)

    @staticmethod
    def _nuevo_campo_fecha_hora(valor: QDateTime) -> QDateTimeEdit:
        """Campo de fecha + hora, con calendario y flechas para ajustar la hora."""
        campo = QDateTimeEdit(valor)
        campo.setCalendarPopup(True)
        campo.setDisplayFormat(FORMATO_FECHA_HORA)
        # Permite escribir la hora directamente además de usar el calendario.
        campo.setKeyboardTracking(False)
        return campo

    # ------------------------------------------------------------- acciones
    def consultar(self) -> None:
        if self.runner.is_running:
            return

        if not self.config.query.barriers:
            QMessageBox.warning(
                self,
                "Consulta no configurada",
                "No hay una consulta de acciones de barreras configurada.\n\n"
                "Revisa la opción 'barriers_file' en la sección [query] de config.ini.",
            )
            return

        # Las horas las decide el usuario en los campos (no se fuerzan).
        inicio = self.date_from.dateTime().toPython()
        fin = self.date_to.dateTime().toPython()
        if inicio > fin:
            QMessageBox.warning(
                self,
                "Rango inválido",
                "La fecha y hora inicial no puede ser posterior a la final.",
            )
            return

        self._enable_exports(False)
        self._set_busy(True)
        self.status.setText(
            f"Consultando del {inicio:%d/%m/%Y %H:%M:%S} al {fin:%d/%m/%Y %H:%M:%S}…"
        )
        self.runner.run(self.config.db, self.config.query.barriers, [inicio, fin])

    def _nombre_archivo(self) -> str:
        desde = self.date_from.dateTime().toString("yyyyMMdd_HHmmss")
        hasta = self.date_to.dateTime().toString("yyyyMMdd_HHmmss")
        return f"acciones_barreras_{desde}_a_{hasta}"

    def _titulo_reporte(self) -> str:
        desde = self.date_from.dateTime().toString(FORMATO_FECHA_HORA)
        hasta = self.date_to.dateTime().toString(FORMATO_FECHA_HORA)
        return f"Acciones de barreras — {desde} al {hasta}"

    def exportar(self) -> None:
        self.results.export_dialog(
            default_name=self._nombre_archivo(),
            sheet_title="Acciones barreras",
        )

    def exportar_pdf(self) -> None:
        self.results.export_pdf_dialog(
            default_name=self._nombre_archivo(),
            title=self._titulo_reporte(),
        )

    # ------------------------------------------------------------ resultados
    def _on_results(self, columns: list, rows: list) -> None:
        self._set_busy(False)
        self.results.populate(columns, rows)
        self._enable_exports(bool(rows))
        if rows:
            self.status.setText(
                f"{len(rows)} registro(s). Consulta: {datetime.now():%d/%m/%Y %H:%M:%S}"
            )
        else:
            self.status.setText(
                "No se encontraron acciones en ese rango de fecha y hora."
            )

    def _on_error(self, message: str) -> None:
        self._set_busy(False)
        self.status.setText("Error en la consulta.")
        QMessageBox.critical(self, "Error de base de datos", message)

    # --------------------------------------------------------------- estado
    def _enable_exports(self, enabled: bool) -> None:
        """Los botones de exportar solo sirven si hay resultados en pantalla."""
        self.btn_export.setEnabled(enabled)
        self.btn_pdf.setEnabled(enabled)

    def _set_busy(self, busy: bool) -> None:
        self.btn_query.setEnabled(not busy)
        self.date_from.setEnabled(not busy)
        self.date_to.setEnabled(not busy)
        if busy:
            self.btn_query.setText("Consultando…")
        else:
            self.btn_query.setText("Consultar")

    def closeEvent(self, event) -> None:
        self.runner.stop()
        super().closeEvent(event)
