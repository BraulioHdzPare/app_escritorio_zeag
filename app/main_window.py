"""Ventana principal: búsqueda, tabla de resultados, refrescar y exportar."""

from __future__ import annotations

import csv
from datetime import date, datetime
from decimal import Decimal

from PySide6.QtCore import Qt, QThread, QSortFilterProxyModel
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from .config import Config
from .workers import QueryWorker


class MainWindow(QMainWindow):
    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self._thread: QThread | None = None
        self._worker: QueryWorker | None = None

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

        self.btn_export = QPushButton("Exportar…")
        self.btn_export.clicked.connect(self.export)
        bar.addWidget(self.btn_export)

        layout.addLayout(bar)

        self.model = QStandardItemModel(self)
        self.proxy = QSortFilterProxyModel(self)
        self.proxy.setSourceModel(self.model)

        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        layout.addWidget(self.table)

        self._set_status("Listo.")

    # ------------------------------------------------------------- acciones
    def search(self) -> None:
        raw = self.search_input.text().strip()
        if not raw:
            self.refresh()
            return
        value = f"%{raw}%" if self.config.query.search_mode.lower() == "partial" else raw
        self._start_query(
            self.config.query.search, [value], f"Buscando boleto «{raw}»…"
        )

    def refresh(self) -> None:
        self._start_query(self.config.query.all, None, "Cargando boletos pagados…")

    def export(self) -> None:
        if self.model.rowCount() == 0:
            QMessageBox.information(self, "Exportar", "No hay datos para exportar.")
            return

        path, selected = QFileDialog.getSaveFileName(
            self, "Exportar resultados", "boletos", "Excel (*.xlsx);;CSV (*.csv)"
        )
        if not path:
            return

        columns = [
            self.model.horizontalHeaderItem(c).text()
            for c in range(self.model.columnCount())
        ]
        # Exportamos lo que se ve (respeta el orden de la columna ordenada).
        data = []
        for r in range(self.proxy.rowCount()):
            data.append(
                [
                    self.proxy.data(self.proxy.index(r, c), Qt.ItemDataRole.DisplayRole)
                    for c in range(self.proxy.columnCount())
                ]
            )

        try:
            if path.lower().endswith(".csv") or "csv" in selected.lower():
                if not path.lower().endswith(".csv"):
                    path += ".csv"
                self._export_csv(path, columns, data)
            else:
                if not path.lower().endswith(".xlsx"):
                    path += ".xlsx"
                self._export_xlsx(path, columns, data)
            self._set_status(f"Exportado: {path}")
            QMessageBox.information(self, "Exportar", f"Archivo guardado:\n{path}")
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Error al exportar", str(exc))

    # -------------------------------------------------------- consulta async
    def _start_query(self, sql: str, params, status_msg: str) -> None:
        if self._thread is not None:
            return  # ya hay una consulta en curso
        self._set_busy(True)
        self._set_status(status_msg)

        self._thread = QThread(self)
        self._worker = QueryWorker(self.config.db, sql, params)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_results)
        self._worker.failed.connect(self._on_error)
        self._worker.finished.connect(self._cleanup_thread)
        self._worker.failed.connect(self._cleanup_thread)
        self._thread.start()

    def _cleanup_thread(self, *_args) -> None:
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait()
            self._thread = None
            self._worker = None
        self._set_busy(False)

    def _on_results(self, columns: list, rows: list) -> None:
        self._populate(columns, rows)
        self._set_status(
            f"{len(rows)} registro(s). Última actualización: {datetime.now():%d/%m/%Y %H:%M:%S}"
        )

    def _on_error(self, message: str) -> None:
        self._set_status("Error en la consulta.")
        QMessageBox.critical(self, "Error de base de datos", message)

    # ------------------------------------------------------------- helpers
    def _populate(self, columns: list, rows: list) -> None:
        self.table.setSortingEnabled(False)
        self.model.clear()
        self.model.setHorizontalHeaderLabels(columns)
        for row in rows:
            items = []
            for value in row:
                item = QStandardItem()
                item.setData(self._display(value), Qt.ItemDataRole.DisplayRole)
                item.setEditable(False)
                items.append(item)
            self.model.appendRow(items)
        self.table.setSortingEnabled(True)
        self.table.resizeColumnsToContents()

    @staticmethod
    def _display(value):
        """Normaliza un valor para mostrarlo y ordenarlo correctamente."""
        if value is None:
            return ""
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, datetime):
            return value.strftime("%Y-%m-%d %H:%M:%S")
        if isinstance(value, date):
            return value.strftime("%Y-%m-%d")
        if isinstance(value, (bytes, bytearray)):
            return value.hex()
        return value

    @staticmethod
    def _export_csv(path: str, columns: list, data: list) -> None:
        # utf-8-sig para que Excel muestre bien los acentos.
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.writer(fh)
            writer.writerow(columns)
            writer.writerows(data)

    @staticmethod
    def _export_xlsx(path: str, columns: list, data: list) -> None:
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.title = "Boletos"
        ws.append(columns)
        for row in data:
            ws.append(row)
        wb.save(path)

    def _set_busy(self, busy: bool) -> None:
        for widget in (self.btn_search, self.btn_refresh, self.btn_export, self.search_input):
            widget.setEnabled(not busy)

    def _set_status(self, message: str) -> None:
        self.statusBar().showMessage(message)

    # ------------------------------------------------------------- cierre
    def closeEvent(self, event) -> None:
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait(3000)
        super().closeEvent(event)
