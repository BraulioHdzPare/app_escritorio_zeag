"""Ventana principal: búsqueda de boletos, tabla de resultados y exportación."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .barriers_window import BarriersWindow
from .config import Config
from .query_runner import QueryRunner
from .results_view import ResultsTable


class MainWindow(QMainWindow):
    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.runner = QueryRunner(self)
        self.runner.finished.connect(self._on_results)
        self.runner.failed.connect(self._on_error)
        self._barriers_window: BarriersWindow | None = None

        self.setWindowTitle(config.app.title)
        self.resize(1050, 620)
        self._build_ui()

        if self.config.is_configured():
            self.refresh()
        else:
            self._set_status(
                "Configura config.ini (servidor, usuario, contraseña y consulta) y reinicia la aplicación."
            )

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        self._build_menu()

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        bar = QHBoxLayout()
        bar.addWidget(QLabel("Número de boleto:"))

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Escribe el número y presiona Buscar (o Enter)")
        self.search_input.returnPressed.connect(self.search)
        bar.addWidget(self.search_input, 1)

        self.btn_search = QPushButton("Buscar")
        self.btn_search.clicked.connect(self.search)
        bar.addWidget(self.btn_search)

        self.btn_refresh = QPushButton("Refrescar")
        self.btn_refresh.clicked.connect(self.refresh)
        bar.addWidget(self.btn_refresh)

        self.btn_export = QPushButton("Exportar - Excel…")
        self.btn_export.clicked.connect(self.export)
        bar.addWidget(self.btn_export)

        layout.addLayout(bar)

        self.results = ResultsTable(self, pdf_config=self.config.pdf)
        layout.addWidget(self.results)

        self._set_status("Listo.")

    def _build_menu(self) -> None:
        reportes = self.menuBar().addMenu("&Reportes")
        accion = QAction("Acciones de &barreras…", self)
        accion.setShortcut(QKeySequence("Ctrl+B"))
        accion.triggered.connect(self.open_barriers)
        reportes.addAction(accion)

    # ------------------------------------------------------------- acciones
    def open_barriers(self) -> None:
        """Abre (o trae al frente) la ventana del reporte de barreras."""
        if self._barriers_window is None:
            self._barriers_window = BarriersWindow(self.config, self)
        self._barriers_window.show()
        self._barriers_window.raise_()
        self._barriers_window.activateWindow()

    def search(self) -> None:
        raw = self.search_input.text().strip()
        if not raw:
            self.refresh()
            return
        value = f"%{raw}%" if self.config.query.search_mode.lower() == "partial" else raw
        self._start_query(self.config.query.search, [value], f"Buscando boleto «{raw}»…")

    def refresh(self) -> None:
        self._start_query(self.config.query.all, None, "Cargando boletos pagados…")

    def export(self) -> None:
        # Solo Excel/CSV: el PDF es exclusivo del reporte de barreras.
        self.results.export_dialog(
            default_name="boletos", sheet_title="Boletos", allow_pdf=False
        )

    # -------------------------------------------------------- consulta async
    def _start_query(self, sql: str, params, status_msg: str) -> None:
        if self.runner.is_running:
            return  # ya hay una consulta en curso
        self._set_busy(True)
        self._set_status(status_msg)
        self.runner.run(self.config.db, sql, params)

    def _on_results(self, columns: list, rows: list) -> None:
        self._set_busy(False)
        self.results.populate(columns, rows)
        self._set_status(
            f"{len(rows)} registro(s). Última actualización: {datetime.now():%d/%m/%Y %H:%M:%S}"
        )

    def _on_error(self, message: str) -> None:
        self._set_busy(False)
        self._set_status("Error en la consulta.")
        QMessageBox.critical(self, "Error de base de datos", message)

    # --------------------------------------------------------------- estado
    def _set_busy(self, busy: bool) -> None:
        for widget in (self.btn_search, self.btn_refresh, self.btn_export, self.search_input):
            widget.setEnabled(not busy)

    def _set_status(self, message: str) -> None:
        self.statusBar().showMessage(message)

    # ------------------------------------------------------------- cierre
    def closeEvent(self, event) -> None:
        self.runner.stop()
        super().closeEvent(event)
